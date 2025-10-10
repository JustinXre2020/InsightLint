from pydantic_settings import BaseSettings
from typing import Optional
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class Settings(BaseSettings):
    """应用配置类"""
    
    # ========================================
    # 应用基本信息
    # ========================================
    APP_NAME: str = "ResumeMatch"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    
    # ========================================
    # 服务器配置
    # ========================================
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # ========================================
    # Milvus 向量数据库配置
    # ========================================
    MILVUS_HOST: str = "localhost"
    MILVUS_PORT: int = 19530
    MILVUS_COLLECTION_NAME: str = "job_positions"
    MILVUS_DIMENSION: int = 768
    
    # ========================================
    # Embedding 模型配置
    # ========================================
    EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-mpnet-base-v2"
    EMBEDDING_DEVICE: str = "cpu"
    
    # ========================================
    # AI 模型配置 (Ark Model)
    # ========================================
    ARK_MODEL_ENDPOINT: str = "https://ark.cn-beijing.volces.com/api/v3"
    ARK_MODEL_API_KEY: Optional[str] = None
    ARK_MODEL_NAME: str = "ep-20241001-xxxxx"
    
    # ========================================
    # OpenAI 配置 (备用)
    # ========================================
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-3.5-turbo"
    
    # ========================================
    # 飞书API配置
    # ========================================
    FEISHU_BASE_URL: str = "https://open.feishu.cn"
    FEISHU_APP_ID: Optional[str] = None
    FEISHU_APP_SECRET: Optional[str] = None
    
    # ========================================
    # 文本处理配置
    # ========================================
    CHUNK_SIZE: int = 1024
    CHUNK_OVERLAP: int = 128
    MAX_TOKENS_PER_CHUNK: int = 512
    
    # ========================================
    # 性能配置
    # ========================================
    MAX_CONCURRENT_REQUESTS: int = 10
    REQUEST_TIMEOUT: int = 30
    VECTOR_SEARCH_LIMIT: int = 10
    VECTOR_SEARCH_THRESHOLD: float = 0.7
    
    # ========================================
    # 简历匹配配置
    # ========================================
    MAX_RESUME_LENGTH: int = 20000
    MIN_RESUME_LENGTH: int = 100
    MAX_MATCH_RESULTS: int = 50
    MIN_MATCH_SCORE: float = 0.2
    
    # ========================================
    # 监控指标
    # ========================================
    ENABLE_METRICS: bool = True
    METRICS_ENDPOINT: str = "/metrics"
    
    # ========================================
    # 反馈收集
    # ========================================
    ENABLE_FEEDBACK: bool = True
    FEEDBACK_STORAGE: str = "database"
    
    # ========================================
    # 限流配置
    # ========================================
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# 创建全局配置实例
settings = Settings()