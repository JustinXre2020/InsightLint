from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import time
import uvicorn
from loguru import logger

from app.controllers import resume_matching, health
from app.core.config import settings
from app.core.exceptions import InsightLintException
from app.services.vector_db import VectorDBService
from app.services.embedding import EmbeddingService
from app.services.feishu_api import FeishuAPIService


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化服务
    logger.info("Starting InsightLint application...")
    
    # 初始化 Embedding 服务 (必需)
    try:
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
        app.state.embedding = embedding_service
        logger.info("✅ Embedding service initialized successfully")
    except Exception as e:
        logger.error(f"❌ Failed to initialize Embedding service: {e}")
        raise
    
    # 初始化向量数据库服务 (可选)
    vector_db_service = None
    try:
        vector_db_service = VectorDBService()
        await vector_db_service.initialize()
        app.state.vector_db = vector_db_service
        logger.info("✅ Vector database initialized successfully")
    except Exception as e:
        logger.warning(f"⚠️ Vector database not available: {e}")
        logger.info("💡 App will run with limited functionality (no vector search)")
        app.state.vector_db = None
    
    # 初始化飞书API服务 (可选)
    feishu_service = None
    try:
        feishu_service = FeishuAPIService()
        await feishu_service.initialize()
        app.state.feishu = feishu_service
        logger.info("✅ Feishu API service initialized successfully")
    except Exception as e:
        logger.warning(f"⚠️ Feishu API service not available: {e}")
        logger.info("💡 App will run without Feishu integration")
        app.state.feishu = None
    
    logger.info("🎉 ResumeMatch application started successfully")
    
    yield
    
    # 关闭时清理资源
    logger.info("Shutting down ResumeMatch application...")
    if vector_db_service:
        await vector_db_service.close()
    if feishu_service:
        await feishu_service.close()
    logger.info("ResumeMatch application shutdown complete")


# 创建 FastAPI 应用
app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered resume matching system with job position recommendations",
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# 添加 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境中应该设置具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 请求时间记录中间件
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    logger.info(f"{request.method} {request.url.path} - {process_time:.3f}s")
    return response


# 全局异常处理器
@app.exception_handler(InsightLintException)
async def insight_lint_exception_handler(request: Request, exc: InsightLintException):
    logger.error(f"InsightLint error: {exc.message}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.message, "detail": exc.detail}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unexpected error: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)}
    )


# 注册路由
app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(resume_matching.router, prefix="/api/v1", tags=["resume-matching"])


@app.get("/")
async def root():
    return {
        "message": "Welcome to ResumeMatch - AI Resume & Job Matching System",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "features": [
            "智能简历解析",
            "岗位匹配推荐", 
            "飞书API集成",
            "向量语义搜索"
        ]
    }


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )