"""
简历匹配控制器 - 处理简历分析和岗位匹配相关的 API 请求
"""

from fastapi import APIRouter, HTTPException, Depends, Request, Query, UploadFile, File, Form
from typing import List, Optional, Dict, Any
from loguru import logger

from app.models.schemas import (
    ResumeAnalysisRequest, JobMatchResponse, FeishuJobSyncRequest, 
    FeishuJobSyncResponse, SearchResult, EmbeddingRequest, EmbeddingResponse
)
from app.services.resume_matching import ResumeMatchingService
from app.services.feishu_api import FeishuAPIService
from app.core.exceptions import InsightLintException

router = APIRouter()


def get_resume_matching_service(request: Request) -> ResumeMatchingService:
    """获取简历匹配服务实例"""
    vector_db = getattr(request.app.state, 'vector_db', None)
    embedding_service = request.app.state.embedding
    feishu_service = getattr(request.app.state, 'feishu', None)
    
    # 如果feishu服务未初始化，创建一个新实例
    if feishu_service is None:
        from app.services.feishu_api import FeishuAPIService
        feishu_service = FeishuAPIService()
    
    return ResumeMatchingService(vector_db, embedding_service, feishu_service)


def get_feishu_service(request: Request) -> FeishuAPIService:
    """获取飞书服务实例"""
    feishu_service = getattr(request.app.state, 'feishu', None)
    if feishu_service is None:
        from app.services.feishu_api import FeishuAPIService
        feishu_service = FeishuAPIService()
    return feishu_service


