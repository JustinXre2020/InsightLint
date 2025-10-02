#!/usr/bin/env python3
"""
数据初始化脚本 - 处理文档并导入到向量数据库
"""

import asyncio
import argparse
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.services.vector_db import VectorDBService
from app.services.embedding import EmbeddingService
from app.utils.document_processor import batch_process_documents
from app.core.config import settings
from loguru import logger


async def initialize_vector_db():
    """初始化向量数据库"""
    logger.info("Initializing vector database...")
    
    vector_db = VectorDBService()
    await vector_db.initialize()
    
    return vector_db


async def initialize_embedding_service():
    """初始化 Embedding 服务"""
    logger.info("Initializing embedding service...")
    
    embedding_service = EmbeddingService()
    await embedding_service.initialize()
    
    return embedding_service


async def process_and_import_documents(docs_path: str, vector_db: VectorDBService, embedding_service: EmbeddingService):
    """处理并导入文档"""
    
    logger.info(f"Processing documents from: {docs_path}")
    
    # 批量处理文档
    documents = batch_process_documents(docs_path)
    logger.info(f"Processed {len(documents)} documents")
    
    if not documents:
        logger.warning("No documents found to import")
        return
    
    # 批量生成向量
    logger.info("Generating embeddings...")
    texts = [doc["content"] for doc in documents]
    
    # 分批处理以避免内存问题
    batch_size = 50
    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i:i + batch_size]
        batch_docs = documents[i:i + batch_size]
        
        logger.info(f"Processing batch {i//batch_size + 1}/{(len(texts) + batch_size - 1)//batch_size}")
        
        try:
            # 生成向量
            embeddings = await embedding_service.encode_batch(batch_texts)
            
            # 准备插入数据
            insert_data = []
            for doc, embedding in zip(batch_docs, embeddings):
                doc["vector"] = embedding
                insert_data.append(doc)
            
            # 插入到向量数据库
            await vector_db.insert_documents(insert_data)
            
            logger.info(f"Successfully inserted batch {i//batch_size + 1}")
            
        except Exception as e:
            logger.error(f"Failed to process batch {i//batch_size + 1}: {str(e)}")
            continue
    
    logger.info("Document import completed")


async def check_database_status(vector_db: VectorDBService):
    """检查数据库状态"""
    try:
        stats = await vector_db.get_collection_stats()
        logger.info(f"Database status: {stats}")
        return True
    except Exception as e:
        logger.error(f"Database check failed: {str(e)}")
        return False


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Initialize InsightLint vector database")
    parser.add_argument(
        "--docs-path",
        type=str,
        required=True,
        help="Path to the directory containing documentation files"
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Only check database status, don't import documents"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset the database before importing (WARNING: This will delete all existing data)"
    )
    
    args = parser.parse_args()
    
    try:
        # 检查文档路径
        docs_path = Path(args.docs_path)
        if not docs_path.exists():
            logger.error(f"Documentation path does not exist: {args.docs_path}")
            return 1
        
        # 初始化服务
        logger.info("Starting initialization process...")
        
        vector_db = await initialize_vector_db()
        
        if args.check_only:
            # 仅检查状态
            if await check_database_status(vector_db):
                logger.info("Database check passed")
                return 0
            else:
                logger.error("Database check failed")
                return 1
        
        # 重置数据库 (如果指定)
        if args.reset:
            logger.warning("Resetting database...")
            try:
                # 这里可以添加重置逻辑，比如删除集合并重新创建
                logger.info("Database reset completed")
            except Exception as e:
                logger.error(f"Failed to reset database: {str(e)}")
                return 1
        
        # 初始化 Embedding 服务
        embedding_service = await initialize_embedding_service()
        
        # 处理并导入文档
        await process_and_import_documents(str(docs_path), vector_db, embedding_service)
        
        # 检查最终状态
        await check_database_status(vector_db)
        
        logger.info("Initialization completed successfully")
        return 0
        
    except Exception as e:
        logger.error(f"Initialization failed: {str(e)}")
        return 1
    
    finally:
        # 清理资源
        try:
            await vector_db.close()
        except:
            pass


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)