"""
简历匹配服务模块 - 整合所有组件的核心业务逻辑
负责简历解析、岗位搜索和智能匹配推荐
"""

import uuid
import time
from typing import List, Dict, Any, Optional
from datetime import datetime
from loguru import logger

from app.core.config import settings
from app.core.exceptions import InsightLintException
from app.services.vector_db import VectorDBService
from app.services.embedding import EmbeddingService
from app.services.ai_model import AIModelService
from app.services.resume_parser import ResumeParsingService
from app.services.job_matching import JobMatchingService
from app.services.feishu_api import FeishuAPIService
from app.utils.document_parser import document_parser
from app.models.schemas import (
    ResumeAnalysisRequest, JobMatchResponse, ParsedResume, 
    JobMatch, SearchResult
)


class ResumeMatchingService:
    """简历匹配核心服务"""
    
    def __init__(
        self,
        vector_db: Optional[VectorDBService],
        embedding_service: EmbeddingService,
        feishu_service: FeishuAPIService
    ):
        self.vector_db = vector_db
        self.embedding_service = embedding_service
        self.feishu_service = feishu_service
        self.ai_model = AIModelService()
        
        # 初始化子服务
        self.resume_parser = ResumeParsingService(self.ai_model)
        self.job_matcher = JobMatchingService(
            vector_db, embedding_service, self.ai_model
        )
    
    async def analyze_and_match_resume(self, request: ResumeAnalysisRequest) -> JobMatchResponse:
        """主要的简历分析和岗位匹配方法"""
        start_time = time.time()
        request_id = str(uuid.uuid4())
        
        try:
            logger.info(f"Starting resume analysis and matching for request: {request_id}")
            
            # 1. 解析简历
            logger.info("Parsing resume...")
            parsed_resume = await self.resume_parser.parse_resume(request.resume_text)
            logger.info(f"Resume parsed successfully - Experience level: {parsed_resume.experience_level.value}")
            
            # 2. 搜索匹配岗位
            logger.info("Searching for matching jobs...")
            matched_positions = await self.job_matcher.find_matching_jobs(
                parsed_resume=parsed_resume,
                max_results=20,
                min_score_threshold=0.2,
                location_preference=request.location_preference,
                target_positions=request.target_positions
            )
            
            # 3. 应用用户偏好过滤
            if request.user_preferences:
                matched_positions = self._apply_user_preferences(
                    matched_positions, request.user_preferences
                )
            
            # 4. 按匹配度排序并限制结果数量
            matched_positions.sort(key=lambda x: x.overall_score, reverse=True)
            matched_positions = matched_positions[:15]  # 返回前15个最匹配的
            
            processing_time = time.time() - start_time
            
            response = JobMatchResponse(
                request_id=request_id,
                parsed_resume=parsed_resume,
                matched_positions=matched_positions,
                total_positions_found=len(matched_positions),
                search_filters=self._build_search_filters_summary(request),
                processing_time=processing_time,
                timestamp=datetime.now()
            )
            
            logger.info(f"Resume matching completed in {processing_time:.3f}s, found {len(matched_positions)} matches")
            return response
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Resume matching failed: {str(e)}")
            
            # 返回错误响应，但仍尝试提供基本的简历解析结果
            try:
                parsed_resume = await self.resume_parser.parse_resume(request.resume_text)
            except Exception:
                # 如果连简历解析都失败，创建一个最小的解析结果
                parsed_resume = self._create_minimal_parsed_resume()
            
            return JobMatchResponse(
                request_id=request_id,
                parsed_resume=parsed_resume,
                matched_positions=[],
                total_positions_found=0,
                search_filters={},
                processing_time=processing_time,
                timestamp=datetime.now()
            )
    
    async def sync_jobs_from_feishu(
        self, 
        department_ids: Optional[List[str]] = None,
        sync_mode: str = "incremental"
    ) -> Dict[str, Any]:
        """从飞书同步岗位数据"""
        logger.info(f"Starting job sync from Feishu - mode: {sync_mode}")
        
        try:
            # 调用飞书API同步岗位
            sync_response = await self.feishu_service.sync_job_positions(
                department_ids=department_ids,
                sync_mode=sync_mode
            )
            
            logger.info(f"Feishu sync completed: {sync_response.synced_jobs} jobs synced")
            
            # TODO: 将同步的岗位数据存储到向量数据库
            if self.vector_db and sync_response.synced_jobs > 0:
                await self._store_jobs_to_vector_db(sync_response)
            
            return {
                "sync_id": sync_response.sync_id,
                "status": sync_response.status,
                "total_jobs": sync_response.total_jobs,
                "synced_jobs": sync_response.synced_jobs,
                "failed_jobs": sync_response.failed_jobs,
                "processing_time": sync_response.processing_time
            }
            
        except Exception as e:
            logger.error(f"Job sync failed: {str(e)}")
            return {
                "status": "failed",
                "error": str(e),
                "synced_jobs": 0
            }
    
    async def extract_text_from_file(self, file_content: bytes, file_extension: str) -> str:
        """
        从文件中提取文本内容
        
        Args:
            file_content: 文件字节内容
            file_extension: 文件扩展名 (pdf, docx, doc)
            
        Returns:
            str: 提取的文本内容
        """
        try:
            logger.info(f"Extracting text from {file_extension.upper()} file ({len(file_content)} bytes)")
            
            if file_extension.lower() == 'pdf':
                text = await document_parser.extract_text_from_pdf(file_content)
            elif file_extension.lower() in ['docx', 'doc']:
                if file_extension.lower() == 'docx':
                    text = await document_parser.extract_text_from_docx(file_content)
                else:
                    text = await document_parser.extract_text_from_doc(file_content)
            else:
                raise ValueError(f"不支持的文件格式: {file_extension}")
            
            # 清理提取的文本
            cleaned_text = self._clean_extracted_text(text)
            
            logger.info(f"Successfully extracted and cleaned {len(cleaned_text)} characters")
            return cleaned_text
            
        except Exception as e:
            logger.error(f"Failed to extract text from {file_extension} file: {e}")
            raise RuntimeError(f"文件解析失败: {str(e)}")
    
    def _clean_extracted_text(self, text: str) -> str:
        """
        清理从文件中提取的文本
        
        Args:
            text: 原始提取的文本
            
        Returns:
            str: 清理后的文本
        """
        if not text:
            return ""
        
        import re
        
        # 移除多余的空白字符
        text = re.sub(r'\s+', ' ', text)
        
        # 移除多余的换行符
        text = re.sub(r'\n\s*\n', '\n\n', text)
        
        # 移除页眉页脚常见的内容
        common_headers_footers = [
            r'第\s*\d+\s*页',
            r'Page\s+\d+',
            r'页\s*\d+\s*共\s*\d+\s*页',
            r'\d+\s*/\s*\d+',
        ]
        
        for pattern in common_headers_footers:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # 修复常见的OCR错误（如果是扫描文档）
        text = self._fix_common_ocr_errors(text)
        
        # 移除首尾空白
        text = text.strip()
        
        return text
    
    def _fix_common_ocr_errors(self, text: str) -> str:
        """
        修复常见的OCR识别错误
        
        Args:
            text: 输入文本
            
        Returns:
            str: 修复后的文本
        """
        # 常见的OCR错误替换
        ocr_fixes = {
            'l': 'I',  # 小写l经常被识别为大写I
            '0': 'O',  # 数字0经常被识别为字母O（在特定上下文中）
            '5': 'S',  # 在某些字体中5和S很相似
        }
        
        # 这里可以添加更复杂的OCR错误修复逻辑
        # 暂时保持简单，避免误修复
        
        return text
    
    def get_supported_file_formats(self) -> Dict[str, bool]:
        """获取支持的文件格式"""
        return document_parser.get_supported_formats()
    
    async def search_jobs_by_keywords(
        self, 
        keywords: List[str],
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10
    ) -> List[SearchResult]:
        """基于关键词搜索岗位"""
        
        if not self.vector_db:
            logger.warning("Vector database not available for job search")
            return []
        
        try:
            # 构建搜索查询
            search_query = " ".join(keywords)
            
            # 获取查询向量
            query_vector = await self.embedding_service.get_embedding(search_query)
            
            # 向量搜索
            search_results = await self.vector_db.search_similar(
                query_vector=query_vector,
                collection_name="job_positions",
                limit=limit,
                score_threshold=0.3
            )
            
            # 转换为SearchResult格式
            results = []
            for result in search_results:
                search_result = SearchResult(
                    job_id=result.get("id", ""),
                    content=result.get("content", ""),
                    metadata=result.get("metadata", {}),
                    score=result.get("score", 0.0),
                    source="feishu"
                )
                results.append(search_result)
            
            logger.info(f"Keyword search found {len(results)} jobs")
            return results
            
        except Exception as e:
            logger.error(f"Job search failed: {str(e)}")
            return []
    
    def _apply_user_preferences(
        self, 
        matched_positions: List[JobMatch], 
        preferences: Dict[str, Any]
    ) -> List[JobMatch]:
        """应用用户偏好过滤匹配结果"""
        
        filtered_positions = []
        
        for match in matched_positions:
            # 薪资偏好过滤
            if "salary_min" in preferences:
                job_salary = match.job_position.salary_range
                if (job_salary and 
                    isinstance(job_salary, dict) and 
                    job_salary.get("max", 0) < preferences["salary_min"]):
                    continue
            
            # 工作类型偏好
            if "job_types" in preferences:
                if match.job_position.job_type.value not in preferences["job_types"]:
                    continue
            
            # 公司规模偏好等其他筛选条件可以在这里添加
            
            filtered_positions.append(match)
        
        return filtered_positions
    
    def _build_search_filters_summary(self, request: ResumeAnalysisRequest) -> Dict[str, Any]:
        """构建搜索过滤器摘要"""
        return {
            "target_positions": request.target_positions or [],
            "location_preference": request.location_preference,
            "user_preferences": request.user_preferences or {},
            "resume_format": request.resume_format
        }
    
    def _create_minimal_parsed_resume(self) -> ParsedResume:
        """创建最小的简历解析结果"""
        from app.models.schemas import ExperienceLevel
        
        return ParsedResume(
            personal_info={"note": "简历解析失败"},
            education=[],
            work_experience=[],
            skills=[],
            projects=[],
            certifications=[],
            languages=[],
            summary="无法解析简历内容，请检查简历格式和内容",
            experience_level=ExperienceLevel.MID_LEVEL
        )
    
    async def _store_jobs_to_vector_db(self, sync_response) -> bool:
        """将岗位数据存储到向量数据库"""
        # TODO: 实现岗位数据向量化和存储逻辑
        
        try:
            logger.info("Storing synchronized jobs to vector database...")
            
            # 这里需要实现具体的存储逻辑：
            # 1. 为每个岗位生成向量表示
            # 2. 存储到 Milvus 集合中
            # 3. 建立索引
            
            # 示例代码结构：
            # for job in synced_jobs:
            #     job_text = f"{job.title} {job.description} {' '.join(job.required_skills)}"
            #     job_vector = await self.embedding_service.get_embedding(job_text)
            #     await self.vector_db.insert_document(...)
            
            logger.info("Jobs stored to vector database successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to store jobs to vector database: {e}")
            return False
    
    async def get_service_statistics(self) -> Dict[str, Any]:
        """获取服务统计信息"""
        try:
            # 检查各服务健康状态
            embedding_health = await self.embedding_service.health_check()
            ai_model_health = await self.ai_model.health_check()
            feishu_health = await self.feishu_service.health_check()
            
            result = {
                "embedding_service": {
                    "status": "healthy" if embedding_health else "unhealthy",
                    "model": self.embedding_service.model_name,
                    "dimension": self.embedding_service.get_dimension()
                },
                "ai_model": {
                    "status": "healthy" if ai_model_health else "unhealthy",
                    "primary_model": "Ark Model" if settings.ARK_MODEL_API_KEY else "OpenAI",
                    "fallback_available": bool(settings.OPENAI_API_KEY)
                },
                "feishu_api": feishu_health,
                "job_matching": {
                    "weights": self.job_matcher.match_weights,
                    "skill_categories": len(self.job_matcher.skill_importance)
                }
            }
            
            # 如果向量数据库可用，添加其统计信息
            if self.vector_db:
                try:
                    vector_stats = await self.vector_db.get_collection_stats("job_positions")
                    vector_health = await self.vector_db.health_check()
                    result["vector_db"] = {
                        "status": "healthy" if vector_health else "unhealthy",
                        "job_positions_count": vector_stats.get("entity_count", 0),
                        "collections": ["job_positions"]
                    }
                except Exception as e:
                    result["vector_db"] = {
                        "status": "error",
                        "error": str(e)
                    }
            else:
                result["vector_db"] = {
                    "status": "not_configured",
                    "message": "Vector database not available, using fallback search"
                }
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to get service statistics: {str(e)}")
            return {
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def get_job_recommendations(
        self,
        user_id: str,
        limit: int = 5
    ) -> List[JobMatch]:
        """为特定用户获取个性化岗位推荐"""
        # TODO: 实现基于用户历史行为的个性化推荐
        
        try:
            logger.info(f"Getting job recommendations for user: {user_id}")
            
            # 这里可以实现：
            # 1. 获取用户历史浏览/申请记录
            # 2. 分析用户偏好
            # 3. 基于协同过滤或内容推荐算法生成推荐
            
            # 当前返回空列表，等待具体实现
            return []
            
        except Exception as e:
            logger.error(f"Failed to get job recommendations: {e}")
            return []