@router.post("/resume/analyze-and-match", response_model=JobMatchResponse)
async def analyze_resume_and_match_jobs(
    request: ResumeAnalysisRequest,
    resume_service: ResumeMatchingService = Depends(get_resume_matching_service)
):
    """
    分析简历并匹配合适的岗位
    
    **输入参数：**
    - **resume_text**: 简历文本内容 (必填，100-20000字符)
    - **resume_format**: 简历格式 (可选：text, pdf, doc)
    - **target_positions**: 目标职位关键词列表 (可选)
    - **location_preference**: 期望工作地点 (可选)
    - **salary_expectation**: 期望薪资范围 (可选)
    - **user_preferences**: 其他用户偏好 (可选)
    - **session_id**: 会话ID (可选)
    
    **返回结果：**
    - 解析后的结构化简历数据
    - 匹配的岗位列表（按匹配度排序）
    - 每个岗位的详细匹配分析
    - 处理时间统计
    """
    try:
        logger.info(f"Received resume analysis request - format: {request.resume_format}")
        
        # 验证输入
        if len(request.resume_text.strip()) < 100:
            raise HTTPException(
                status_code=400, 
                detail="简历内容过短，请提供至少100字符的完整简历"
            )
        
        response = await resume_service.analyze_and_match_resume(request)
        
        logger.info(
            f"Resume analysis completed - found {response.total_positions_found} matching positions, "
            f"processing time: {response.processing_time:.3f}s"
        )
        
        return response
        
    except InsightLintException as e:
        logger.error(f"InsightLint error during resume analysis: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
        
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=f"输入验证错误: {str(e)}")
        
    except Exception as e:
        logger.error(f"Unexpected error during resume analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"服务器内部错误: {str(e)}")


@router.post("/resume/upload-and-match", response_model=JobMatchResponse)
async def upload_resume_and_match_jobs(
    resume_file: UploadFile = File(..., description="简历文件 (PDF 或 DOCX)"),
    target_positions: Optional[str] = Form(None, description="目标职位关键词，多个用逗号分隔"),
    location_preference: Optional[str] = Form(None, description="期望工作地点"),
    salary_min: Optional[int] = Form(None, description="最低期望薪资"),
    salary_max: Optional[int] = Form(None, description="最高期望薪资"),
    job_types: Optional[str] = Form(None, description="工作类型偏好，多个用逗号分隔"),
    session_id: Optional[str] = Form(None, description="会话ID"),
    resume_service: ResumeMatchingService = Depends(get_resume_matching_service)
):
    """
    上传简历文件并匹配合适的岗位
    
    **输入参数：**
    - **resume_file**: 简历文件 (支持 PDF 和 DOCX 格式)
    - **target_positions**: 目标职位关键词 (可选，逗号分隔)
    - **location_preference**: 期望工作地点 (可选)
    - **salary_min**: 最低期望薪资 (可选)
    - **salary_max**: 最高期望薪资 (可选)
    - **job_types**: 工作类型偏好 (可选，逗号分隔)
    - **session_id**: 会话ID (可选)
    
    **返回结果：**
    - 解析后的结构化简历数据
    - 匹配的岗位列表（按匹配度排序）
    - 每个岗位的详细匹配分析
    - 处理时间统计
    """
    try:
        # 验证文件类型
        if not resume_file.filename:
            raise HTTPException(status_code=400, detail="请选择要上传的简历文件")
        
        file_extension = resume_file.filename.lower().split('.')[-1]
        if file_extension not in ['pdf', 'docx', 'doc']:
            raise HTTPException(
                status_code=400, 
                detail="不支持的文件格式，请上传 PDF 或 DOCX 文件"
            )
        
        # 验证文件大小 (限制为10MB)
        content = await resume_file.read()
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="文件过大，请上传小于10MB的文件")
        
        logger.info(f"Received resume file upload - filename: {resume_file.filename}, size: {len(content)} bytes")
        
        # 解析文件内容
        resume_text = await resume_service.extract_text_from_file(content, file_extension)
        
        if not resume_text or len(resume_text.strip()) < 50:
            raise HTTPException(
                status_code=400, 
                detail="无法从文件中提取有效的简历内容，请检查文件是否完整"
            )
        
        # 构建用户偏好
        user_preferences = {}
        if salary_min or salary_max:
            user_preferences["salary_range"] = {}
            if salary_min:
                user_preferences["salary_range"]["min"] = salary_min
            if salary_max:
                user_preferences["salary_range"]["max"] = salary_max
        
        if job_types:
            user_preferences["job_types"] = [jt.strip() for jt in job_types.split(',') if jt.strip()]
        
        # 构建分析请求
        analysis_request = ResumeAnalysisRequest(
            resume_text=resume_text,
            resume_format=file_extension,
            target_positions=[tp.strip() for tp in target_positions.split(',') if tp.strip()] if target_positions else [],
            location_preference=location_preference,
            user_preferences=user_preferences,
            session_id=session_id
        )
        
        # 执行分析和匹配
        response = await resume_service.analyze_and_match_resume(analysis_request)
        
        logger.info(
            f"File resume analysis completed - found {response.total_positions_found} matching positions, "
            f"processing time: {response.processing_time:.3f}s"
        )
        
        return response
        
    except HTTPException:
        raise
        
    except Exception as e:
        logger.error(f"Unexpected error during file resume analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"文件处理失败: {str(e)}")


@router.post("/jobs/sync-from-feishu")
async def sync_jobs_from_feishu(
    sync_request: FeishuJobSyncRequest,
    resume_service: ResumeMatchingService = Depends(get_resume_matching_service)
):
    """
    从飞书同步岗位数据
    
    **输入参数：**
    - **department_ids**: 部门ID列表 (可选，为空则同步所有部门)
    - **job_status**: 岗位状态过滤 (可选)
    - **sync_mode**: 同步模式 (full: 全量同步, incremental: 增量同步)
    
    **返回结果：**
    - 同步任务ID
    - 同步统计信息（总数、成功数、失败数）
    - 同步状态和处理时间
    """
    try:
        logger.info(f"Starting job sync from Feishu - mode: {sync_request.sync_mode}")
        
        result = await resume_service.sync_jobs_from_feishu(
            department_ids=sync_request.department_ids,
            sync_mode=sync_request.sync_mode
        )
        
        return {
            "status": "success",
            "message": "岗位同步任务已启动",
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Failed to sync jobs from Feishu: {str(e)}")
        raise HTTPException(status_code=500, detail=f"岗位同步失败: {str(e)}")


@router.get("/jobs/search")
async def search_jobs_by_keywords(
    keywords: List[str] = Query(..., description="搜索关键词列表"),
    location: Optional[str] = Query(None, description="工作地点"),
    job_type: Optional[str] = Query(None, description="工作类型"),
    experience_level: Optional[str] = Query(None, description="经验级别"),
    limit: int = Query(10, ge=1, le=50, description="返回结果数量限制"),
    resume_service: ResumeMatchingService = Depends(get_resume_matching_service)
):
    """
    基于关键词搜索岗位
    
    **查询参数：**
    - **keywords**: 搜索关键词列表 (必填)
    - **location**: 工作地点过滤 (可选)
    - **job_type**: 工作类型过滤 (可选)
    - **experience_level**: 经验级别过滤 (可选)
    - **limit**: 返回结果数量 (1-50)
    
    **返回结果：**
    - 匹配的岗位列表
    - 每个岗位的相似度分数
    - 岗位基本信息和元数据
    """
    try:
        if not keywords or len(keywords) == 0:
            raise HTTPException(status_code=400, detail="至少需要提供一个搜索关键词")
        
        # 构建过滤器
        filters = {}
        if location:
            filters["location"] = location
        if job_type:
            filters["job_type"] = job_type
        if experience_level:
            filters["experience_level"] = experience_level
        
        results = await resume_service.search_jobs_by_keywords(
            keywords=keywords,
            filters=filters if filters else None,
            limit=limit
        )
        
        return {
            "query": {
                "keywords": keywords,
                "filters": filters,
                "limit": limit
            },
            "total_results": len(results),
            "jobs": results
        }
        
    except Exception as e:
        logger.error(f"Failed to search jobs: {str(e)}")
        raise HTTPException(status_code=500, detail=f"岗位搜索失败: {str(e)}")


@router.get("/jobs/recommendations/{user_id}")
async def get_job_recommendations(
    user_id: str,
    limit: int = Query(5, ge=1, le=20, description="推荐岗位数量"),
    resume_service: ResumeMatchingService = Depends(get_resume_matching_service)
):
    """
    获取个性化岗位推荐
    
    **路径参数：**
    - **user_id**: 用户ID
    
    **查询参数：**
    - **limit**: 推荐岗位数量 (1-20)
    
    **返回结果：**
    - 个性化推荐的岗位列表
    - 推荐原因和匹配分析
    """
    try:
        recommendations = await resume_service.get_job_recommendations(
            user_id=user_id,
            limit=limit
        )
        
        return {
            "user_id": user_id,
            "recommendations": recommendations,
            "total_count": len(recommendations)
        }
        
    except Exception as e:
        logger.error(f"Failed to get job recommendations: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取推荐失败: {str(e)}")


@router.get("/resume/stats")
async def get_resume_matching_stats(
    resume_service: ResumeMatchingService = Depends(get_resume_matching_service)
):
    """
    获取简历匹配服务统计信息
    
    **返回结果：**
    - 各个服务组件的状态
    - 向量数据库统计信息
    - AI模型和嵌入服务状态
    - 飞书API连接状态
    """
    try:
        stats = await resume_service.get_service_statistics()
        return {
            "status": "success",
            "timestamp": stats.get("timestamp"),
            "services": stats
        }
        
    except Exception as e:
        logger.error(f"Failed to get resume matching statistics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {str(e)}")


@router.post("/embedding/encode", response_model=EmbeddingResponse)
async def encode_text(
    request: EmbeddingRequest,
    app_request: Request
):
    """
    文本向量化接口 (用于测试和调试)
    
    **输入参数：**
    - **text**: 要向量化的文本 (1-10000字符)
    
    **返回结果：**
    - 向量数组
    - 向量维度
    - 使用的模型名称
    """
    try:
        embedding_service = app_request.app.state.embedding
        vector = await embedding_service.get_embedding(request.text)
        
        return EmbeddingResponse(
            vector=vector,
            dimension=len(vector),
            model_name=embedding_service.model_name
        )
        
    except Exception as e:
        logger.error(f"Failed to encode text: {str(e)}")
        raise HTTPException(status_code=500, detail=f"文本向量化失败: {str(e)}")


@router.get("/feishu/health")
async def check_feishu_health(
    feishu_service: FeishuAPIService = Depends(get_feishu_service)
):
    """
    检查飞书API连接状态
    
    **返回结果：**
    - 连接状态
    - API访问令牌状态
    - 错误信息（如有）
    """
    try:
        health_status = await feishu_service.health_check()
        return health_status
        
    except Exception as e:
        logger.error(f"Feishu health check failed: {str(e)}")
        return {
            "status": "error",
            "message": f"健康检查失败: {str(e)}"
        }


@router.get("/feishu/departments")
async def get_feishu_departments(
    feishu_service: FeishuAPIService = Depends(get_feishu_service)
):
    """
    获取飞书组织架构中的部门列表
    
    **返回结果：**
    - 部门列表
    - 部门ID和名称
    """
    try:
        departments = await feishu_service.get_departments()
        return {
            "departments": departments,
            "total_count": len(departments)
        }
        
    except Exception as e:
        logger.error(f"Failed to get Feishu departments: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取部门列表失败: {str(e)}")


@router.get("/resume/supported-formats")
async def get_supported_file_formats(
    resume_service: ResumeMatchingService = Depends(get_resume_matching_service)
):
    """
    获取支持的简历文件格式
    
    **返回结果：**
    - 支持的文件格式列表
    - 每种格式的可用性状态
    - 格式说明
    """
    try:
        supported_formats = resume_service.get_supported_file_formats()
        
        format_info = {
            "pdf": {
                "supported": supported_formats.get("pdf", False),
                "description": "PDF格式简历文件",
                "max_size": "10MB",
                "notes": "支持文本PDF和图片PDF（需要OCR）"
            },
            "docx": {
                "supported": supported_formats.get("docx", False),
                "description": "Microsoft Word 2007+格式",
                "max_size": "10MB",
                "notes": "推荐格式，解析质量最佳"
            },
            "doc": {
                "supported": supported_formats.get("doc", False),
                "description": "Microsoft Word 97-2003格式",
                "max_size": "10MB",
                "notes": "较老格式，需要额外依赖"
            }
        }
        
        return {
            "supported_formats": format_info,
            "recommendations": [
                "推荐使用DOCX格式，解析质量最好",
                "PDF格式支持良好，但复杂格式可能有问题",
                "文件大小限制为10MB",
                "确保文件中包含可提取的文本内容"
            ]
        }
        
    except Exception as e:
        logger.error(f"Failed to get supported formats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取格式信息失败: {str(e)}")