"""AI 模型服务模块 - 负责调用各种AI模型进行文本分析"""

import asyncio
import json
from typing import List, Dict, Any, Optional
import httpx
from loguru import logger

from app.core.config import settings
from app.core.exceptions import AIModelException


class AIModelService:
    """AI 模型服务类"""
    
    def __init__(self):
        self.ark_endpoint = settings.ARK_MODEL_ENDPOINT
        self.ark_api_key = settings.ARK_MODEL_API_KEY
        self.ark_model = settings.ARK_MODEL_NAME
        self.openai_api_key = settings.OPENAI_API_KEY
        self.openai_model = settings.OPENAI_MODEL
        self.timeout = settings.REQUEST_TIMEOUT
    
    async def generate_response(self, prompt: str) -> str:
        """
        生成AI响应
        
        Args:
            prompt: 输入提示
            
        Returns:
            AI模型的响应文本
        """
        try:
            # 优先使用 Ark Model
            if self.ark_api_key:
                return await self._call_ark_model(prompt)
            # 备用 OpenAI
            elif self.openai_api_key:
                return await self._call_openai_model(prompt)
            else:
                raise AIModelException("No API key configured for any AI model")
                
        except Exception as e:
            logger.error(f"AI model generation failed: {str(e)}")
            # 返回降级响应
            return self._get_fallback_response()
    
    async def _call_ark_model(self, prompt: str) -> str:
        """调用 Ark Model API"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                headers = {
                    "Authorization": f"Bearer {self.ark_api_key}",
                    "Content-Type": "application/json"
                }
                
                payload = {
                    "model": self.ark_model,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 4000
                }
                
                response = await client.post(
                    f"{self.ark_endpoint}/chat/completions",
                    json=payload,
                    headers=headers
                )
                
                response.raise_for_status()
                result = response.json()
                
                return result["choices"][0]["message"]["content"].strip()
                
        except httpx.HTTPStatusError as e:
            logger.error(f"Ark Model API error: {e.response.status_code} - {e.response.text}")
            if self.openai_api_key:
                logger.info("Falling back to OpenAI API")
                return await self._call_openai_model(prompt)
            else:
                raise AIModelException(f"Ark Model API failed: {e}")
        
        except Exception as e:
            logger.error(f"Ark Model request failed: {str(e)}")
            if self.openai_api_key:
                return await self._call_openai_model(prompt)
            else:
                raise AIModelException(f"Ark Model failed: {str(e)}")
    
    async def _call_openai_model(self, prompt: str) -> str:
        """调用 OpenAI API"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                headers = {
                    "Authorization": f"Bearer {self.openai_api_key}",
                    "Content-Type": "application/json"
                }
                
                payload = {
                    "model": self.openai_model,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 4000
                }
                
                response = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    json=payload,
                    headers=headers
                )
                
                response.raise_for_status()
                result = response.json()
                
                return result["choices"][0]["message"]["content"].strip()
                
        except httpx.HTTPStatusError as e:
            logger.error(f"OpenAI API error: {e.response.status_code} - {e.response.text}")
            raise AIModelException(f"OpenAI API failed: {e}")
        
        except Exception as e:
            logger.error(f"OpenAI request failed: {str(e)}")
            raise AIModelException(f"OpenAI failed: {str(e)}")
    
    def _get_fallback_response(self) -> str:
        """获取降级响应"""
        return "AI服务暂时不可用，请稍后重试或检查API配置。"
    
    async def analyze_resume_content(
        self, 
        resume_text: str,
        analysis_type: str = "full"
    ) -> Dict[str, Any]:
        """
        分析简历内容
        
        Args:
            resume_text: 简历文本
            analysis_type: 分析类型 (full, skills, experience)
            
        Returns:
            分析结果字典
        """
        try:
            if analysis_type == "full":
                prompt = self._build_resume_analysis_prompt(resume_text)
            elif analysis_type == "skills":
                prompt = self._build_skills_analysis_prompt(resume_text)
            elif analysis_type == "experience":
                prompt = self._build_experience_analysis_prompt(resume_text)
            else:
                prompt = self._build_resume_analysis_prompt(resume_text)
            
            response = await self.generate_response(prompt)
            
            # 尝试解析JSON响应
            try:
                return json.loads(response)
            except json.JSONDecodeError:
                logger.warning("AI response is not valid JSON, returning as text")
                return {"analysis": response, "type": analysis_type}
                
        except Exception as e:
            logger.error(f"Resume analysis failed: {str(e)}")
            return {"error": str(e), "type": analysis_type}
    
    def _build_resume_analysis_prompt(self, resume_text: str) -> str:
        """构建简历分析提示"""
        return f"""
请分析以下简历内容，并以JSON格式返回结构化信息：

简历内容：
{resume_text}

请提取以下信息并返回JSON格式：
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

请确保：
1. 技能category使用: programming, framework, database, tools, soft_skills, domain
2. level为1-5的整数
3. 所有字段都要填充，没有信息的用空值
4. 返回有效的JSON格式
"""
    
    def _build_skills_analysis_prompt(self, resume_text: str) -> str:
        """构建技能分析提示"""
        return f"""
请分析以下简历中的技能信息：

{resume_text}

请提取所有技能并分类，返回JSON格式：
{{
  "skills": [
    {{"name": "技能名", "category": "分类", "level": 熟练度, "evidence": "证据"}}
  ]
}}

分类包括：programming, framework, database, tools, soft_skills, domain
熟练度：1-5（1=了解，5=精通）
"""
    
    def _build_experience_analysis_prompt(self, resume_text: str) -> str:
        """构建经验分析提示"""
        return f"""
请分析以下简历的工作经验：

{resume_text}

请评估经验级别并返回JSON：
{{
  "experience_level": "intern|junior|mid_level|senior|lead|expert",
  "total_years": 总年数,
  "key_experiences": ["关键经验1", "关键经验2"],
  "career_highlights": ["亮点1", "亮点2"]
}}
"""
    
    async def generate_job_match_analysis(
        self,
        resume_summary: str,
        job_description: str
    ) -> Dict[str, Any]:
        """
        生成岗位匹配分析
        
        Args:
            resume_summary: 简历摘要
            job_description: 岗位描述
            
        Returns:
            匹配分析结果
        """
        prompt = f"""
请分析简历与岗位的匹配度：

简历摘要：
{resume_summary}

岗位描述：
{job_description}

请返回JSON格式的匹配分析：
{{
  "match_score": 0.85,
  "strengths": ["优势1", "优势2"],
  "weaknesses": ["不足1", "不足2"], 
  "recommendations": ["建议1", "建议2"],
  "key_matches": ["匹配点1", "匹配点2"],
  "missing_skills": ["缺失技能1", "缺失技能2"]
}}

匹配分数范围0-1，越高越匹配。
"""
        
        try:
            response = await self.generate_response(prompt)
            return json.loads(response)
        except Exception as e:
            logger.error(f"Job match analysis failed: {str(e)}")
            return {
                "match_score": 0.5,
                "strengths": [],
                "weaknesses": [], 
                "recommendations": ["请人工审核匹配度"],
                "key_matches": [],
                "missing_skills": []
            }
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            # 测试简单的API调用
            test_prompt = "Hello, please respond with 'OK'."
            response = await self.generate_response(test_prompt)
            
            # 检查响应是否正常
            return len(response.strip()) > 0 and "OK" in response.upper()
            
        except Exception as e:
            logger.error(f"AI model health check failed: {str(e)}")
            return False
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return {
            "ark_model_available": bool(self.ark_api_key),
            "ark_model_name": self.ark_model if self.ark_api_key else None,
            "openai_available": bool(self.openai_api_key),
            "openai_model_name": self.openai_model if self.openai_api_key else None,
            "timeout": self.timeout
        }