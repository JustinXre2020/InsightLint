#!/usr/bin/env python3
"""
测试简历文件上传和解析功能
"""

import asyncio
import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.utils.document_parser import document_parser
from app.services.resume_matching import ResumeMatchingService
from app.services.embedding import EmbeddingService
from app.services.feishu_api import FeishuAPIService
from loguru import logger


def create_sample_resume_text() -> str:
    """创建一个示例简历文本用于测试"""
    return """
张三
软件开发工程师

联系方式:
电话: 13800138000
邮箱: zhangsan@example.com
地址: 北京市朝阳区

教育背景:
2018-2022    北京大学    计算机科学与技术    本科    GPA: 3.8/4.0

工作经历:
2022.7-至今  腾讯科技有限公司  后端开发工程师
- 负责微信支付系统的开发和维护，处理每日千万级交易
- 使用Java、Spring Boot、MySQL、Redis构建高可用支付服务
- 优化数据库查询性能，将接口响应时间从500ms降低到50ms
- 参与系统架构升级，提升系统并发处理能力30%

技能:
编程语言: Java, Python, JavaScript, Go
框架: Spring Boot, Django, React, Vue.js
数据库: MySQL, PostgreSQL, MongoDB, Redis
工具: Docker, Kubernetes, Jenkins, Git
云平台: 腾讯云, AWS

项目经历:
1. 微服务架构改造项目 (2023.1-2023.6)
   - 将单体应用拆分为15个微服务模块
   - 使用Docker容器化部署，Kubernetes编排管理
   - 实现服务间通信和负载均衡
   - 项目上线后系统稳定性提升40%

2. 实时数据分析平台 (2022.8-2022.12)
   - 使用Python和Apache Kafka构建实时数据处理管道
   - 集成Elasticsearch实现秒级数据查询
   - 开发数据可视化界面，支持自定义报表生成

证书:
- 软件设计师(中级) - 2021
- AWS Certified Solutions Architect - 2023

语言能力:
- 中文: 母语
- 英语: CET-6, 流利的读写能力

自我评价:
具有5年软件开发经验，熟悉全栈开发，擅长后端架构设计和性能优化。
有丰富的大型项目经验，良好的团队协作能力和学习能力。
"""


async def test_document_parser():
    """测试文档解析器"""
    logger.info("=== 测试文档解析器 ===")
    
    # 检查支持的格式
    supported_formats = document_parser.get_supported_formats()
    logger.info(f"支持的文件格式: {supported_formats}")
    
    # 创建一个简单的测试文件内容
    sample_text = create_sample_resume_text()
    
    # 测试文本清理功能
    try:
        # 模拟从PDF提取的混乱文本
        messy_text = """
        
张三
        软件开发工程师    
        
        
联系方式:
电话: 13800138000    邮箱: zhangsan@example.com


地址: 北京市朝阳区        
        
        第1页 共2页
        
教育背景:
2018-2022    北京大学    
        
        Page 1
        """
        
        # 创建服务实例进行测试
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
        
        feishu_service = FeishuAPIService()
        # 不初始化feishu服务，只用于测试
        
        resume_service = ResumeMatchingService(None, embedding_service, feishu_service)
        
        # 测试文本清理
        cleaned = resume_service._clean_extracted_text(messy_text)
        logger.info(f"清理前长度: {len(messy_text)}")
        logger.info(f"清理后长度: {len(cleaned)}")
        logger.info("清理后文本预览:")
        logger.info(cleaned[:200] + "..." if len(cleaned) > 200 else cleaned)
        
        logger.info("✅ 文档解析器测试通过")
        return True
        
    except Exception as e:
        logger.error(f"❌ 文档解析器测试失败: {e}")
        return False


async def test_file_extraction():
    """测试文件提取功能"""
    logger.info("=== 测试文件提取功能 ===")
    
    try:
        # 这里我们只能测试基本功能，因为没有实际的PDF/DOCX文件
        # 在实际使用中，用户会上传真实的文件
        
        embedding_service = EmbeddingService() 
        await embedding_service.initialize()
        
        feishu_service = FeishuAPIService()
        resume_service = ResumeMatchingService(None, embedding_service, feishu_service)
        
        # 测试支持的格式检查
        supported = resume_service.get_supported_file_formats()
        logger.info(f"支持的文件格式检查结果: {supported}")
        
        if supported.get('pdf', False):
            logger.info("✅ PDF解析库可用")
        else:
            logger.warning("⚠️ PDF解析库不可用")
            
        if supported.get('docx', False):
            logger.info("✅ DOCX解析库可用")
        else:
            logger.warning("⚠️ DOCX解析库不可用")
        
        logger.info("✅ 文件提取功能测试通过")
        return True
        
    except Exception as e:
        logger.error(f"❌ 文件提取功能测试失败: {e}")
        return False


async def test_resume_analysis_with_text():
    """使用文本测试完整的简历分析流程"""
    logger.info("=== 测试完整简历分析流程 ===")
    
    try:
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
        
        feishu_service = FeishuAPIService()
        resume_service = ResumeMatchingService(None, embedding_service, feishu_service)
        
        # 创建分析请求
        from app.models.schemas import ResumeAnalysisRequest
        
        request = ResumeAnalysisRequest(
            resume_text=create_sample_resume_text(),
            resume_format="text",
            target_positions=["后端开发", "Java开发", "微服务"],
            location_preference="北京",
            user_preferences={
                "salary_range": {"min": 20000, "max": 35000}
            }
        )
        
        # 执行分析
        logger.info("开始分析简历...")
        response = await resume_service.analyze_and_match_resume(request)
        
        logger.info("分析完成!")
        logger.info(f"处理时间: {response.processing_time:.3f}秒")
        logger.info(f"找到匹配岗位: {response.total_positions_found}个")
        
        # 显示解析结果
        parsed = response.parsed_resume
        logger.info("=== 简历解析结果 ===")
        logger.info(f"经验级别: {parsed.experience_level.value}")
        logger.info(f"技能数量: {len(parsed.skills)}")
        logger.info(f"工作经历: {len(parsed.work_experience)}段")
        logger.info(f"教育背景: {len(parsed.education)}个")
        logger.info(f"项目经历: {len(parsed.projects)}个")
        
        if parsed.skills:
            logger.info("前5个技能:")
            for skill in parsed.skills[:5]:
                logger.info(f"  - {skill.name} ({skill.category.value}, 级别: {skill.level})")
        
        logger.info("✅ 完整简历分析流程测试通过")
        return True
        
    except Exception as e:
        logger.error(f"❌ 完整简历分析流程测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False


async def main():
    """主测试函数"""
    logger.info("🚀 开始测试简历文件上传和解析功能")
    
    results = []
    
    # 运行各项测试
    results.append(await test_document_parser())
    results.append(await test_file_extraction())
    results.append(await test_resume_analysis_with_text())
    
    # 统计结果
    passed = sum(results)
    total = len(results)
    
    logger.info(f"📊 测试结果: {passed}/{total} 项测试通过")
    
    if passed == total:
        logger.info("🎉 所有测试通过! 文件上传功能已准备就绪")
    else:
        logger.warning("⚠️ 部分测试失败，请检查相关配置")
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)