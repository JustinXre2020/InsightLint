"""用户反馈控制器"""

from fastapi import APIRouter, HTTPException, Request
from datetime import datetime
import uuid
from loguru import logger
from typing import Dict, Any

from app.models.schemas import FeedbackRequest, FeedbackResponse

router = APIRouter()

# 简单的内存存储 (生产环境中应该使用数据库)
feedback_storage: Dict[str, Dict[str, Any]] = {}


@router.post("/feedback", response_model=FeedbackResponse)
async def submit_feedback(request: FeedbackRequest):
    """
    提交用户反馈
    
    - **request_id**: 对应的诊断请求ID
    - **feedback_type**: 反馈类型 (thumbs_up, thumbs_down, detailed)
    - **rating**: 评分 1-5 (可选)
    - **comment**: 详细评论 (可选)
    - **is_helpful**: 回答是否有帮助 (可选)
    - **suggested_improvement**: 改进建议 (可选)
    """
    try:
        feedback_id = str(uuid.uuid4())
        
        # 存储反馈
        feedback_data = {
            "feedback_id": feedback_id,
            "request_id": request.request_id,
            "feedback_type": request.feedback_type,
            "rating": request.rating,
            "comment": request.comment,
            "is_helpful": request.is_helpful,
            "suggested_improvement": request.suggested_improvement,
            "timestamp": datetime.now().isoformat()
        }
        
        feedback_storage[feedback_id] = feedback_data
        
        logger.info(f"Feedback received: {feedback_id} for request: {request.request_id}")
        
        return FeedbackResponse(
            feedback_id=feedback_id,
            message="感谢您的反馈！这将帮助我们改进服务质量。",
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"Failed to submit feedback: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to submit feedback: {str(e)}")


@router.get("/feedback/{feedback_id}")
async def get_feedback(feedback_id: str):
    """
    获取特定反馈信息 (仅供管理员使用)
    """
    try:
        if feedback_id not in feedback_storage:
            raise HTTPException(status_code=404, detail="Feedback not found")
        
        return feedback_storage[feedback_id]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get feedback: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get feedback: {str(e)}")


@router.get("/feedback/stats/summary")
async def get_feedback_stats():
    """
    获取反馈统计摘要
    
    返回：
    - 总反馈数量
    - 各类型反馈分布
    - 平均评分
    - 有用性统计
    """
    try:
        total_feedback = len(feedback_storage)
        
        if total_feedback == 0:
            return {
                "total_feedback": 0,
                "feedback_distribution": {},
                "average_rating": None,
                "helpfulness_rate": None
            }
        
        # 统计反馈类型分布
        feedback_distribution = {}
        ratings = []
        helpful_count = 0
        total_helpfulness_responses = 0
        
        for feedback in feedback_storage.values():
            feedback_type = feedback["feedback_type"]
            feedback_distribution[feedback_type] = feedback_distribution.get(feedback_type, 0) + 1
            
            if feedback["rating"] is not None:
                ratings.append(feedback["rating"])
            
            if feedback["is_helpful"] is not None:
                total_helpfulness_responses += 1
                if feedback["is_helpful"]:
                    helpful_count += 1
        
        # 计算平均评分
        average_rating = sum(ratings) / len(ratings) if ratings else None
        
        # 计算有用性比率
        helpfulness_rate = helpful_count / total_helpfulness_responses if total_helpfulness_responses > 0 else None
        
        return {
            "total_feedback": total_feedback,
            "feedback_distribution": feedback_distribution,
            "average_rating": round(average_rating, 2) if average_rating else None,
            "helpfulness_rate": round(helpfulness_rate, 2) if helpfulness_rate else None,
            "total_ratings": len(ratings),
            "total_helpfulness_responses": total_helpfulness_responses
        }
        
    except Exception as e:
        logger.error(f"Failed to get feedback stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get feedback stats: {str(e)}")


@router.get("/feedback/requests/{request_id}")
async def get_feedback_for_request(request_id: str):
    """
    获取特定请求的所有反馈
    """
    try:
        request_feedback = []
        
        for feedback in feedback_storage.values():
            if feedback["request_id"] == request_id:
                request_feedback.append(feedback)
        
        return {
            "request_id": request_id,
            "feedback_count": len(request_feedback),
            "feedback": request_feedback
        }
        
    except Exception as e:
        logger.error(f"Failed to get feedback for request: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get feedback for request: {str(e)}")


@router.delete("/feedback/{feedback_id}")
async def delete_feedback(feedback_id: str):
    """
    删除特定反馈 (仅供管理员使用)
    """
    try:
        if feedback_id not in feedback_storage:
            raise HTTPException(status_code=404, detail="Feedback not found")
        
        del feedback_storage[feedback_id]
        
        logger.info(f"Feedback deleted: {feedback_id}")
        
        return {"message": "Feedback deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete feedback: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete feedback: {str(e)}")