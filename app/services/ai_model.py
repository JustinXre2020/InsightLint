"""AI 模型服务模块"""

import asyncio
import json
from typing import List, Dict, Any, Optional
import httpx
from loguru import logger

from app.core.config import settings
from app.core.exceptions import AIModelException
from app.models.schemas import BugAnalysis, FixSuggestion, SearchResult, BugType, SeverityLevel


class AIModelService:
    """AI 模型服务类 - 负责调用 Ark Model 进行 Bug 分析"""
    
    def __init__(self):
        self.ark_endpoint = settings.ARK_MODEL_ENDPOINT
        self.ark_api_key = settings.ARK_MODEL_API_KEY
        self.ark_model = settings.ARK_MODEL_NAME
        self.openai_api_key = settings.OPENAI_API_KEY
        self.openai_model = settings.OPENAI_MODEL
        self.timeout = settings.REQUEST_TIMEOUT
    
    async def analyze_bug(
        self,
        user_query: str,
        code_snippet: Optional[str],
        context_docs: List[SearchResult],
        programming_language: Optional[str] = None
    ) -> Dict[str, Any]:
        """分析 Bug 并生成修复建议"""
        try:
            # 构建提示词
            prompt = self._build_analysis_prompt(
                user_query, code_snippet, context_docs, programming_language
            )
            
            # 调用 AI 模型
            response = await self._call_ark_model(prompt)
            
            # 解析响应
            return self._parse_ai_response(response)
            
        except Exception as e:
            logger.error(f"Failed to analyze bug: {str(e)}")
            raise AIModelException("Failed to analyze bug", str(e))
    
    def _build_analysis_prompt(
        self,
        user_query: str,
        code_snippet: Optional[str],
        context_docs: List[SearchResult],
        programming_language: Optional[str]
    ) -> str:
        """构建分析提示词"""
        
        # 构建上下文信息
        context_section = ""
        if context_docs:
            context_section = "## 相关技术文档\n"
            for i, doc in enumerate(context_docs[:5], 1):  # 限制前5个最相关的文档
                context_section += f"{i}. **{doc.source}** (相似度: {doc.score:.3f})\n"
                context_section += f"   内容: {doc.content[:500]}...\n\n"
        
        # 构建代码片段部分
        code_section = ""
        if code_snippet:
            lang = programming_language or "text"
            code_section = f"## 问题代码\n```{lang}\n{code_snippet}\n```\n\n"
        
        # 主提示词模板
        prompt = f"""你是一个专业的代码问题诊断专家，具有丰富的调试经验。请基于提供的信息进行全面的问题分析。

## 用户问题描述
{user_query}

{code_section}

{context_section}

## 分析要求

请按照以下 JSON 格式提供详细的分析结果：

```json
{{
    "analysis": {{
        "bug_type": "选择: api_misuse, parameter_error, logic_error, performance_issue, security_vulnerability, compatibility_issue, other",
        "severity": "选择: low, medium, high, critical",
        "root_cause": "问题的根本原因分析",
        "affected_components": ["受影响的组件或模块列表"],
        "confidence_score": 0.85  // 0-1之间的置信度
    }},
    "fix_suggestions": [
        {{
            "step_number": 1,
            "description": "修复步骤的简要描述",
            "code_example": "修复后的代码示例（如果适用）",
            "explanation": "为什么这样修复的详细解释",
            "references": ["相关文档或资源链接"]
        }}
        // 可以有多个修复步骤
    ]
}}
```

## 重要约束

1. **必须基于上下文**: 所有建议必须有技术文档支持，不能编造信息
2. **代码正确性**: 提供的代码示例必须语法正确且可执行
3. **完整性**: 修复建议应该是完整的解决方案，包含所有必要步骤
4. **安全性**: 确保修复方案不会引入新的安全问题
5. **最佳实践**: 遵循所涉及技术的最佳实践

如果上下文信息不足以提供准确的诊断，请在 root_cause 中说明需要更多信息。
"""
        
        return prompt
    
    async def _call_ark_model(self, prompt: str) -> str:
        """调用 Ark 模型"""
        if not self.ark_api_key:
            logger.warning("Ark API key not configured, using fallback")
            return await self._call_openai_fallback(prompt)
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                headers = {
                    "Authorization": f"Bearer {self.ark_api_key}",
                    "Content-Type": "application/json"
                }
                
                payload = {
                    "model": self.ark_model,
                    "messages": [
                        {
                            "role": "system",
                            "content": "你是一个专业的代码问题诊断专家，能够准确分析和解决各种编程问题。"
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "temperature": 0.1,  # 较低的温度以获得更一致的结果
                    "max_tokens": 2000
                }
                
                response = await client.post(
                    f"{self.ark_endpoint}/chat/completions",
                    headers=headers,
                    json=payload
                )
                response.raise_for_status()
                
                result = response.json()
                return result["choices"][0]["message"]["content"]
                
        except Exception as e:
            logger.error(f"Ark model call failed: {str(e)}")
            # 降级到 OpenAI
            return await self._call_openai_fallback(prompt)
    
    async def _call_openai_fallback(self, prompt: str) -> str:
        """OpenAI 降级调用"""
        if not self.openai_api_key:
            raise AIModelException("No available AI model configured")
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                headers = {
                    "Authorization": f"Bearer {self.openai_api_key}",
                    "Content-Type": "application/json"
                }
                
                payload = {
                    "model": self.openai_model,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a professional code debugging expert who can accurately analyze and solve various programming problems."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "temperature": 0.1,
                    "max_tokens": 2000
                }
                
                response = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers=headers,
                    json=payload
                )
                response.raise_for_status()
                
                result = response.json()
                return result["choices"][0]["message"]["content"]
                
        except Exception as e:
            logger.error(f"OpenAI fallback call failed: {str(e)}")
            raise AIModelException("All AI model calls failed", str(e))
    
    def _parse_ai_response(self, response: str) -> Dict[str, Any]:
        """解析 AI 模型响应"""
        try:
            # 尝试提取 JSON 部分
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                parsed = json.loads(json_str)
                
                # 验证必要字段
                if "analysis" in parsed and "fix_suggestions" in parsed:
                    return parsed
            
            # 如果无法解析 JSON，创建一个基本响应
            logger.warning("Failed to parse JSON response, creating fallback")
            return self._create_fallback_response(response)
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {str(e)}")
            return self._create_fallback_response(response)
    
    def _create_fallback_response(self, raw_response: str) -> Dict[str, Any]:
        """创建降级响应"""
        return {
            "analysis": {
                "bug_type": "other",
                "severity": "medium",
                "root_cause": "AI 模型响应解析失败，请查看原始响应进行手动分析。",
                "affected_components": ["未知"],
                "confidence_score": 0.3
            },
            "fix_suggestions": [
                {
                    "step_number": 1,
                    "description": "手动分析原始响应",
                    "code_example": None,
                    "explanation": f"AI 模型原始响应：\n{raw_response}",
                    "references": []
                }
            ]
        }
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            test_prompt = "测试连接"
            
            # 先尝试 Ark 模型
            if self.ark_api_key:
                try:
                    await self._call_ark_model(test_prompt)
                    return True
                except:
                    pass
            
            # 降级到 OpenAI
            if self.openai_api_key:
                try:
                    await self._call_openai_fallback(test_prompt)
                    return True
                except:
                    pass
            
            return False
            
        except Exception as e:
            logger.error(f"AI model health check failed: {str(e)}")
            return False