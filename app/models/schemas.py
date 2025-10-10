from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum


class ExperienceLevel(str, Enum):
    """工作经验级别"""
    INTERN = "intern"              # 实习生
    JUNIOR = "junior"              # 初级（0-2年）
    MID_LEVEL = "mid_level"        # 中级（2-5年）
    SENIOR = "senior"              # 高级（5-8年）
    LEAD = "lead"                  # 主管级（8+年）
    EXPERT = "expert"              # 专家级（10+年）


class JobType(str, Enum):
    """岗位类型"""
    FULL_TIME = "full_time"        # 全职
    PART_TIME = "part_time"        # 兼职
    CONTRACT = "contract"          # 合同工
    INTERNSHIP = "internship"      # 实习


class SkillCategory(str, Enum):
    """技能分类"""
    PROGRAMMING = "programming"     # 编程语言
    FRAMEWORK = "framework"        # 框架
    DATABASE = "database"          # 数据库
    TOOLS = "tools"               # 工具
    SOFT_SKILLS = "soft_skills"    # 软技能
    DOMAIN = "domain"             # 领域知识


class MatchConfidence(str, Enum):
    """匹配置信度"""
    LOW = "low"           # 低匹配（0-0.3）
    MEDIUM = "medium"     # 中匹配（0.3-0.7）
    HIGH = "high"         # 高匹配（0.7-0.9）
    EXCELLENT = "excellent"  # 极佳匹配（0.9-1.0）


class FeedbackType(str, Enum):
    """反馈类型"""
    THUMBS_UP = "thumbs_up"
    THUMBS_DOWN = "thumbs_down"
    DETAILED = "detailed"


# ========================================
# 简历相关模型
# ========================================

class Education(BaseModel):
    """教育经历"""
    degree: str = Field(..., description="学位/学历")
    major: str = Field(..., description="专业")
    school: str = Field(..., description="学校名称")
    graduation_year: Optional[int] = Field(None, description="毕业年份")
    gpa: Optional[float] = Field(None, ge=0.0, le=4.0, description="GPA成绩")


class WorkExperience(BaseModel):
    """工作经历"""
    company: str = Field(..., description="公司名称")
    position: str = Field(..., description="职位")
    start_date: str = Field(..., description="开始时间")
    end_date: Optional[str] = Field(None, description="结束时间，当前工作可为空")
    description: str = Field(..., description="工作描述")
    achievements: List[str] = Field(default_factory=list, description="主要成就")


class Skill(BaseModel):
    """技能"""
    name: str = Field(..., description="技能名称")
    category: SkillCategory = Field(..., description="技能分类")
    level: int = Field(..., ge=1, le=5, description="技能水平 1-5")
    years_of_experience: Optional[int] = Field(None, ge=0, description="使用年限")


class Project(BaseModel):
    """项目经历"""
    name: str = Field(..., description="项目名称")
    description: str = Field(..., description="项目描述")
    role: str = Field(..., description="项目角色")
    technologies: List[str] = Field(default_factory=list, description="使用技术")
    start_date: Optional[str] = Field(None, description="开始时间")
    end_date: Optional[str] = Field(None, description="结束时间")
    achievements: List[str] = Field(default_factory=list, description="项目成果")


class ParsedResume(BaseModel):
    """解析后的简历数据"""
    personal_info: Dict[str, Any] = Field(..., description="个人信息（姓名、联系方式等）")
    education: List[Education] = Field(default_factory=list, description="教育经历")
    work_experience: List[WorkExperience] = Field(default_factory=list, description="工作经历")
    skills: List[Skill] = Field(default_factory=list, description="技能列表")
    projects: List[Project] = Field(default_factory=list, description="项目经历")
    certifications: List[str] = Field(default_factory=list, description="证书/资质")
    languages: List[Dict[str, Any]] = Field(default_factory=list, description="语言能力")
    summary: str = Field(..., description="简历摘要")
    experience_level: ExperienceLevel = Field(..., description="推断的经验级别")


# ========================================
# 岗位相关模型
# ========================================

class JobPosition(BaseModel):
    """岗位信息"""
    job_id: str = Field(..., description="岗位ID")
    title: str = Field(..., description="岗位名称")
    company: str = Field(..., description="公司名称")
    department: Optional[str] = Field(None, description="部门")
    location: str = Field(..., description="工作地点")
    job_type: JobType = Field(..., description="岗位类型")
    experience_level: ExperienceLevel = Field(..., description="经验要求")
    salary_range: Optional[Dict[str, Union[int, str]]] = Field(None, description="薪资范围")
    required_skills: List[str] = Field(..., description="必需技能")
    preferred_skills: List[str] = Field(default_factory=list, description="优选技能")
    job_description: str = Field(..., description="岗位描述")
    responsibilities: List[str] = Field(default_factory=list, description="工作职责")
    requirements: List[str] = Field(default_factory=list, description="任职要求")
    benefits: List[str] = Field(default_factory=list, description="福利待遇")
    posted_date: datetime = Field(..., description="发布日期")
    deadline: Optional[datetime] = Field(None, description="截止日期")
    contact_info: Optional[Dict[str, str]] = Field(None, description="联系信息")


# ========================================
# 匹配相关模型
# ========================================

class MatchReason(BaseModel):
    """匹配原因"""
    aspect: str = Field(..., description="匹配方面：技能、经验、教育等")
    score: float = Field(..., ge=0.0, le=1.0, description="该方面匹配分数")
    details: str = Field(..., description="具体匹配说明")
    matched_items: List[str] = Field(default_factory=list, description="匹配的具体项目")
    missing_items: List[str] = Field(default_factory=list, description="缺失的项目")


