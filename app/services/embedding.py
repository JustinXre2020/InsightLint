"""Embedding 服务模块"""

import asyncio
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
import numpy as np
from loguru import logger
import tiktoken

from app.core.config import settings
from app.core.exceptions import EmbeddingException


class EmbeddingService:
    """Embedding 服务类"""
    
    def __init__(self):
        self.model_name = settings.EMBEDDING_MODEL_NAME
        self.device = settings.EMBEDDING_DEVICE
        self.model: Optional[SentenceTransformer] = None
        self.tokenizer = None
        self.is_initialized = False
    
    async def initialize(self) -> None:
        """初始化 Embedding 模型"""
        try:
            logger.info(f"Loading embedding model: {self.model_name}")
            
            # 加载 SentenceTransformer 模型
            self.model = SentenceTransformer(self.model_name, device=self.device)
            
            # 初始化 tokenizer 用于计算 token 数量
            try:
                self.tokenizer = tiktoken.get_encoding("cl100k_base")
            except Exception as e:
                logger.warning(f"Failed to load tokenizer: {e}, using fallback")
                self.tokenizer = None
            
            self.is_initialized = True
            logger.info(f"Embedding model loaded successfully on device: {self.device}")
            
        except Exception as e:
            logger.error(f"Failed to initialize embedding model: {str(e)}")
            raise EmbeddingException("Failed to initialize embedding model", str(e))
    
    async def encode_text(self, text: str) -> List[float]:
        """将文本编码为向量"""
        if not self.is_initialized or not self.model:
            raise EmbeddingException("Embedding model not initialized")
        
        try:
            # 预处理文本
            cleaned_text = self._preprocess_text(text)
            
            # 检查文本长度
            if self._count_tokens(cleaned_text) > settings.MAX_TOKENS_PER_CHUNK:
                logger.warning(f"Text exceeds max tokens, truncating...")
                cleaned_text = self._truncate_text(cleaned_text)
            
            # 生成向量
            embedding = self.model.encode(cleaned_text, normalize_embeddings=True)
            
            # 转换为 Python list
            return embedding.tolist()
            
        except Exception as e:
            logger.error(f"Failed to encode text: {str(e)}")
            raise EmbeddingException("Failed to encode text", str(e))
    
    async def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """批量编码文本"""
        if not self.is_initialized or not self.model:
            raise EmbeddingException("Embedding model not initialized")
        
        try:
            # 预处理文本
            cleaned_texts = [self._preprocess_text(text) for text in texts]
            
            # 检查和截断过长文本
            processed_texts = []
            for text in cleaned_texts:
                if self._count_tokens(text) > settings.MAX_TOKENS_PER_CHUNK:
                    logger.warning("Text exceeds max tokens, truncating...")
                    text = self._truncate_text(text)
                processed_texts.append(text)
            
            # 批量生成向量
            embeddings = self.model.encode(processed_texts, normalize_embeddings=True)
            
            # 转换为 Python list
            return [embedding.tolist() for embedding in embeddings]
            
        except Exception as e:
            logger.error(f"Failed to encode texts in batch: {str(e)}")
            raise EmbeddingException("Failed to encode texts in batch", str(e))
    
    def _preprocess_text(self, text: str) -> str:
        """预处理文本"""
        # 移除多余的空白字符
        text = " ".join(text.split())
        
        # 移除特殊字符（可选）
        # text = re.sub(r'[^\w\s\-\.\,\!\?\:\;]', '', text)
        
        return text.strip()
    
    def _count_tokens(self, text: str) -> int:
        """计算文本的 token 数量"""
        if self.tokenizer:
            try:
                return len(self.tokenizer.encode(text))
            except:
                pass
        
        # 简单估算：平均 4 个字符 = 1 个 token
        return len(text) // 4
    
    def _truncate_text(self, text: str) -> str:
        """截断过长的文本"""
        max_chars = settings.MAX_TOKENS_PER_CHUNK * 4  # 粗略估算
        
        if len(text) <= max_chars:
            return text
        
        # 在单词边界截断
        truncated = text[:max_chars]
        last_space = truncated.rfind(' ')
        
        if last_space > max_chars * 0.8:  # 如果最后一个空格位置合理
            return truncated[:last_space]
        else:
            return truncated
    
    def get_dimension(self) -> int:
        """获取向量维度"""
        if not self.model:
            return settings.MILVUS_DIMENSION
        return self.model.get_sentence_embedding_dimension()
    
    async def compute_similarity(
        self, 
        text1: str, 
        text2: str
    ) -> float:
        """计算两个文本的相似度"""
        try:
            embedding1 = await self.encode_text(text1)
            embedding2 = await self.encode_text(text2)
            
            # 计算余弦相似度
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            similarity = np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))
            return float(similarity)
            
        except Exception as e:
            logger.error(f"Failed to compute similarity: {str(e)}")
            raise EmbeddingException("Failed to compute similarity", str(e))
    
    def chunk_text(
        self, 
        text: str, 
        chunk_size: Optional[int] = None, 
        overlap: Optional[int] = None
    ) -> List[str]:
        """将长文本分块"""
        chunk_size = chunk_size or settings.CHUNK_SIZE
        overlap = overlap or settings.CHUNK_OVERLAP
        
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            if end >= len(text):
                chunks.append(text[start:])
                break
            
            # 尝试在单词边界分割
            chunk = text[start:end]
            last_space = chunk.rfind(' ')
            
            if last_space > chunk_size * 0.7:  # 如果找到合适的分割点
                end = start + last_space
                chunks.append(text[start:end])
                start = end - overlap
            else:
                chunks.append(chunk)
                start = end - overlap
        
        return chunks
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            if not self.is_initialized or not self.model:
                return False
            
            # 尝试编码一个简单的测试文本
            test_text = "This is a test."
            embedding = await self.encode_text(test_text)
            
            return len(embedding) > 0
            
        except Exception as e:
            logger.error(f"Embedding service health check failed: {str(e)}")
            return False