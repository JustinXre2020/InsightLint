#!/usr/bin/env python3
"""
测试简历文件上传API的客户端
"""

import asyncio
import aiohttp
import json
import sys
from pathlib import Path


async def test_api_health():
    """测试API健康状态"""
    print("=== 测试API健康状态 ===")
    
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get('http://localhost:8000/api/v1/health') as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ API健康检查通过")
                    print(f"   状态: {data.get('status')}")
                    print(f"   时间戳: {data.get('timestamp')}")
                    return True
                else:
                    print(f"❌ API健康检查失败: {response.status}")
                    return False
        except Exception as e:
            print(f"❌ 无法连接到API服务: {e}")
            return False


async def test_text_resume_analysis():
    """测试文本简历分析"""
    print("=== 测试文本简历分析 ===")
    
    # 创建测试简历数据
    resume_data = {
        "resume_text": """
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
""",
        "resume_format": "text",
        "target_positions": ["后端开发", "Java开发", "微服务"],
        "location_preference": "北京",
        "user_preferences": {
            "salary_range": {"min": 20000, "max": 35000}
        }
    }
    
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(
                'http://localhost:8000/api/v1/analyze-resume',
                json=resume_data,
                headers={'Content-Type': 'application/json'}
            ) as response:
                
                if response.status == 200:
                    data = await response.json()
                    print("✅ 文本简历分析成功")
                    print(f"   处理时间: {data.get('processing_time', 0):.3f}秒")
                    print(f"   经验级别: {data['parsed_resume']['experience_level']}")
                    print(f"   技能数量: {len(data['parsed_resume']['skills'])}")
                    print(f"   工作经历: {len(data['parsed_resume']['work_experience'])}段")
                    print(f"   匹配岗位: {data.get('total_positions_found', 0)}个")
                    
                    # 显示前几个技能
                    skills = data['parsed_resume']['skills'][:5]
                    print("   前5个技能:")
                    for skill in skills:
                        print(f"     - {skill['name']} ({skill['category']}, 级别: {skill['level']})")
                    
                    return True
                else:
                    print(f"❌ 文本简历分析失败: {response.status}")
                    error_text = await response.text()
                    print(f"   错误信息: {error_text}")
                    return False
        
        except Exception as e:
            print(f"❌ 文本简历分析请求异常: {e}")
            return False


async def test_file_upload_endpoint():
    """测试文件上传端点（模拟上传）"""
    print("=== 测试文件上传端点 ===")
    
    # 创建模拟的简历文本文件
    resume_content = """
李四
Python开发工程师

联系方式:
电话: 13900139000
邮箱: lisi@example.com

工作经历:
2020-2024  字节跳动  Python开发工程师
- 开发推荐系统后端服务
- 使用Python、Django、Redis开发高性能API
- 参与微服务架构设计和实现

技能:
- Python, Django, Flask
- MySQL, Redis, MongoDB  
- Docker, Kubernetes
- 机器学习基础
"""
    
    # 创建form data
    data = aiohttp.FormData()
    data.add_field('resume_file', 
                   resume_content, 
                   filename='resume.txt',
                   content_type='text/plain')
    data.add_field('target_positions', '["Python开发", "后端开发", "算法工程师"]')
    data.add_field('location_preference', '北京')
    data.add_field('user_preferences', '{"salary_range": {"min": 25000, "max": 40000}}')
    
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(
                'http://localhost:8000/api/v1/upload-resume-and-match',
                data=data
            ) as response:
                
                if response.status == 200:
                    data = await response.json()
                    print("✅ 文件上传和分析成功")
                    print(f"   处理时间: {data.get('processing_time', 0):.3f}秒")
                    print(f"   经验级别: {data['parsed_resume']['experience_level']}")
                    print(f"   技能数量: {len(data['parsed_resume']['skills'])}")
                    print(f"   工作经历: {len(data['parsed_resume']['work_experience'])}段")
                    print(f"   匹配岗位: {data.get('total_positions_found', 0)}个")
                    
                    # 显示前几个技能
                    skills = data['parsed_resume']['skills'][:5]
                    print("   前5个技能:")
                    for skill in skills:
                        print(f"     - {skill['name']} ({skill['category']}, 级别: {skill['level']})")
                    
                    return True
                else:
                    print(f"❌ 文件上传分析失败: {response.status}")
                    error_text = await response.text()
                    print(f"   错误信息: {error_text}")
                    return False
        
        except Exception as e:
            print(f"❌ 文件上传请求异常: {e}")
            return False


async def test_api_docs():
    """测试API文档访问"""
    print("=== 测试API文档访问 ===")
    
    async with aiohttp.ClientSession() as session:
        try:
            # 测试根路径
            async with session.get('http://localhost:8000/') as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ 根路径访问成功")
                    print(f"   应用名称: {data.get('message')}")
                    print(f"   版本: {data.get('version')}")
                    print(f"   文档地址: http://localhost:8000{data.get('docs')}")
                else:
                    print(f"❌ 根路径访问失败: {response.status}")
                    return False
            
            # 测试OpenAPI规范
            async with session.get('http://localhost:8000/openapi.json') as response:
                if response.status == 200:
                    print("✅ OpenAPI规范可访问")
                    return True
                else:
                    print(f"❌ OpenAPI规范访问失败: {response.status}")
                    return False
        
        except Exception as e:
            print(f"❌ API文档访问异常: {e}")
            return False


async def main():
    """主测试函数"""
    print("🚀 开始测试ResumeMatch API")
    print("📍 服务器地址: http://localhost:8000")
    print("📖 API文档: http://localhost:8000/docs")
    print("")
    
    results = []
    
    # 运行各项测试
    results.append(await test_api_health())
    results.append(await test_api_docs())
    results.append(await test_text_resume_analysis())
    results.append(await test_file_upload_endpoint())
    
    # 统计结果
    passed = sum(results)
    total = len(results)
    
    print("")
    print(f"📊 测试结果: {passed}/{total} 项测试通过")
    
    if passed == total:
        print("🎉 所有API测试通过！ResumeMatch系统运行正常")
        print("💡 你现在可以:")
        print("   1. 访问 http://localhost:8000/docs 查看完整API文档")
        print("   2. 使用 /api/v1/analyze-resume 接口分析文本简历")
        print("   3. 使用 /api/v1/upload-resume-and-match 接口上传文件简历")
    else:
        print("⚠️ 部分测试失败，请检查服务器状态")
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)