class JobMatch(BaseModel):
    """岗位匹配结果"""
    job_position: JobPosition = Field(..., description="岗位信息")
    overall_score: float = Field(..., ge=0.0, le=1.0, description="总体匹配分数")
    confidence: MatchConfidence = Field(..., description="匹配置信度")
    match_reasons: List[MatchReason] = Field(..., description="匹配原因分析")
    strengths: List[str] = Field(default_factory=list, description="候选人优势")
    weaknesses: List[str] = Field(default_factory=list, description="需要提升的方面")
    recommendations: List[str] = Field(default_factory=list, description="建议和改进意见")


# ========================================
# API 请求/响应模型
# ========================================

class ResumeAnalysisRequest(BaseModel):
    """简历分析请求"""
    resume_text: str = Field(..., description="简历文本内容", min_length=100, max_length=20000)
    resume_format: Optional[str] = Field("text", description="简历格式：text, pdf, doc")
    user_preferences: Optional[Dict[str, Any]] = Field(default_factory=dict, description="用户偏好")
    target_positions: Optional[List[str]] = Field(default_factory=list, description="目标职位关键词")
    location_preference: Optional[str] = Field(None, description="期望工作地点")
    salary_expectation: Optional[Dict[str, Union[int, str]]] = Field(None, description="期望薪资")
    session_id: Optional[str] = Field(None, description="会话ID")


class JobMatchResponse(BaseModel):
    """岗位匹配响应"""
    request_id: str = Field(..., description="请求ID")
    parsed_resume: ParsedResume = Field(..., description="解析后的简历")
    matched_positions: List[JobMatch] = Field(..., description="匹配的岗位列表")
    total_positions_found: int = Field(..., description="找到的岗位总数")
    search_filters: Dict[str, Any] = Field(default_factory=dict, description="使用的搜索过滤条件")
    processing_time: float = Field(..., description="处理时间（秒）")
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class DocumentMetadata(BaseModel):
    """文档元数据"""
    doc_id: str = Field(..., description="文档ID")
    title: Optional[str] = Field(None, description="文档标题")
    category: Optional[str] = Field(None, description="文档分类")
    tags: List[str] = Field(default_factory=list, description="标签")
    created_at: Optional[datetime] = Field(None, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")
    author: Optional[str] = Field(None, description="作者")
    version: Optional[str] = Field(None, description="版本")
    extra: Dict[str, Any] = Field(default_factory=dict, description="额外信息")


class SearchResult(BaseModel):
    """向量搜索结果"""
    doc_id: Optional[str] = Field(None, description="文档ID")  # 更改为可选
    content: str = Field(..., description="文档内容")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")
    score: float = Field(..., ge=0.0, le=1.0, description="相似度分数")
    source: str = Field(default="", description="数据来源")
    category: str = Field(default="", description="文档分类")


# ========================================
# 反馈相关模型
# ========================================

class FeedbackRequest(BaseModel):
    """用户反馈请求"""
    request_id: str = Field(..., description="关联的请求ID")
    job_id: Optional[str] = Field(None, description="关联的岗位ID")
    feedback_type: FeedbackType = Field(..., description="反馈类型")
    rating: Optional[int] = Field(None, ge=1, le=5, description="评分 1-5")
    comment: Optional[str] = Field(None, max_length=1000, description="详细评论")
    is_helpful: Optional[bool] = Field(None, description="推荐是否有帮助")
    suggested_improvement: Optional[str] = Field(None, max_length=500, description="改进建议")


class FeedbackResponse(BaseModel):
    """反馈响应"""
    feedback_id: str = Field(..., description="反馈ID")
    message: str = Field(..., description="响应消息")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")


# ========================================
# 系统相关模型
# ========================================

class HealthCheck(BaseModel):
    """健康检查响应"""
    status: str = Field(..., description="服务状态")
    timestamp: datetime = Field(default_factory=datetime.now, description="检查时间")
    version: str = Field(..., description="服务版本")
    components: Dict[str, str] = Field(..., description="各组件状态")
    

class MetricsResponse(BaseModel):
    """系统指标响应"""
    total_requests: int = Field(..., description="总请求数")
    success_rate: float = Field(..., description="成功率")
    average_response_time: float = Field(..., description="平均响应时间")
    vector_db_status: str = Field(..., description="向量数据库状态")
    embedding_service_status: str = Field(..., description="嵌入服务状态")
    ai_model_status: str = Field(..., description="AI模型状态")
    feishu_api_status: str = Field(..., description="飞书API状态")


class EmbeddingRequest(BaseModel):
    """向量嵌入请求"""
    text: str = Field(..., min_length=1, max_length=10000, description="待嵌入的文本")
    

class EmbeddingResponse(BaseModel):
    """向量嵌入响应"""
    vector: List[float] = Field(..., description="向量表示")
    dimension: int = Field(..., description="向量维度")
    model_name: str = Field(..., description="使用的模型名称")


# ========================================
# 飞书API相关模型
# ========================================

class FeishuJobSyncRequest(BaseModel):
    """飞书岗位同步请求"""
    department_ids: Optional[List[str]] = Field(None, description="部门ID列表，为空则同步所有部门")
    job_status: Optional[List[str]] = Field(None, description="岗位状态过滤")
    sync_mode: str = Field("incremental", description="同步模式: full, incremental")


class FeishuJobSyncResponse(BaseModel):
    """飞书岗位同步响应"""
    sync_id: str = Field(..., description="同步任务ID")
    total_jobs: int = Field(..., description="总岗位数")
    synced_jobs: int = Field(..., description="已同步岗位数")
    failed_jobs: int = Field(..., description="同步失败岗位数")
    processing_time: float = Field(..., description="处理时间")
    status: str = Field(..., description="同步状态")
    timestamp: datetime = Field(default_factory=datetime.now, description="同步时间")