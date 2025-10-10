"""
飞书API服务模块
用于获取岗位信息和其他HR相关数据
"""
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from loguru import logger
import httpx
from app.core.config import settings
from app.models.schemas import JobPosition, JobType, ExperienceLevel, FeishuJobSyncResponse


class FeishuAPIService:
    """飞书API服务"""
    
    def __init__(self):
        self.base_url = settings.FEISHU_BASE_URL
        self.app_id = settings.FEISHU_APP_ID
        self.app_secret = settings.FEISHU_APP_SECRET
        self.access_token = None
        self.token_expires_at = None
        self.client = None
        
    async def initialize(self):
        """初始化服务"""
        logger.info("Initializing Feishu API service...")
        
        # 创建HTTP客户端
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
        )
        
        # 获取访问令牌
        await self._get_access_token()
        
        logger.info("✅ Feishu API service initialized successfully")
    
    async def close(self):
        """关闭服务"""
        if self.client:
            await self.client.aclose()
    
    async def _get_access_token(self) -> str:
        """获取访问令牌"""
        if not self.app_id or not self.app_secret:
            logger.warning("Feishu API credentials not configured")
            return None
        
        # 检查现有令牌是否还有效
        if (self.access_token and 
            self.token_expires_at and 
            datetime.now() < self.token_expires_at):
            return self.access_token
        
        try:
            # 请求新的访问令牌
            url = f"{self.base_url}/open-apis/auth/v3/tenant_access_token/internal"
            payload = {
                "app_id": self.app_id,
                "app_secret": self.app_secret
            }
            
            response = await self.client.post(url, json=payload)
            response.raise_for_status()
            
            data = response.json()
            if data.get("code") == 0:
                self.access_token = data["tenant_access_token"]
                # 令牌有效期通常是2小时，我们提前10分钟刷新
                expires_in = data.get("expire", 7200) - 600
                self.token_expires_at = datetime.now() + timedelta(seconds=expires_in)
                
                logger.info("Feishu access token refreshed successfully")
                return self.access_token
            else:
                logger.error(f"Failed to get Feishu access token: {data}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting Feishu access token: {e}")
            return None
    
    async def _make_request(self, method: str, endpoint: str, **kwargs) -> Optional[Dict[str, Any]]:
        """发送API请求"""
        token = await self._get_access_token()
        if not token:
            return None
        
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        url = f"{self.base_url}{endpoint}"
        
        try:
            response = await self.client.request(
                method=method,
                url=url,
                headers=headers,
                **kwargs
            )
            response.raise_for_status()
            
            data = response.json()
            if data.get("code") == 0:
                return data.get("data", {})
            else:
                logger.error(f"Feishu API error: {data}")
                return None
                
        except Exception as e:
            logger.error(f"Error making Feishu API request: {e}")
            return None
    
    async def get_departments(self) -> List[Dict[str, Any]]:
        """获取部门列表"""
        endpoint = "/open-apis/contact/v3/departments"
        data = await self._make_request("GET", endpoint)
        
        if data:
            return data.get("items", [])
        return []
    
    async def get_job_positions(
        self, 
        department_ids: Optional[List[str]] = None,
        page_size: int = 100,
        status: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        获取岗位信息
        
        Args:
            department_ids: 部门ID列表，为空获取所有部门
            page_size: 每页数量
            status: 岗位状态过滤
        """
        all_jobs = []
        page_token = None
        
        while True:
            # 构建请求参数
            params = {"page_size": page_size}
            if page_token:
                params["page_token"] = page_token
            if department_ids:
                params["department_id_list"] = ",".join(department_ids)
            if status:
                params["status_list"] = ",".join(status)
            
            # TODO: 这里需要替换为实际的飞书招聘API端点
            # 当前使用模拟端点，实际集成时需要更新
            endpoint = "/open-apis/hire/v1/jobs"
            data = await self._make_request("GET", endpoint, params=params)
            
            if not data:
                break
                
            jobs = data.get("items", [])
            all_jobs.extend(jobs)
            
            # 检查是否还有更多页面
            page_token = data.get("page_token")
            if not page_token or not data.get("has_more", False):
                break
        
        logger.info(f"Retrieved {len(all_jobs)} job positions from Feishu")
        return all_jobs
    
    async def get_job_detail(self, job_id: str) -> Optional[Dict[str, Any]]:
        """获取岗位详情"""
        endpoint = f"/open-apis/hire/v1/jobs/{job_id}"
        return await self._make_request("GET", endpoint)
    
    def _parse_job_position(self, job_data: Dict[str, Any]) -> JobPosition:
        """解析飞书岗位数据为标准格式"""
        try:
            # 解析岗位类型
            job_type_mapping = {
                "full_time": JobType.FULL_TIME,
                "part_time": JobType.PART_TIME,
                "contract": JobType.CONTRACT,
                "internship": JobType.INTERNSHIP,
            }
            
            # 解析经验级别
            experience_mapping = {
                "intern": ExperienceLevel.INTERN,
                "junior": ExperienceLevel.JUNIOR,
                "mid": ExperienceLevel.MID_LEVEL,
                "senior": ExperienceLevel.SENIOR,
                "lead": ExperienceLevel.LEAD,
                "expert": ExperienceLevel.EXPERT,
            }
            
            return JobPosition(
                job_id=job_data.get("id", ""),
                title=job_data.get("title", ""),
                company=job_data.get("company", {}).get("name", ""),
                department=job_data.get("department", {}).get("name"),
                location=job_data.get("city", {}).get("name", ""),
                job_type=job_type_mapping.get(
                    job_data.get("employment_type", "").lower(), 
                    JobType.FULL_TIME
                ),
                experience_level=experience_mapping.get(
                    job_data.get("experience_level", "").lower(),
                    ExperienceLevel.MID_LEVEL
                ),
                salary_range=job_data.get("salary_range"),
                required_skills=job_data.get("required_skills", []),
                preferred_skills=job_data.get("preferred_skills", []),
                job_description=job_data.get("description", ""),
                responsibilities=job_data.get("responsibilities", []),
                requirements=job_data.get("requirements", []),
                benefits=job_data.get("benefits", []),
                posted_date=datetime.fromisoformat(
                    job_data.get("create_time", datetime.now().isoformat())
                ),
                deadline=datetime.fromisoformat(job_data["deadline"]) 
                    if job_data.get("deadline") else None,
                contact_info=job_data.get("contact_info", {})
            )
        
        except Exception as e:
            logger.error(f"Error parsing job position: {e}")
            # 返回一个最小化的JobPosition对象
            return JobPosition(
                job_id=job_data.get("id", "unknown"),
                title=job_data.get("title", "Unknown Position"),
                company="Unknown Company",
                location="Unknown",
                job_type=JobType.FULL_TIME,
                experience_level=ExperienceLevel.MID_LEVEL,
                required_skills=[],
                job_description=job_data.get("description", ""),
                posted_date=datetime.now()
            )
    
    async def sync_job_positions(
        self,
        department_ids: Optional[List[str]] = None,
        sync_mode: str = "incremental"
    ) -> FeishuJobSyncResponse:
        """
        同步岗位数据
        
        Args:
            department_ids: 部门ID列表
            sync_mode: 同步模式 full/incremental
        """
        start_time = datetime.now()
        sync_id = f"sync_{int(start_time.timestamp())}"
        
        logger.info(f"Starting job sync {sync_id} in {sync_mode} mode")
        
        try:
            # 获取岗位数据
            raw_jobs = await self.get_job_positions(department_ids=department_ids)
            
            # 解析岗位数据
            parsed_jobs = []
            failed_count = 0
            
            for job_data in raw_jobs:
                try:
                    job_position = self._parse_job_position(job_data)
                    parsed_jobs.append(job_position)
                except Exception as e:
                    logger.error(f"Failed to parse job {job_data.get('id', 'unknown')}: {e}")
                    failed_count += 1
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            logger.info(f"Job sync {sync_id} completed: {len(parsed_jobs)} successful, {failed_count} failed")
            
            # TODO: 这里需要将解析后的岗位数据存储到向量数据库
            # await self._store_jobs_to_vector_db(parsed_jobs)
            
            return FeishuJobSyncResponse(
                sync_id=sync_id,
                total_jobs=len(raw_jobs),
                synced_jobs=len(parsed_jobs),
                failed_jobs=failed_count,
                processing_time=processing_time,
                status="completed"
            )
            
        except Exception as e:
            logger.error(f"Error during job sync: {e}")
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return FeishuJobSyncResponse(
                sync_id=sync_id,
                total_jobs=0,
                synced_jobs=0,
                failed_jobs=0,
                processing_time=processing_time,
                status="failed"
            )
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            # 尝试获取访问令牌
            token = await self._get_access_token()
            
            if token:
                return {
                    "status": "healthy",
                    "message": "Feishu API service is operational",
                    "token_status": "valid"
                }
            else:
                return {
                    "status": "unhealthy",
                    "message": "Failed to obtain access token",
                    "token_status": "invalid"
                }
        
        except Exception as e:
            return {
                "status": "error", 
                "message": f"Health check failed: {str(e)}",
                "token_status": "error"
            }


# 全局服务实例
feishu_service = FeishuAPIService()