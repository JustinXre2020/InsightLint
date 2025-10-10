#!/usr/bin/env python3
"""
简历匹配系统核心组件测试
测试简历解析、岗位匹配等核心功能
"""

import sys
import os
import asyncio
import time
from typing import Dict, Any

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.embedding import EmbeddingService
from app.services.ai_model import AIModelService
from app.services.resume_parser import ResumeParsingService
from app.services.job_matching import JobMatchingService
from app.models.schemas import ResumeAnalysisRequest, JobPosition, ExperienceLevel, JobType


def print_test_header(title: str):
    """打印测试标题"""
    print(f"\n{'='*60}")
    print(f"🧪 {title}")
    print(f"{'='*60}")


def print_test_result(success: bool, message: str):
    """打印测试结果"""
    icon = "✅" if success else "❌"
    print(f"{icon} {message}")


async def test_embedding_service():
    """测试嵌入服务"""
    print_test_header("测试 Embedding 服务")
    
    try:
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
        
        # 测试简历文本向量化
        resume_text = "张三，软件工程师，3年Python开发经验，熟悉Django、FastAPI框架"
        vector = await embedding_service.encode_text(resume_text)
        
        print_test_result(True, f"文本向量化成功 - 维度: {len(vector)}")
        
        # 测试批量处理
        test_texts = [
            "Python后端工程师",
            "前端React开发者", 
            "数据科学家",
            "DevOps工程师"
        ]
        
        batch_vectors = await embedding_service.encode_batch(test_texts)
        print_test_result(True, f"批量向量化成功 - {len(batch_vectors)} 个向量")
        
        # 测试相似度计算
        similarity = await embedding_service.compute_similarity(
            "I am a Python developer", 
            "Looking for Python programming job"
        )
        print_test_result(True, f"相似度计算成功 - 相似度: {similarity:.3f}")
        
        return True, embedding_service
        
    except Exception as e:
        print_test_result(False, f"Embedding 服务测试失败: {str(e)}")
        return False, None


async def test_resume_parsing():
    """测试简历解析服务"""
    print_test_header("测试简历解析服务")
    
    try:
        # 创建 AI 模型服务
        ai_service = AIModelService()
        resume_parser = ResumeParsingService(ai_service)
        
        # 测试简历文本
        sample_resume = """
        张三
        联系方式: 13800138000, zhangsan@email.com
        地址: 北京市海淀区
        
        教育经历:
        2018-2022 北京大学 计算机科学与技术 本科 GPA: 3.7
        
        工作经历:
        2022.07-至今 字节跳动 后端工程师
        - 负责用户服务系统开发，使用Python、Django框架
        - 参与微服务架构设计，使用Docker、Kubernetes部署
        - 优化数据库查询性能，响应时间减少30%
        
        项目经历:
        电商推荐系统 (2023.01-2023.06)
        - 使用Python、TensorFlow开发推荐算法
        - 处理百万级用户数据，推荐准确率提升15%
        
        技能:
        - 编程语言: Python, Java, JavaScript
        - 框架: Django, FastAPI, Spring Boot
        - 数据库: MySQL, Redis, MongoDB  
        - 工具: Docker, Git, Jenkins
        
        证书:
        - AWS云计算架构师认证
        - PMP项目管理认证
        """
        
        print("📝 开始解析测试简历...")
        start_time = time.time()
        
        parsed_resume = await resume_parser.parse_resume(sample_resume)
        
        parse_time = time.time() - start_time
        print_test_result(True, f"简历解析完成 - 耗时: {parse_time:.2f}s")
        
        # 验证解析结果
        print(f"   👤 个人信息: {parsed_resume.personal_info}")
        print(f"   🎓 教育经历: {len(parsed_resume.education)} 条")
        print(f"   💼 工作经历: {len(parsed_resume.work_experience)} 条") 
        print(f"   🔧 技能数量: {len(parsed_resume.skills)} 项")
        print(f"   📋 项目经历: {len(parsed_resume.projects)} 个")
        print(f"   📜 证书数量: {len(parsed_resume.certifications)} 个")
        print(f"   💪 经验级别: {parsed_resume.experience_level.value}")
        
        # 验证关键技能提取
        skill_names = [skill.name for skill in parsed_resume.skills]
        expected_skills = ["Python", "Django", "MySQL", "Docker"]
        found_skills = [skill for skill in expected_skills if any(skill.lower() in s.lower() for s in skill_names)]
        
        if len(found_skills) >= 2:
            print_test_result(True, f"技能提取准确 - 找到: {found_skills}")
        else:
            print_test_result(False, f"技能提取不够准确 - 仅找到: {found_skills}")
        
        return True, parsed_resume
        
    except Exception as e:
        print_test_result(False, f"简历解析测试失败: {str(e)}")
        return False, None


