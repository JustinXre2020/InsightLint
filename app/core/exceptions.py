"""自定义异常类"""

from typing import Optional


class InsightLintException(Exception):
    """InsightLint 应用基础异常"""
    
    def __init__(
        self, 
        message: str, 
        status_code: int = 500, 
        detail: Optional[str] = None
    ):
        self.message = message
        self.status_code = status_code
        self.detail = detail
        super().__init__(self.message)


class VectorDBException(InsightLintException):
    """向量数据库相关异常"""
    
    def __init__(self, message: str, detail: Optional[str] = None):
        super().__init__(
            message=f"Vector DB Error: {message}",
            status_code=503,
            detail=detail
        )


class EmbeddingException(InsightLintException):
    """Embedding 服务相关异常"""
    
    def __init__(self, message: str, detail: Optional[str] = None):
        super().__init__(
            message=f"Embedding Error: {message}",
            status_code=503,
            detail=detail
        )


class AIModelException(InsightLintException):
    """AI 模型调用相关异常"""
    
    def __init__(self, message: str, detail: Optional[str] = None):
        super().__init__(
            message=f"AI Model Error: {message}",
            status_code=503,
            detail=detail
        )


class ValidationException(InsightLintException):
    """数据验证异常"""
    
    def __init__(self, message: str, detail: Optional[str] = None):
        super().__init__(
            message=f"Validation Error: {message}",
            status_code=400,
            detail=detail
        )


class NotFoundError(InsightLintException):
    """资源未找到异常"""
    
    def __init__(self, resource: str, identifier: str):
        super().__init__(
            message=f"{resource} not found: {identifier}",
            status_code=404,
            detail=f"The requested {resource} with identifier '{identifier}' could not be found"
        )