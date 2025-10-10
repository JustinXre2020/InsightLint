"""
简历解析服务模块
使用AI模型解析简历内容，提取结构化信息
"""
import re
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from loguru import logger

from app.services.ai_model import AIModelService
from app.models.schemas import (
    ParsedResume, Education, WorkExperience, Skill, Project,
    SkillCategory, ExperienceLevel
)


class ResumeParsingService:
    """简历解析服务"""
    
    def __init__(self, ai_model_service: AIModelService):
        self.ai_model = ai_model_service
        
        # 技能关键词映射
        self.skill_keywords = {
            SkillCategory.PROGRAMMING: [
                "python", "java", "javascript", "typescript", "go", "rust", "c++", "c#",
                "php", "ruby", "swift", "kotlin", "scala", "r", "matlab", "sql"
            ],
            SkillCategory.FRAMEWORK: [
                "react", "vue", "angular", "django", "flask", "fastapi", "spring", "springboot",
                "express", "nodejs", "laravel", "rails", "tensorflow", "pytorch", "keras"
            ],
            SkillCategory.DATABASE: [
                "mysql", "postgresql", "mongodb", "redis", "elasticsearch", "oracle",
                "sqlite", "cassandra", "dynamodb", "neo4j"
            ],
            SkillCategory.TOOLS: [
                "docker", "kubernetes", "jenkins", "gitlab", "github", "aws", "azure", "gcp",
                "terraform", "ansible", "nginx", "apache", "linux", "git", "vscode"
            ],
            SkillCategory.SOFT_SKILLS: [
                "领导力", "团队协作", "沟通能力", "项目管理", "解决问题", "学习能力",
                "创新思维", "时间管理", "演讲", "培训"
            ]
        }
    
    async def parse_resume(self, resume_text: str) -> ParsedResume:
        """
        解析简历文本，提取结构化信息
        
        Args:
            resume_text: 简历文本内容
            
        Returns:
            ParsedResume: 解析后的简历数据
        """
        logger.info("Starting resume parsing...")
        
        try:
            # 使用AI模型进行初始解析
            ai_parsed_data = await self._ai_parse_resume(resume_text)
            
            # 后处理和数据清洗
            cleaned_data = self._post_process_resume_data(ai_parsed_data, resume_text)
            
            # 构建ParsedResume对象
            parsed_resume = self._build_parsed_resume(cleaned_data, resume_text)
            
            logger.info("Resume parsing completed successfully")
            return parsed_resume
            
        except Exception as e:
            logger.error(f"Error parsing resume: {e}")
            # 返回一个基本的解析结果
            return self._create_fallback_resume(resume_text)
    
    async def _ai_parse_resume(self, resume_text: str) -> Dict[str, Any]:
        """使用AI模型解析简历"""
        
        parsing_prompt = f"""
请解析以下简历内容，并以JSON格式返回结构化数据。请提取以下信息：

1. 个人信息（姓名、电话、邮箱、地址等）
2. 教育经历（学位、专业、学校、毕业年份、GPA）
3. 工作经历（公司、职位、时间、描述、成就）
4. 技能列表（编程语言、框架、工具、软技能等）
5. 项目经历（项目名称、描述、角色、技术栈、成果）
6. 证书资质
7. 语言能力
8. 简历摘要

简历内容：
{resume_text}

请返回JSON格式，包含以下字段：
{{
  "personal_info": {{"name": "", "phone": "", "email": "", "address": ""}},
  "education": [
    {{"degree": "", "major": "", "school": "", "graduation_year": null, "gpa": null}}
  ],
  "work_experience": [
    {{"company": "", "position": "", "start_date": "", "end_date": "", "description": "", "achievements": []}}
  ],
  "skills": [
    {{"name": "", "category": "", "level": 3, "years_of_experience": null}}
  ],
  "projects": [
    {{"name": "", "description": "", "role": "", "technologies": [], "achievements": []}}
  ],
  "certifications": [],
  "languages": [],
  "summary": ""
}}

请确保返回有效的JSON格式。
"""
        
        try:
            response = await self.ai_model.generate_response(parsing_prompt)
            
            # 尝试提取JSON内容
            json_match = re.search(r'```json\s*(.*?)\s*```', response, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                # 如果没有找到代码块，尝试直接解析整个响应
                json_str = response.strip()
            
            import json
            parsed_data = json.loads(json_str)
            
            logger.info("AI resume parsing successful")
            return parsed_data
            
        except Exception as e:
            logger.error(f"AI resume parsing failed: {e}")
            # 返回空的结构化数据
            return self._get_empty_resume_structure()
    
    def _post_process_resume_data(self, ai_data: Dict[str, Any], original_text: str) -> Dict[str, Any]:
        """后处理AI解析的数据"""
        
        # 使用规则增强技能提取
        enhanced_skills = self._extract_skills_with_rules(original_text)
        
        # 合并AI提取的技能和规则提取的技能
        ai_skills = ai_data.get("skills", [])
        all_skills = self._merge_skills(ai_skills, enhanced_skills)
        ai_data["skills"] = all_skills
        
        # 推断经验级别
        experience_level = self._infer_experience_level(ai_data)
        ai_data["experience_level"] = experience_level
        
        # 清理和验证数据
        ai_data = self._validate_and_clean_data(ai_data)
        
        return ai_data
    
    def _extract_skills_with_rules(self, text: str) -> List[Dict[str, Any]]:
        """使用规则提取技能"""
        found_skills = []
        text_lower = text.lower()
        
        for category, keywords in self.skill_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    # 尝试推断技能水平
                    level = self._infer_skill_level(keyword, text_lower)
                    
                    found_skills.append({
                        "name": keyword.title(),
                        "category": category.value,
                        "level": level,
                        "years_of_experience": None
                    })
        
        # 去重
        unique_skills = []
        seen_skills = set()
        
        for skill in found_skills:
            skill_key = (skill["name"].lower(), skill["category"])
            if skill_key not in seen_skills:
                seen_skills.add(skill_key)
                unique_skills.append(skill)
        
        return unique_skills
    
    def _infer_skill_level(self, skill: str, text: str) -> int:
        """推断技能水平"""
        
        # 查找技能相关的上下文
        skill_pattern = rf'.{{{0,50}}}{re.escape(skill)}.{{{0,50}}}'
        matches = re.finditer(skill_pattern, text, re.IGNORECASE)
        
        level_indicators = {
            5: ["专家", "资深", "架构师", "技术负责人", "技术总监"],
            4: ["高级", "熟练", "精通", "丰富经验", "5年以上"],
            3: ["熟悉", "掌握", "使用", "经验", "2-5年"],
            2: ["了解", "学习", "接触", "1-2年"],
            1: ["基础", "初级", "入门", "半年以下"]
        }
        
        context_text = " ".join([match.group() for match in matches])
        
        for level, indicators in level_indicators.items():
            if any(indicator in context_text for indicator in indicators):
                return level
        
        return 3  # 默认中等水平
    
    def _merge_skills(self, ai_skills: List[Dict], rule_skills: List[Dict]) -> List[Dict]:
        """合并AI提取和规则提取的技能"""
        
        # 创建技能映射
        skill_map = {}
        
        # 首先添加AI提取的技能
        for skill in ai_skills:
            key = (skill.get("name", "").lower(), skill.get("category", ""))
            skill_map[key] = skill
        
        # 添加规则提取的技能（如果不存在）
        for skill in rule_skills:
            key = (skill.get("name", "").lower(), skill.get("category", ""))
            if key not in skill_map:
                skill_map[key] = skill
        
        return list(skill_map.values())
    
    def _infer_experience_level(self, resume_data: Dict[str, Any]) -> str:
        """推断经验级别"""
        
        work_experience = resume_data.get("work_experience", [])
        
        if not work_experience:
            return ExperienceLevel.JUNIOR.value
        
        # 计算总工作年限
        total_years = 0
        current_year = datetime.now().year
        
        for exp in work_experience:
            try:
                start_year = self._extract_year_from_date(exp.get("start_date", ""))
                end_year = self._extract_year_from_date(exp.get("end_date", "")) or current_year
                
                if start_year and end_year:
                    years = max(0, end_year - start_year)
                    total_years += years
            
            except Exception:
                continue
        
        # 根据年限判断级别
        if total_years < 1:
            return ExperienceLevel.INTERN.value
        elif total_years < 2:
            return ExperienceLevel.JUNIOR.value
        elif total_years < 5:
            return ExperienceLevel.MID_LEVEL.value
        elif total_years < 8:
            return ExperienceLevel.SENIOR.value
        elif total_years < 12:
            return ExperienceLevel.LEAD.value
        else:
            return ExperienceLevel.EXPERT.value
    
    def _extract_year_from_date(self, date_str: str) -> Optional[int]:
        """从日期字符串中提取年份"""
        if not date_str:
            return None
        
        # 尝试匹配各种日期格式中的年份
        year_patterns = [
            r'(\d{4})',  # 直接的年份
            r'(\d{4})[年\-/]',  # 年份后跟年/分隔符
        ]
        
        for pattern in year_patterns:
            match = re.search(pattern, str(date_str))
            if match:
                try:
                    year = int(match.group(1))
                    if 1900 <= year <= datetime.now().year + 1:
                        return year
                except ValueError:
                    continue
        
        return None
    
    def _validate_and_clean_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证和清理数据"""
        
        # 确保必需字段存在
        required_fields = [
            "personal_info", "education", "work_experience", 
            "skills", "projects", "certifications", "languages", "summary"
        ]
        
        for field in required_fields:
            if field not in data:
                data[field] = [] if field != "personal_info" and field != "summary" else {}
                if field == "summary":
                    data[field] = ""
        
        # 清理空值和无效数据
        if isinstance(data.get("education"), list):
            data["education"] = [edu for edu in data["education"] if edu.get("school")]
        
        if isinstance(data.get("work_experience"), list):
            data["work_experience"] = [exp for exp in data["work_experience"] if exp.get("company")]
        
        if isinstance(data.get("skills"), list):
            data["skills"] = [skill for skill in data["skills"] if skill.get("name")]
        
        return data
    
    def _build_parsed_resume(self, data: Dict[str, Any], original_text: str) -> ParsedResume:
        """构建ParsedResume对象"""
        
        # 构建教育经历
        education_list = []
        for edu_data in data.get("education", []):
            try:
                education = Education(
                    degree=edu_data.get("degree", ""),
                    major=edu_data.get("major", ""),
                    school=edu_data.get("school", ""),
                    graduation_year=edu_data.get("graduation_year"),
                    gpa=edu_data.get("gpa")
                )
                education_list.append(education)
            except Exception as e:
                logger.warning(f"Invalid education data: {e}")
        
        # 构建工作经历
        work_exp_list = []
        for exp_data in data.get("work_experience", []):
            try:
                work_exp = WorkExperience(
                    company=exp_data.get("company", ""),
                    position=exp_data.get("position", ""),
                    start_date=exp_data.get("start_date", ""),
                    end_date=exp_data.get("end_date"),
                    description=exp_data.get("description", ""),
                    achievements=exp_data.get("achievements", [])
                )
                work_exp_list.append(work_exp)
            except Exception as e:
                logger.warning(f"Invalid work experience data: {e}")
        
        # 构建技能列表
        skills_list = []
        for skill_data in data.get("skills", []):
            try:
                # 验证技能分类
                category = skill_data.get("category", "tools")
                if category not in [cat.value for cat in SkillCategory]:
                    category = SkillCategory.TOOLS.value
                
                skill = Skill(
                    name=skill_data.get("name", ""),
                    category=SkillCategory(category),
                    level=min(5, max(1, skill_data.get("level", 3))),
                    years_of_experience=skill_data.get("years_of_experience")
                )
                skills_list.append(skill)
            except Exception as e:
                logger.warning(f"Invalid skill data: {e}")
        
        # 构建项目经历
        projects_list = []
        for proj_data in data.get("projects", []):
            try:
                project = Project(
                    name=proj_data.get("name", ""),
                    description=proj_data.get("description", ""),
                    role=proj_data.get("role", ""),
                    technologies=proj_data.get("technologies", []),
                    start_date=proj_data.get("start_date"),
                    end_date=proj_data.get("end_date"),
                    achievements=proj_data.get("achievements", [])
                )
                projects_list.append(project)
            except Exception as e:
                logger.warning(f"Invalid project data: {e}")
        
        # 验证经验级别
        try:
            experience_level = ExperienceLevel(data.get("experience_level", ExperienceLevel.MID_LEVEL.value))
        except ValueError:
            experience_level = ExperienceLevel.MID_LEVEL
        
        return ParsedResume(
            personal_info=data.get("personal_info", {}),
            education=education_list,
            work_experience=work_exp_list,
            skills=skills_list,
            projects=projects_list,
            certifications=data.get("certifications", []),
            languages=data.get("languages", []),
            summary=data.get("summary", self._generate_summary(original_text)),
            experience_level=experience_level
        )
    
    def _generate_summary(self, resume_text: str) -> str:
        """生成简历摘要"""
        # 简单的摘要生成逻辑
        lines = resume_text.split('\n')
        relevant_lines = [line.strip() for line in lines if line.strip() and len(line.strip()) > 20]
        
        if relevant_lines:
            return relevant_lines[0][:200] + ("..." if len(relevant_lines[0]) > 200 else "")
        
        return "无法生成简历摘要"
    
    def _create_fallback_resume(self, resume_text: str) -> ParsedResume:
        """创建备用的简历解析结果"""
        return ParsedResume(
            personal_info={"note": "解析失败，请手动检查简历内容"},
            education=[],
            work_experience=[],
            skills=[],
            projects=[],
            certifications=[],
            languages=[],
            summary=self._generate_summary(resume_text),
            experience_level=ExperienceLevel.MID_LEVEL
        )
    
    def _get_empty_resume_structure(self) -> Dict[str, Any]:
        """获取空的简历结构"""
        return {
            "personal_info": {},
            "education": [],
            "work_experience": [],
            "skills": [],
            "projects": [],
            "certifications": [],
            "languages": [],
            "summary": "",
            "experience_level": ExperienceLevel.MID_LEVEL.value
        }