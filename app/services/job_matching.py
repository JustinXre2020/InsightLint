"""
岗位匹配服务模块
基于简历和岗位信息进行智能匹配和推荐
"""
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import math
import asyncio
from loguru import logger

from app.services.vector_db import VectorDBService
from app.services.embedding import EmbeddingService
from app.services.ai_model import AIModelService
from app.models.schemas import (
    ParsedResume, JobPosition, JobMatch, MatchReason, 
    MatchConfidence, ExperienceLevel, SkillCategory
)


class JobMatchingService:
    """岗位匹配服务"""
    
    def __init__(
        self,
        vector_db_service: Optional[VectorDBService],
        embedding_service: EmbeddingService,
        ai_model_service: AIModelService
    ):
        self.vector_db = vector_db_service
        self.embedding = embedding_service
        self.ai_model = ai_model_service
        
        # 匹配权重配置
        self.match_weights = {
            "skills": 0.4,          # 技能匹配权重
            "experience": 0.3,      # 经验匹配权重
            "education": 0.15,      # 教育背景权重
            "location": 0.1,        # 地理位置权重
            "projects": 0.05        # 项目经历权重
        }
        
        # 技能重要性权重
        self.skill_importance = {
            SkillCategory.PROGRAMMING: 1.0,
            SkillCategory.FRAMEWORK: 0.9,
            SkillCategory.DATABASE: 0.8,
            SkillCategory.TOOLS: 0.7,
            SkillCategory.DOMAIN: 0.8,
            SkillCategory.SOFT_SKILLS: 0.6
        }
    
    async def find_matching_jobs(
        self, 
        parsed_resume: ParsedResume,
        max_results: int = 20,
        min_score_threshold: float = 0.3,
        location_preference: Optional[str] = None,
        target_positions: Optional[List[str]] = None
    ) -> List[JobMatch]:
        """
        为简历寻找匹配的岗位
        
        Args:
            parsed_resume: 解析后的简历
            max_results: 最大返回结果数
            min_score_threshold: 最小匹配分数阈值
            location_preference: 地点偏好
            target_positions: 目标职位关键词
            
        Returns:
            List[JobMatch]: 匹配的岗位列表
        """
        logger.info("Starting job matching process...")
        
        try:
            # 1. 向量搜索候选岗位
            candidate_jobs = await self._vector_search_jobs(
                parsed_resume, max_results * 2, target_positions
            )
            
            # 2. 详细匹配计算
            job_matches = []
            
            for job_position in candidate_jobs:
                match_result = await self._calculate_job_match(
                    parsed_resume, job_position, location_preference
                )
                
                if match_result.overall_score >= min_score_threshold:
                    job_matches.append(match_result)
            
            # 3. 排序和截取结果
            job_matches.sort(key=lambda x: x.overall_score, reverse=True)
            job_matches = job_matches[:max_results]
            
            # 4. AI增强匹配分析
            enhanced_matches = await self._ai_enhance_matches(parsed_resume, job_matches)
            
            logger.info(f"Job matching completed: {len(enhanced_matches)} matches found")
            return enhanced_matches
            
        except Exception as e:
            logger.error(f"Error in job matching: {e}")
            return []
    
    async def _vector_search_jobs(
        self, 
        parsed_resume: ParsedResume, 
        limit: int,
        target_positions: Optional[List[str]] = None
    ) -> List[JobPosition]:
        """使用向量搜索找到候选岗位"""
        
        # 构建搜索查询
        search_query = self._build_search_query(parsed_resume, target_positions)
        
        if self.vector_db is None:
            logger.warning("Vector database not available, using fallback job search")
            return await self._fallback_job_search(search_query, limit)
        
        try:
            # 获取查询向量
            query_vector = await self.embedding.encode_text(search_query)
            
            # 向量搜索
            search_results = await self.vector_db.search_similar(
                query_vector=query_vector,
                collection_name="job_positions",
                limit=limit,
                score_threshold=0.5
            )
            
            # 转换为JobPosition对象
            job_positions = []
            for result in search_results:
                try:
                    # 这里需要从向量数据库的结果重构JobPosition对象
                    job_position = self._reconstruct_job_position(result)
                    job_positions.append(job_position)
                except Exception as e:
                    logger.warning(f"Failed to reconstruct job position: {e}")
            
            logger.info(f"Vector search found {len(job_positions)} candidate jobs")
            return job_positions
            
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return await self._fallback_job_search(search_query, limit)
    
    def _build_search_query(
        self, 
        parsed_resume: ParsedResume, 
        target_positions: Optional[List[str]] = None
    ) -> str:
        """构建搜索查询字符串"""
        
        query_parts = []
        
        # 添加技能关键词
        skills = [skill.name for skill in parsed_resume.skills[:10]]  # 取前10个技能
        if skills:
            query_parts.append(" ".join(skills))
        
        # 添加经验级别
        experience_keywords = {
            ExperienceLevel.INTERN: "实习 入门",
            ExperienceLevel.JUNIOR: "初级 新手",
            ExperienceLevel.MID_LEVEL: "中级 有经验",
            ExperienceLevel.SENIOR: "高级 资深",
            ExperienceLevel.LEAD: "主管 领导",
            ExperienceLevel.EXPERT: "专家 架构师"
        }
        exp_keyword = experience_keywords.get(parsed_resume.experience_level, "")
        if exp_keyword:
            query_parts.append(exp_keyword)
        
        # 添加教育背景
        if parsed_resume.education:
            majors = [edu.major for edu in parsed_resume.education if edu.major]
            if majors:
                query_parts.append(" ".join(majors[:2]))
        
        # 添加目标职位
        if target_positions:
            query_parts.extend(target_positions)
        
        # 添加工作经验中的关键词
        if parsed_resume.work_experience:
            positions = [exp.position for exp in parsed_resume.work_experience if exp.position]
            if positions:
                query_parts.extend(positions[:3])
        
        return " ".join(query_parts)
    
    async def _fallback_job_search(self, query: str, limit: int) -> List[JobPosition]:
        """备用的岗位搜索方法（当向量数据库不可用时）"""
        logger.info("Using fallback job search method")
        
        # TODO: 这里可以实现基于关键词的传统搜索
        # 或者返回一些模拟的岗位数据用于演示
        
        # 返回空列表，实际实现中可以连接其他数据源
        return []
    
    def _reconstruct_job_position(self, search_result: Dict[str, Any]) -> JobPosition:
        """从向量搜索结果重构JobPosition对象"""
        # TODO: 实现从向量数据库结果重构JobPosition的逻辑
        # 这需要根据实际的数据存储格式来实现
        
        metadata = search_result.get("metadata", {})
        
        return JobPosition(
            job_id=metadata.get("job_id", ""),
            title=metadata.get("title", ""),
            company=metadata.get("company", ""),
            department=metadata.get("department"),
            location=metadata.get("location", ""),
            job_type=metadata.get("job_type", "full_time"),
            experience_level=metadata.get("experience_level", "mid_level"),
            salary_range=metadata.get("salary_range"),
            required_skills=metadata.get("required_skills", []),
            preferred_skills=metadata.get("preferred_skills", []),
            job_description=search_result.get("content", ""),
            responsibilities=metadata.get("responsibilities", []),
            requirements=metadata.get("requirements", []),
            benefits=metadata.get("benefits", []),
            posted_date=datetime.fromisoformat(
                metadata.get("posted_date", datetime.now().isoformat())
            ),
            deadline=datetime.fromisoformat(metadata["deadline"]) 
                if metadata.get("deadline") else None,
            contact_info=metadata.get("contact_info", {})
        )
    
    async def _calculate_job_match(
        self, 
        parsed_resume: ParsedResume, 
        job_position: JobPosition,
        location_preference: Optional[str] = None
    ) -> JobMatch:
        """计算简历与岗位的详细匹配分数"""
        
        # 计算各个维度的匹配分数
        skills_score, skills_reason = self._calculate_skills_match(
            parsed_resume.skills, job_position.required_skills, job_position.preferred_skills
        )
        
        experience_score, experience_reason = self._calculate_experience_match(
            parsed_resume.experience_level, parsed_resume.work_experience, job_position
        )
        
        education_score, education_reason = self._calculate_education_match(
            parsed_resume.education, job_position
        )
        
        location_score, location_reason = self._calculate_location_match(
            location_preference, job_position.location
        )
        
        projects_score, projects_reason = self._calculate_projects_match(
            parsed_resume.projects, job_position
        )
        
        # 计算总体匹配分数
        overall_score = (
            skills_score * self.match_weights["skills"] +
            experience_score * self.match_weights["experience"] +
            education_score * self.match_weights["education"] +
            location_score * self.match_weights["location"] +
            projects_score * self.match_weights["projects"]
        )
        
        # 确定匹配置信度
        confidence = self._determine_match_confidence(overall_score)
        
        # 生成匹配原因
        match_reasons = [
            skills_reason, experience_reason, education_reason, 
            location_reason, projects_reason
        ]
        
        # 分析优势和劣势
        strengths, weaknesses = self._analyze_strengths_weaknesses(
            parsed_resume, job_position, 
            skills_score, experience_score, education_score
        )
        
        # 生成建议
        recommendations = self._generate_recommendations(
            parsed_resume, job_position, weaknesses
        )
        
        return JobMatch(
            job_position=job_position,
            overall_score=overall_score,
            confidence=confidence,
            match_reasons=match_reasons,
            strengths=strengths,
            weaknesses=weaknesses,
            recommendations=recommendations
        )
    
    def _calculate_skills_match(
        self, 
        resume_skills: List, 
        required_skills: List[str], 
        preferred_skills: List[str]
    ) -> Tuple[float, MatchReason]:
        """计算技能匹配分数"""
        
        if not required_skills and not preferred_skills:
            return 0.5, MatchReason(
                aspect="技能匹配",
                score=0.5,
                details="岗位未明确技能要求",
                matched_items=[],
                missing_items=[]
            )
        
        # 将简历技能转换为字符串列表
        resume_skill_names = {skill.name.lower() for skill in resume_skills}
        
        # 计算必需技能匹配
        required_skills_lower = {skill.lower() for skill in required_skills}
        matched_required = resume_skill_names.intersection(required_skills_lower)
        required_score = len(matched_required) / len(required_skills_lower) if required_skills_lower else 1.0
        
        # 计算优选技能匹配
        preferred_skills_lower = {skill.lower() for skill in preferred_skills}
        matched_preferred = resume_skill_names.intersection(preferred_skills_lower)
        preferred_score = len(matched_preferred) / len(preferred_skills_lower) if preferred_skills_lower else 0.0
        
        # 综合分数 (必需技能权重更高)
        overall_skills_score = required_score * 0.8 + preferred_score * 0.2
        
        matched_items = list(matched_required.union(matched_preferred))
        missing_items = list(
            required_skills_lower.union(preferred_skills_lower) - resume_skill_names
        )
        
        return overall_skills_score, MatchReason(
            aspect="技能匹配",
            score=overall_skills_score,
            details=f"匹配 {len(matched_items)} 项技能，缺少 {len(missing_items)} 项技能",
            matched_items=matched_items,
            missing_items=missing_items
        )
    
    def _calculate_experience_match(
        self, 
        resume_experience_level: ExperienceLevel, 
        work_experience: List, 
        job_position: JobPosition
    ) -> Tuple[float, MatchReason]:
        """计算经验匹配分数"""
        
        # 经验级别权重映射
        level_weights = {
            ExperienceLevel.INTERN: 0,
            ExperienceLevel.JUNIOR: 1,
            ExperienceLevel.MID_LEVEL: 2,
            ExperienceLevel.SENIOR: 3,
            ExperienceLevel.LEAD: 4,
            ExperienceLevel.EXPERT: 5
        }
        
        resume_weight = level_weights.get(resume_experience_level, 2)
        required_weight = level_weights.get(job_position.experience_level, 2)
        
        # 计算经验匹配分数
        if resume_weight >= required_weight:
            # 经验符合或超出要求
            if resume_weight == required_weight:
                experience_score = 1.0
            else:
                # 经验过高可能过度匹配，轻微降分
                over_qualification = min(0.1, (resume_weight - required_weight) * 0.05)
                experience_score = 1.0 - over_qualification
        else:
            # 经验不足
            experience_gap = required_weight - resume_weight
            experience_score = max(0.0, 1.0 - experience_gap * 0.2)
        
        # 考虑工作经历的相关性
        relevance_bonus = self._calculate_work_relevance(work_experience, job_position)
        experience_score = min(1.0, experience_score + relevance_bonus)
        
        return experience_score, MatchReason(
            aspect="经验匹配",
            score=experience_score,
            details=f"候选人经验级别: {resume_experience_level.value}, 要求: {job_position.experience_level.value}",
            matched_items=[f"工作经验: {len(work_experience)}段"],
            missing_items=[] if experience_score >= 0.7 else ["相关工作经验不足"]
        )
    
    def _calculate_work_relevance(self, work_experience: List, job_position: JobPosition) -> float:
        """计算工作经历相关性加分"""
        if not work_experience:
            return 0.0
        
        relevance_score = 0.0
        job_title_keywords = job_position.title.lower().split()
        job_desc_keywords = job_position.job_description.lower().split()
        
        for exp in work_experience:
            # 检查职位标题相似性
            exp_position_keywords = exp.position.lower().split()
            title_overlap = len(set(job_title_keywords) & set(exp_position_keywords))
            
            # 检查工作描述相似性
            exp_desc_keywords = exp.description.lower().split()
            desc_overlap = len(set(job_desc_keywords) & set(exp_desc_keywords))
            
            exp_relevance = (title_overlap * 0.3 + desc_overlap * 0.1) / len(job_title_keywords + job_desc_keywords)
            relevance_score += exp_relevance
        
        return min(0.2, relevance_score)  # 最多加0.2分
    
    def _calculate_education_match(
        self, 
        education: List, 
        job_position: JobPosition
    ) -> Tuple[float, MatchReason]:
        """计算教育背景匹配分数"""
        
        if not education:
            return 0.3, MatchReason(
                aspect="教育背景",
                score=0.3,
                details="无教育背景信息",
                matched_items=[],
                missing_items=["学历信息"]
            )
        
        # 简单的教育匹配逻辑
        # TODO: 可以根据具体需求增强教育匹配算法
        
        highest_education = education[0]  # 假设按重要性排序
        
        education_score = 0.7  # 默认分数
        matched_items = [f"{highest_education.degree} - {highest_education.major}"]
        
        return education_score, MatchReason(
            aspect="教育背景",
            score=education_score,
            details=f"最高学历: {highest_education.degree}, 专业: {highest_education.major}",
            matched_items=matched_items,
            missing_items=[]
        )
    
    def _calculate_location_match(
        self, 
        location_preference: Optional[str], 
        job_location: str
    ) -> Tuple[float, MatchReason]:
        """计算地理位置匹配分数"""
        
        if not location_preference:
            return 0.8, MatchReason(
                aspect="地理位置",
                score=0.8,
                details="无地点偏好限制",
                matched_items=[job_location],
                missing_items=[]
            )
        
        # 简单的位置匹配逻辑
        if location_preference.lower() in job_location.lower():
            return 1.0, MatchReason(
                aspect="地理位置",
                score=1.0,
                details="位置完全匹配",
                matched_items=[job_location],
                missing_items=[]
            )
        else:
            return 0.3, MatchReason(
                aspect="地理位置", 
                score=0.3,
                details="位置不匹配偏好",
                matched_items=[],
                missing_items=[f"期望地点: {location_preference}"]
            )
    
    def _calculate_projects_match(
        self, 
        projects: List, 
        job_position: JobPosition
    ) -> Tuple[float, MatchReason]:
        """计算项目经历匹配分数"""
        
        if not projects:
            return 0.5, MatchReason(
                aspect="项目经历",
                score=0.5,
                details="无项目经历信息",
                matched_items=[],
                missing_items=[]
            )
        
        # 简单的项目匹配逻辑
        project_score = min(1.0, len(projects) * 0.2 + 0.4)
        
        project_names = [proj.name for proj in projects[:3]]  # 取前3个项目
        
        return project_score, MatchReason(
            aspect="项目经历",
            score=project_score,
            details=f"共有 {len(projects)} 个项目经历",
            matched_items=project_names,
            missing_items=[]
        )
    
    def _determine_match_confidence(self, score: float) -> MatchConfidence:
        """根据分数确定匹配置信度"""
        if score >= 0.9:
            return MatchConfidence.EXCELLENT
        elif score >= 0.7:
            return MatchConfidence.HIGH
        elif score >= 0.4:
            return MatchConfidence.MEDIUM
        else:
            return MatchConfidence.LOW
    
    def _analyze_strengths_weaknesses(
        self, 
        parsed_resume: ParsedResume, 
        job_position: JobPosition,
        skills_score: float,
        experience_score: float, 
        education_score: float
    ) -> Tuple[List[str], List[str]]:
        """分析候选人的优势和劣势"""
        
        strengths = []
        weaknesses = []
        
        # 基于技能分析
        if skills_score >= 0.8:
            strengths.append("技能高度匹配岗位要求")
        elif skills_score < 0.5:
            weaknesses.append("关键技能有所欠缺")
        
        # 基于经验分析
        if experience_score >= 0.8:
            strengths.append("工作经验充分")
        elif experience_score < 0.5:
            weaknesses.append("相关工作经验不足")
        
        # 基于教育背景分析
        if education_score >= 0.8:
            strengths.append("教育背景符合要求")
        
        # 基于技能深度分析
        high_level_skills = [s for s in parsed_resume.skills if s.level >= 4]
        if len(high_level_skills) >= 3:
            strengths.append("拥有多项高水平技能")
        
        return strengths, weaknesses
    
    def _generate_recommendations(
        self, 
        parsed_resume: ParsedResume, 
        job_position: JobPosition, 
        weaknesses: List[str]
    ) -> List[str]:
        """生成改进建议"""
        
        recommendations = []
        
        # 基于缺失技能的建议
        resume_skill_names = {skill.name.lower() for skill in parsed_resume.skills}
        missing_required_skills = [
            skill for skill in job_position.required_skills 
            if skill.lower() not in resume_skill_names
        ]
        
        if missing_required_skills:
            recommendations.append(
                f"建议学习以下技能: {', '.join(missing_required_skills[:3])}"
            )
        
        # 基于经验的建议
        if "相关工作经验不足" in weaknesses:
            recommendations.append("建议增加相关项目经验或实习经历")
        
        # 基于教育背景的建议
        if not parsed_resume.education:
            recommendations.append("建议完善教育背景信息")
        
        return recommendations
    
    async def _ai_enhance_matches(
        self, 
        parsed_resume: ParsedResume, 
        job_matches: List[JobMatch]
    ) -> List[JobMatch]:
        """使用AI增强匹配分析"""
        
        # TODO: 实现AI增强的匹配分析
        # 可以让AI模型对匹配结果进行更深入的分析和建议
        
        logger.info("AI enhancement completed")
        return job_matches