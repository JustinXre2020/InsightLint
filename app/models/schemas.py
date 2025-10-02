from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class SeverityLevel(str, Enum):
    """问题严重级别"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BugType(str, Enum):
    """Bug 类型"""
    API_MISUSE = "api_misuse"
    PARAMETER_ERROR = "parameter_error"
    LOGIC_ERROR = "logic_error"
    PERFORMANCE_ISSUE = "performance_issue"
    SECURITY_VULNERABILITY = "security_vulnerability"
    COMPATIBILITY_ISSUE = "compatibility_issue"
    OTHER = "other"


class FeedbackType(str, Enum):
    """反馈类型"""
    THUMBS_UP = "thumbs_up"
    THUMBS_DOWN = "thumbs_down"
    DETAILED = "detailed"


class BugShootRequest(BaseModel):
    """Bug 诊断请求"""
    query: str = Field(..., description="用户问题描述", min_length=10, max_length=2000)
    code_snippet: Optional[str] = Field(None, description="相关代码片段", max_length=5000)
    programming_language: Optional[str] = Field(None, description="编程语言")
    context: Optional[Dict[str, Any]] = Field(default_factory=dict, description="额外上下文信息")
    session_id: Optional[str] = Field(None, description="会话ID")


class SearchResult(BaseModel):
    """向量检索结果"""
    doc_id: str
    content: str
    metadata: Dict[str, Any]
    score: float
    source: str
    category: str


class BugAnalysis(BaseModel):
    """Bug 分析结果"""
    bug_type: BugType
    severity: SeverityLevel
    root_cause: str
    affected_components: List[str]
    confidence_score: float = Field(..., ge=0.0, le=1.0)


class FixSuggestion(BaseModel):
    """修复建议"""
    step_number: int
    description: str
    code_example: Optional[str] = None
    explanation: str
    references: List[str] = Field(default_factory=list)


class BugShootResponse(BaseModel):
    """Bug 诊断响应"""
    request_id: str
    analysis: BugAnalysis
    fix_suggestions: List[FixSuggestion]
    related_docs: List[SearchResult]
    processing_time: float
    timestamp: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class FeedbackRequest(BaseModel):
    """用户反馈请求"""
    request_id: str
    feedback_type: FeedbackType
    rating: Optional[int] = Field(None, ge=1, le=5, description="评分 1-5")
    comment: Optional[str] = Field(None, max_length=1000, description="详细评论")
    is_helpful: Optional[bool] = Field(None, description="回答是否有帮助")
    suggested_improvement: Optional[str] = Field(None, max_length=500, description="改进建议")


class FeedbackResponse(BaseModel):
    """反馈响应"""
    feedback_id: str
    message: str
    timestamp: datetime = Field(default_factory=datetime.now)


class HealthCheck(BaseModel):
    """健康检查响应"""
    status: str
    timestamp: datetime = Field(default_factory=datetime.now)
    version: str
    components: Dict[str, str]  # 组件状态
    
    
class MetricsResponse(BaseModel):
    """指标响应"""
    total_requests: int
    success_rate: float
    average_response_time: float
    vector_db_status: str
    embedding_service_status: str
    ai_model_status: str
    
    
class DocumentMetadata(BaseModel):
    """文档元数据"""
    doc_id: str
    source: str
    category: str
    title: Optional[str] = None
    author: Optional[str] = None
    version: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    
    
class EmbeddingRequest(BaseModel):
    """Embedding 请求"""
    text: str = Field(..., min_length=1, max_length=10000)
    
    
class EmbeddingResponse(BaseModel):
    """Embedding 响应"""
    vector: List[float]
    dimension: int
    model_name: str