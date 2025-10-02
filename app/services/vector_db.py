"""向量数据库服务模块"""

import asyncio
from typing import List, Dict, Any, Optional
from loguru import logger
import numpy as np
from pymilvus import connections, Collection, utility, DataType, CollectionSchema, FieldSchema

from app.core.config import settings
from app.core.exceptions import VectorDBException
from app.models.schemas import SearchResult, DocumentMetadata


class VectorDBService:
    """向量数据库服务类"""
    
    def __init__(self):
        self.collection_name = settings.MILVUS_COLLECTION_NAME
        self.dimension = settings.MILVUS_DIMENSION
        self.collection: Optional[Collection] = None
        self.is_connected = False
    
    async def initialize(self) -> None:
        """初始化向量数据库连接和集合"""
        try:
            # 连接到 Milvus
            connections.connect(
                alias="default",
                host=settings.MILVUS_HOST,
                port=settings.MILVUS_PORT
            )
            self.is_connected = True
            logger.info(f"Connected to Milvus at {settings.MILVUS_HOST}:{settings.MILVUS_PORT}")
            
            # 创建或获取集合
            await self._ensure_collection_exists()
            
        except Exception as e:
            logger.error(f"Failed to initialize Vector DB: {str(e)}")
            raise VectorDBException("Failed to initialize vector database", str(e))
    
    async def _ensure_collection_exists(self) -> None:
        """确保集合存在，如果不存在则创建"""
        try:
            if utility.has_collection(self.collection_name):
                self.collection = Collection(self.collection_name)
                logger.info(f"Collection '{self.collection_name}' already exists")
            else:
                await self._create_collection()
                logger.info(f"Collection '{self.collection_name}' created")
        except Exception as e:
            raise VectorDBException("Failed to ensure collection exists", str(e))
    
    async def _create_collection(self) -> None:
        """创建新的集合"""
        try:
            # 定义字段
            fields = [
                FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
                FieldSchema(name="doc_id", dtype=DataType.VARCHAR, max_length=256),
                FieldSchema(name="vector", dtype=DataType.FLOAT_VECTOR, dim=self.dimension),
                FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=10000),
                FieldSchema(name="source", dtype=DataType.VARCHAR, max_length=256),
                FieldSchema(name="category", dtype=DataType.VARCHAR, max_length=100),
                FieldSchema(name="title", dtype=DataType.VARCHAR, max_length=500),
                FieldSchema(name="metadata", dtype=DataType.VARCHAR, max_length=2000),
            ]
            
            # 创建集合架构
            schema = CollectionSchema(
                fields=fields,
                description="InsightLint documents collection"
            )
            
            # 创建集合
            self.collection = Collection(
                name=self.collection_name,
                schema=schema
            )
            
            # 创建索引
            index_params = {
                "metric_type": "COSINE",
                "index_type": "IVF_FLAT",
                "params": {"nlist": 128}
            }
            
            self.collection.create_index(
                field_name="vector",
                index_params=index_params
            )
            
        except Exception as e:
            raise VectorDBException("Failed to create collection", str(e))
    
    async def insert_documents(
        self, 
        documents: List[Dict[str, Any]]
    ) -> List[int]:
        """插入文档到向量数据库"""
        if not self.collection:
            raise VectorDBException("Collection not initialized")
        
        try:
            # 准备数据
            entities = [
                documents  # Milvus expects a list of lists
            ]
            
            # 插入数据
            insert_result = self.collection.insert(entities)
            
            # 刷新集合以确保数据持久化
            self.collection.flush()
            
            logger.info(f"Inserted {len(documents)} documents")
            return insert_result.primary_keys
            
        except Exception as e:
            logger.error(f"Failed to insert documents: {str(e)}")
            raise VectorDBException("Failed to insert documents", str(e))
    
    async def search_similar_documents(
        self,
        query_vector: List[float],
        limit: int = None,
        threshold: float = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """搜索相似文档"""
        if not self.collection:
            raise VectorDBException("Collection not initialized")
        
        limit = limit or settings.VECTOR_SEARCH_LIMIT
        threshold = threshold or settings.VECTOR_SEARCH_THRESHOLD
        
        try:
            # 加载集合到内存
            self.collection.load()
            
            # 构建搜索参数
            search_params = {
                "metric_type": "COSINE",
                "params": {"nprobe": 16}
            }
            
            # 构建过滤表达式
            expr = None
            if filters:
                conditions = []
                for key, value in filters.items():
                    if isinstance(value, str):
                        conditions.append(f'{key} == "{value}"')
                    else:
                        conditions.append(f'{key} == {value}')
                expr = " and ".join(conditions) if conditions else None
            
            # 执行搜索
            results = self.collection.search(
                data=[query_vector],
                anns_field="vector",
                param=search_params,
                limit=limit,
                expr=expr,
                output_fields=["doc_id", "content", "source", "category", "title", "metadata"]
            )
            
            # 解析结果
            search_results = []
            for hit in results[0]:
                if hit.score >= threshold:
                    metadata = {}
                    try:
                        import json
                        metadata = json.loads(hit.entity.get("metadata", "{}"))
                    except:
                        pass
                    
                    search_result = SearchResult(
                        doc_id=hit.entity.get("doc_id"),
                        content=hit.entity.get("content"),
                        metadata=metadata,
                        score=float(hit.score),
                        source=hit.entity.get("source", ""),
                        category=hit.entity.get("category", "")
                    )
                    search_results.append(search_result)
            
            logger.info(f"Found {len(search_results)} similar documents")
            return search_results
            
        except Exception as e:
            logger.error(f"Failed to search documents: {str(e)}")
            raise VectorDBException("Failed to search documents", str(e))
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """获取集合统计信息"""
        if not self.collection:
            raise VectorDBException("Collection not initialized")
        
        try:
            stats = self.collection.get_stats()
            return {
                "total_documents": stats["row_count"],
                "collection_name": self.collection_name,
                "dimension": self.dimension
            }
        except Exception as e:
            logger.error(f"Failed to get collection stats: {str(e)}")
            raise VectorDBException("Failed to get collection stats", str(e))
    
    async def delete_documents(self, doc_ids: List[str]) -> bool:
        """删除指定文档"""
        if not self.collection:
            raise VectorDBException("Collection not initialized")
        
        try:
            # 构建删除表达式
            id_list = ",".join([f'"{doc_id}"' for doc_id in doc_ids])
            expr = f"doc_id in [{id_list}]"
            
            # 执行删除
            self.collection.delete(expr)
            self.collection.flush()
            
            logger.info(f"Deleted {len(doc_ids)} documents")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete documents: {str(e)}")
            raise VectorDBException("Failed to delete documents", str(e))
    
    async def close(self) -> None:
        """关闭数据库连接"""
        try:
            if self.is_connected:
                connections.disconnect("default")
                self.is_connected = False
                logger.info("Disconnected from Milvus")
        except Exception as e:
            logger.error(f"Error closing Vector DB connection: {str(e)}")
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            if not self.is_connected:
                return False
            
            # 尝试获取集合信息
            if self.collection:
                _ = self.collection.get_stats()
                return True
            return False
            
        except Exception as e:
            logger.error(f"Vector DB health check failed: {str(e)}")
            return False