#!/usr/bin/env python3
"""
简单的 API 服务器测试 - 不依赖外部服务
"""

import sys
import os
import asyncio
import time

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.embedding import EmbeddingService
from app.models.schemas import ResumeAnalysisRequest

async def test_embedding_only():
    """仅测试 Embedding 服务（不依赖外部服务）"""
    print("🧪 测试 Embedding 服务")
    print("=" * 30)
    
    try:
        # 初始化 Embedding 服务
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
        
        # 测试用例
        test_texts = [
            "Python ModuleNotFoundError 如何解决",
            "JavaScript Promise 错误处理",
            "API 调用超时重试机制",
            "数据库连接失败排查"
        ]
        
        print("📝 测试文本向量化...")
        start_time = time.time()
        
        for i, text in enumerate(test_texts, 1):
            vector = await embedding_service.encode_text(text)
            print(f"  {i}. 文本: {text[:40]}...")
            print(f"     向量维度: {len(vector)}")
            print(f"     前3个值: {vector[:3]}")
        
        # 测试批量编码
        print("\n📦 测试批量编码...")
        batch_vectors = await embedding_service.encode_batch(test_texts)
        print(f"  批量处理 {len(test_texts)} 个文本")
        print(f"  返回 {len(batch_vectors)} 个向量")
        
        # 测试文本分块
        print("\n✂️ 测试文本分块...")
        long_text = "这是一段很长的文本。" * 100
        chunks = embedding_service.chunk_text(long_text, chunk_size=200, overlap=50)
        print(f"  原文本长度: {len(long_text)} 字符")
        print(f"  分块数量: {len(chunks)}")
        print(f"  第一块长度: {len(chunks[0])}")
        
        # 测试相似度计算
        print("\n🔍 测试相似度计算...")
        text1 = "Python 导入模块错误"
        text2 = "Python ModuleNotFoundError 解决方案"
        text3 = "JavaScript 异步编程"
        
        similarity1 = await embedding_service.compute_similarity(text1, text2)
        similarity2 = await embedding_service.compute_similarity(text1, text3)
        
        print(f"  '{text1}' vs '{text2}': {similarity1:.3f}")
        print(f"  '{text1}' vs '{text3}': {similarity2:.3f}")
        
        total_time = time.time() - start_time
        print(f"\n⏱️ 总测试时间: {total_time:.2f}s")
        
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        return False

async def test_api_models():
    """测试 API 数据模型"""
    print("\n🏗️ 测试 API 数据模型")
    print("=" * 30)
    
    try:
        # 测试请求模型
        request = BugShootRequest(
            query="我的代码出现了错误，不知道如何修复",
            code_snippet="print('hello world')",
            programming_language="python",
            context={"framework": "FastAPI"}
        )
        
        print("✅ BugShootRequest 模型验证通过")
        print(f"  查询: {request.query}")
        print(f"  语言: {request.programming_language}")
        print(f"  上下文: {request.context}")
        
        return True
        
    except Exception as e:
        print(f"❌ 模型测试失败: {str(e)}")
        return False

async def main():
    """主函数"""
    print("🚀 InsightLint 核心组件测试")
    print("=" * 50)
    print("注: 此测试不依赖外部服务 (Milvus/API keys)")
    print()
    
    results = []
    
    # 运行测试
    results.append(await test_embedding_only())
    results.append(await test_api_models())
    
    # 汇总结果
    print(f"\n📊 测试结果汇总")
    print("=" * 30)
    
    passed = sum(results)
    total = len(results)
    
    print(f"通过: {passed}/{total} 项测试")
    
    if passed == total:
        print("🎉 核心组件测试通过！")
        print("\n💡 下一步:")
        print("1. 配置 Milvus 向量数据库 (可选)")
        print("2. 配置 AI 模型 API 密钥 (可选)")
        print("3. 运行完整的 API 服务器")
        print("\n🚀 启动命令: python scripts/run_server.py")
        return 0
    else:
        print("❌ 部分测试失败！")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)