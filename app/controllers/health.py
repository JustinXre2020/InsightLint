"""健康检查控制器"""

from fastapi import APIRouter, Request
from datetime import datetime
from loguru import logger

from app.models.schemas import HealthCheck, MetricsResponse
from app.core.config import settings

router = APIRouter()


@router.get("/health", response_model=HealthCheck)
async def health_check(request: Request):
    """
    系统健康检查
    
    检查所有核心组件的运行状态：
    - API 服务状态
    - 向量数据库连接
    - Embedding 服务状态
    - AI 模型服务状态
    """
    try:
        components = {}
        
        # 检查向量数据库
        try:
            vector_db = request.app.state.vector_db
            vector_healthy = await vector_db.health_check()
            components["vector_db"] = "healthy" if vector_healthy else "unhealthy"
        except Exception as e:
            components["vector_db"] = f"error: {str(e)}"
        
        # 检查 Embedding 服务
        try:
            embedding_service = request.app.state.embedding
            embedding_healthy = await embedding_service.health_check()
            components["embedding_service"] = "healthy" if embedding_healthy else "unhealthy"
        except Exception as e:
            components["embedding_service"] = f"error: {str(e)}"
        
        # 检查 AI 模型服务
        try:
            from app.services.ai_model import AIModelService
            ai_service = AIModelService()
            ai_healthy = await ai_service.health_check()
            components["ai_model"] = "healthy" if ai_healthy else "unhealthy"
        except Exception as e:
            components["ai_model"] = f"error: {str(e)}"
        
        # 确定整体状态
        overall_status = "healthy" if all(
            status == "healthy" for status in components.values()
        ) else "degraded"
        
        return HealthCheck(
            status=overall_status,
            timestamp=datetime.now(),
            version=settings.APP_VERSION,
            components=components
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return HealthCheck(
            status="unhealthy",
            timestamp=datetime.now(),
            version=settings.APP_VERSION,
            components={"error": str(e)}
        )


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics(request: Request):
    """
    获取系统指标
    
    返回：
    - 请求统计信息
    - 成功率
    - 平均响应时间
    - 各组件状态
    """
    try:
        # 这里可以集成更复杂的指标收集系统
        # 暂时返回模拟数据
        
        # 检查各组件状态
        vector_status = "unknown"
        embedding_status = "unknown"
        ai_model_status = "unknown"
        
        try:
            vector_db = request.app.state.vector_db
            vector_healthy = await vector_db.health_check()
            vector_status = "healthy" if vector_healthy else "unhealthy"
        except:
            vector_status = "error"
        
        try:
            embedding_service = request.app.state.embedding
            embedding_healthy = await embedding_service.health_check()
            embedding_status = "healthy" if embedding_healthy else "unhealthy"
        except:
            embedding_status = "error"
        
        try:
            from app.services.ai_model import AIModelService
            ai_service = AIModelService()
            ai_healthy = await ai_service.health_check()
            ai_model_status = "healthy" if ai_healthy else "unhealthy"
        except:
            ai_model_status = "error"
        
        return MetricsResponse(
            total_requests=0,  # TODO: 实现请求计数
            success_rate=0.0,  # TODO: 实现成功率统计
            average_response_time=0.0,  # TODO: 实现响应时间统计
            vector_db_status=vector_status,
            embedding_service_status=embedding_status,
            ai_model_status=ai_model_status
        )
        
    except Exception as e:
        logger.error(f"Failed to get metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get metrics: {str(e)}")


@router.get("/ping")
async def ping():
    """
    简单的存活检查
    """
    return {"message": "pong", "timestamp": datetime.now().isoformat()}