def create_sample_jobs():
    """创建示例岗位数据"""
    from datetime import datetime
    
    jobs = [
        JobPosition(
            job_id="job_001",
            title="Python后端工程师",
            company="字节跳动",
            location="北京",
            job_type=JobType.FULL_TIME,
            experience_level=ExperienceLevel.MID_LEVEL,
            required_skills=["Python", "Django", "MySQL", "Redis"],
            preferred_skills=["FastAPI", "Docker", "Kubernetes"],
            job_description="负责后端服务开发，熟悉Python Web框架",
            responsibilities=["开发Web服务", "数据库设计", "API接口开发"],
            requirements=["3年以上Python经验", "熟悉Web框架", "了解数据库"],
            posted_date=datetime.now()
        ),
        JobPosition(
            job_id="job_002", 
            title="前端React开发工程师",
            company="腾讯",
            location="深圳",
            job_type=JobType.FULL_TIME,
            experience_level=ExperienceLevel.MID_LEVEL,
            required_skills=["JavaScript", "React", "TypeScript"],
            preferred_skills=["Vue", "Node.js", "Webpack"],
            job_description="负责前端页面开发，使用React技术栈",
            responsibilities=["前端开发", "用户交互设计"],
            requirements=["3年前端经验", "熟悉React"],
            posted_date=datetime.now()
        ),
        JobPosition(
            job_id="job_003",
            title="全栈工程师",
            company="阿里巴巴",
            location="杭州", 
            job_type=JobType.FULL_TIME,
            experience_level=ExperienceLevel.SENIOR,
            required_skills=["Python", "JavaScript", "MySQL", "React"],
            preferred_skills=["Django", "FastAPI", "Docker"],
            job_description="负责全栈开发，前后端技术都要熟悉",
            responsibilities=["全栈开发", "架构设计"],
            requirements=["5年以上开发经验", "前后端都熟练"],
            posted_date=datetime.now()
        )
    ]
    
    return jobs


async def test_job_matching(parsed_resume, embedding_service):
    """测试岗位匹配服务"""
    print_test_header("测试岗位匹配服务")
    
    try:
        # 创建岗位匹配服务
        ai_service = AIModelService()
        job_matcher = JobMatchingService(None, embedding_service, ai_service)  # 无向量数据库
        
        # 创建示例岗位
        sample_jobs = create_sample_jobs()
        print(f"📋 创建了 {len(sample_jobs)} 个示例岗位")
        
        # 测试单个岗位匹配
        print("\n🎯 测试岗位匹配算法...")
        
        for i, job in enumerate(sample_jobs, 1):
            match_result = await job_matcher._calculate_job_match(
                parsed_resume, job, location_preference="北京"
            )
            
            print(f"\n   {i}. 岗位: {job.title} ({job.company})")
            print(f"      总体匹配分数: {match_result.overall_score:.3f}")
            print(f"      匹配置信度: {match_result.confidence.value}")
            print(f"      优势: {', '.join(match_result.strengths[:2])}")
            
            if match_result.weaknesses:
                print(f"      改进建议: {', '.join(match_result.weaknesses[:2])}")
        
        print_test_result(True, "岗位匹配算法测试完成")
        
        # 测试匹配原因分析
        best_match = max(
            [await job_matcher._calculate_job_match(parsed_resume, job) 
             for job in sample_jobs],
            key=lambda x: x.overall_score
        )
        
        print(f"\n🏆 最佳匹配岗位: {best_match.job_position.title}")
        print("   匹配原因分析:")
        for reason in best_match.match_reasons[:3]:
            print(f"     - {reason.aspect}: {reason.score:.3f} - {reason.details}")
        
        return True
        
    except Exception as e:
        print_test_result(False, f"岗位匹配测试失败: {str(e)}")
        return False


async def test_integration():
    """集成测试"""
    print_test_header("集成测试 - 完整流程")
    
    try:
        # 模拟完整的简历匹配流程
        request = ResumeAnalysisRequest(
            resume_text="""
            李四，高级软件工程师
            手机: 13900139000  邮箱: lisi@email.com
            
            工作经验:
            2020-至今 美团 高级后端工程师
            - 负责订单系统架构设计和开发
            - 使用Python、Go语言开发微服务
            - 团队技术负责人，管理5人团队
            
            技能: Python, Go, MySQL, Redis, Kafka, Docker, Kubernetes
            """,
            target_positions=["技术负责人", "架构师"],
            location_preference="北京"
        )
        
        print("🔄 开始完整的简历匹配流程...")
        
        # 1. 嵌入服务测试
        embedding_success, embedding_service = await test_embedding_service()
        if not embedding_success:
            return False
        
        # 2. 简历解析测试  
        parse_success, parsed_resume = await test_resume_parsing()
        if not parse_success:
            return False
        
        # 3. 岗位匹配测试
        match_success = await test_job_matching(parsed_resume, embedding_service)
        if not match_success:
            return False
        
        print_test_result(True, "集成测试全部通过！")
        return True
        
    except Exception as e:
        print_test_result(False, f"集成测试失败: {str(e)}")
        return False


async def main():
    """主测试函数"""
    print("🚀 ResumeMatch 核心组件测试")
    print(f"{'='*60}")
    
    start_time = time.time()
    
    # 运行所有测试
    success = await test_integration()
    
    total_time = time.time() - start_time
    
    print(f"\n{'='*60}")
    print(f"📊 测试总结")
    print(f"{'='*60}")
    print(f"⏱️  总耗时: {total_time:.2f} 秒")
    print(f"🎯 测试结果: {'全部通过' if success else '部分失败'}")
    
    if success:
        print("✅ 系统核心功能正常，可以启动服务！")
    else:
        print("❌ 系统存在问题，请检查配置和依赖")
    
    return success


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️ 测试被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 测试过程中发生异常: {str(e)}")
        sys.exit(1)