"""Bug-Shoot Agent 服务模块 - 整合所有组件的核心业务逻辑"""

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
from app.models.schemas import (
    BugShootRequest, BugShootResponse, SearchResult, 
    BugAnalysis, FixSuggestion, BugType, SeverityLevel
)


class BugShootService:
    """Bug-Shoot Agent 核心服务"""
    
    def __init__(
        self,
        vector_db: Optional[VectorDBService],
        embedding_service: EmbeddingService
    ):
        self.vector_db = vector_db
        self.embedding_service = embedding_service
        self.ai_model = AIModelService()
    
    async def diagnose_bug(self, request: BugShootRequest) -> BugShootResponse:
        """主要的 Bug 诊断方法"""
        start_time = time.time()
        request_id = str(uuid.uuid4())
        
        try:
            logger.info(f"Starting bug diagnosis for request: {request_id}")
            
            # 1. 从向量数据库检索相关文档 (如果可用)
            related_docs = []
            if self.vector_db:
                search_query = self._prepare_search_query(request)
                query_vector = await self.embedding_service.encode_text(search_query)
                
                related_docs = await self.vector_db.search_similar_documents(
                    query_vector=query_vector,
                    limit=settings.VECTOR_SEARCH_LIMIT,
                    threshold=settings.VECTOR_SEARCH_THRESHOLD,
                    filters=self._build_search_filters(request)
                )
                logger.info(f"Retrieved {len(related_docs)} related documents")
            else:
                logger.info("Vector database not available, proceeding without document search")
            
            # 2. 调用 AI 模型进行分析
            ai_response = await self.ai_model.analyze_bug(
                user_query=request.query,
                code_snippet=request.code_snippet,
                context_docs=related_docs,
                programming_language=request.programming_language
            )
            
            # 3. 构建响应
            analysis = self._build_analysis(ai_response["analysis"])
            fix_suggestions = self._build_fix_suggestions(ai_response["fix_suggestions"])
            
            processing_time = time.time() - start_time
            
            response = BugShootResponse(
                request_id=request_id,
                analysis=analysis,
                fix_suggestions=fix_suggestions,
                related_docs=related_docs,
                processing_time=processing_time,
                timestamp=datetime.now()
            )
            
            logger.info(f"Bug diagnosis completed in {processing_time:.3f}s")
            return response
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Bug diagnosis failed: {str(e)}")
            
            # 返回错误响应
            return BugShootResponse(
                request_id=request_id,
                analysis=BugAnalysis(
                    bug_type=BugType.OTHER,
                    severity=SeverityLevel.MEDIUM,
                    root_cause=f"诊断过程中发生错误: {str(e)}",
                    affected_components=["未知"],
                    confidence_score=0.0
                ),
                fix_suggestions=[
                    FixSuggestion(
                        step_number=1,
                        description="请检查输入并重试",
                        code_example=None,
                        explanation="由于系统错误，无法完成自动诊断。请检查您的问题描述和代码片段，然后重新提交。",
                        references=[]
                    )
                ],
                related_docs=[],
                processing_time=processing_time,
                timestamp=datetime.now()
            )
    
    def _prepare_search_query(self, request: BugShootRequest) -> str:
        """准备搜索查询"""
        query_parts = [request.query]
        
        # 添加编程语言信息
        if request.programming_language:
            query_parts.append(f"programming language: {request.programming_language}")
        
        # 从代码片段提取关键信息
        if request.code_snippet:
            # 简单的关键词提取
            keywords = self._extract_keywords_from_code(request.code_snippet)
            if keywords:
                query_parts.extend(keywords)
        
        return " ".join(query_parts)
    
    def _extract_keywords_from_code(self, code: str) -> List[str]:
        """从代码片段提取关键词"""
        keywords = []
        
        # 常见的编程关键词和 API 名称模式
        import re
        
        # 提取函数调用
        function_calls = re.findall(r'(\w+)\s*\(', code)
        keywords.extend(function_calls[:5])  # 限制数量
        
        # 提取导入的模块
        imports = re.findall(r'import\s+(\w+)', code)
        keywords.extend(imports)
        
        # 提取类名
        classes = re.findall(r'class\s+(\w+)', code)
        keywords.extend(classes)
        
        return list(set(keywords))  # 去重
    
    def _build_search_filters(self, request: BugShootRequest) -> Optional[Dict[str, Any]]:
        """构建搜索过滤器"""
        filters = {}
        
        if request.programming_language:
            # 根据编程语言过滤文档
            language_categories = {
                "python": ["python", "django", "flask", "fastapi"],
                "javascript": ["javascript", "nodejs", "react", "vue"],
                "java": ["java", "spring", "springboot"],
                "go": ["golang", "go"],
                "rust": ["rust"],
                "cpp": ["cpp", "c++"],
                "c": ["c"],
            }
            
            lang = request.programming_language.lower()
            if lang in language_categories:
                # 注意：这里的过滤器格式需要根据实际的 Milvus 实现调整
                filters["category"] = language_categories[lang][0]
        
        return filters if filters else None
    
    def _build_analysis(self, ai_analysis: Dict[str, Any]) -> BugAnalysis:
        """构建分析结果"""
        try:
            return BugAnalysis(
                bug_type=BugType(ai_analysis.get("bug_type", "other")),
                severity=SeverityLevel(ai_analysis.get("severity", "medium")),
                root_cause=ai_analysis.get("root_cause", "未知原因"),
                affected_components=ai_analysis.get("affected_components", ["未知"]),
                confidence_score=max(0.0, min(1.0, ai_analysis.get("confidence_score", 0.5)))
            )
        except (ValueError, KeyError) as e:
            logger.warning(f"Failed to parse AI analysis: {e}, using fallback")
            return BugAnalysis(
                bug_type=BugType.OTHER,
                severity=SeverityLevel.MEDIUM,
                root_cause=ai_analysis.get("root_cause", "分析结果解析失败"),
                affected_components=["未知"],
                confidence_score=0.3
            )
    
    def _build_fix_suggestions(self, ai_suggestions: List[Dict[str, Any]]) -> List[FixSuggestion]:
        """构建修复建议"""
        suggestions = []
        
        for i, suggestion in enumerate(ai_suggestions):
            try:
                fix_suggestion = FixSuggestion(
                    step_number=suggestion.get("step_number", i + 1),
                    description=suggestion.get("description", "修复步骤"),
                    code_example=suggestion.get("code_example"),
                    explanation=suggestion.get("explanation", ""),
                    references=suggestion.get("references", [])
                )
                suggestions.append(fix_suggestion)
            except Exception as e:
                logger.warning(f"Failed to parse suggestion {i}: {e}")
                continue
        
        # 如果没有有效的建议，提供一个默认建议
        if not suggestions:
            suggestions.append(FixSuggestion(
                step_number=1,
                description="请检查问题描述并提供更多详细信息",
                code_example=None,
                explanation="系统无法解析 AI 模型的建议。请提供更详细的问题描述、完整的错误信息和相关代码片段。",
                references=[]
            ))
        
        return suggestions
    
    async def get_statistics(self) -> Dict[str, Any]:
        """获取服务统计信息"""
        try:
            # 检查各服务健康状态
            embedding_health = await self.embedding_service.health_check()
            ai_model_health = await self.ai_model.health_check()
            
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
                }
            }
            
            # 如果向量数据库可用，添加其统计信息
            if self.vector_db:
                try:
                    vector_stats = await self.vector_db.get_collection_stats()
                    vector_health = await self.vector_db.health_check()
                    result["vector_db"] = {
                        "status": "healthy" if vector_health else "unhealthy",
                        "stats": vector_stats
                    }
                except Exception as e:
                    result["vector_db"] = {
                        "status": "error",
                        "error": str(e)
                    }
            else:
                result["vector_db"] = {
                    "status": "not_configured",
                    "message": "Vector database not available"
                }
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to get statistics: {str(e)}")
            return {
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }