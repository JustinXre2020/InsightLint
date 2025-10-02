"""Bug-Shoot 控制器 - 处理 Bug 诊断相关的 API 请求"""

from fastapi import APIRouter, HTTPException, Depends, Request
from loguru import logger

from app.models.schemas import BugShootRequest, BugShootResponse
from app.services.bug_shoot import BugShootService
from app.core.exceptions import InsightLintException

router = APIRouter()


def get_bug_shoot_service(request: Request) -> BugShootService:
    """获取 Bug-Shoot 服务实例"""
    vector_db = getattr(request.app.state, 'vector_db', None)
    embedding_service = request.app.state.embedding
    return BugShootService(vector_db, embedding_service)


@router.post("/bug-shoot/diagnose", response_model=BugShootResponse)
async def diagnose_bug(
    request: BugShootRequest,
    bug_shoot_service: BugShootService = Depends(get_bug_shoot_service)
):
    """
    诊断 Bug 并提供修复建议
    
    - **query**: 问题描述 (必填，10-2000字符)
    - **code_snippet**: 相关代码片段 (可选，最大5000字符)
    - **programming_language**: 编程语言 (可选)
    - **context**: 额外上下文信息 (可选)
    - **session_id**: 会话ID (可选，用于对话管理)
    
    返回：
    - 详细的问题分析
    - 分步骤的修复建议
    - 相关技术文档
    - 处理时间统计
    """
    try:
        logger.info(f"Received bug diagnosis request: {request.query[:100]}...")
        response = await bug_shoot_service.diagnose_bug(request)
        logger.info(f"Bug diagnosis completed successfully, request_id: {response.request_id}")
        return response
        
    except InsightLintException as e:
        logger.error(f"InsightLint error during diagnosis: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
        
    except Exception as e:
        logger.error(f"Unexpected error during diagnosis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/bug-shoot/stats")
async def get_bug_shoot_stats(
    bug_shoot_service: BugShootService = Depends(get_bug_shoot_service)
):
    """
    获取 Bug-Shoot 服务统计信息
    
    返回：
    - 向量数据库状态和统计
    - Embedding 服务状态
    - AI 模型服务状态
    - 各组件健康检查结果
    """
    try:
        stats = await bug_shoot_service.get_statistics()
        return {
            "status": "success",
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Failed to get bug-shoot statistics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get statistics: {str(e)}")


@router.post("/bug-shoot/embed-text")
async def embed_text(
    request: Request,
    text: str
):
    """
    文本向量化接口 (用于测试和调试)
    
    - **text**: 要向量化的文本
    
    返回：
    - 向量数组
    - 向量维度
    - 使用的模型名称
    """
    try:
        if len(text) > 10000:
            raise HTTPException(status_code=400, detail="Text too long (max 10000 characters)")
        
        embedding_service = request.app.state.embedding
        vector = await embedding_service.encode_text(text)
        
        return {
            "vector": vector,
            "dimension": len(vector),
            "model_name": embedding_service.model_name
        }
        
    except Exception as e:
        logger.error(f"Failed to embed text: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to embed text: {str(e)}")


@router.post("/bug-shoot/search-docs")
async def search_documents(
    request: Request,
    query: str,
    limit: int = 10,
    threshold: float = 0.7
):
    """
    搜索相关文档 (用于测试和调试)
    
    - **query**: 搜索查询
    - **limit**: 返回结果数量限制
    - **threshold**: 相似度阈值
    
    返回：
    - 搜索结果列表
    - 每个结果的相似度分数
    """
    try:
        if not query or len(query.strip()) < 3:
            raise HTTPException(status_code=400, detail="Query must be at least 3 characters")
        
        embedding_service = request.app.state.embedding
        vector_db = request.app.state.vector_db
        
        # 生成查询向量
        query_vector = await embedding_service.encode_text(query)
        
        # 搜索文档
        results = await vector_db.search_similar_documents(
            query_vector=query_vector,
            limit=min(limit, 50),  # 限制最大返回数量
            threshold=max(0.1, min(1.0, threshold))  # 限制阈值范围
        )
        
        return {
            "query": query,
            "total_results": len(results),
            "results": [
                {
                    "doc_id": result.doc_id,
                    "content": result.content[:200] + "..." if len(result.content) > 200 else result.content,
                    "score": result.score,
                    "source": result.source,
                    "category": result.category,
                    "metadata": result.metadata
                }
                for result in results
            ]
        }
        
    except Exception as e:
        logger.error(f"Failed to search documents: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to search documents: {str(e)}")