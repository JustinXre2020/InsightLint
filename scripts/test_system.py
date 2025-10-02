#!/usr/bin/env python3
"""
测试脚本 - 验证系统各组件功能
"""

import asyncio
import sys
import json
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.services.vector_db import VectorDBService
from app.services.embedding import EmbeddingService
from app.services.ai_model import AIModelService
from app.services.bug_shoot import BugShootService
from app.models.schemas import BugShootRequest


async def test_embedding_service():
    """测试 Embedding 服务"""
    print("🧪 Testing Embedding Service...")
    
    try:
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
        
        # 测试单个文本编码
        test_text = "How to fix Python import error?"
        vector = await embedding_service.encode_text(test_text)
        
        print(f"✅ Embedding service working - Vector dimension: {len(vector)}")
        print(f"   Model: {embedding_service.model_name}")
        
        # 测试批量编码
        test_texts = [
            "Python syntax error",
            "JavaScript undefined variable",
            "Java NullPointerException"
        ]
        vectors = await embedding_service.encode_batch(test_texts)
        print(f"✅ Batch encoding working - Generated {len(vectors)} vectors")
        
        return True
        
    except Exception as e:
        print(f"❌ Embedding service test failed: {str(e)}")
        return False


async def test_vector_db():
    """测试向量数据库"""
    print("\n🧪 Testing Vector Database...")
    
    try:
        vector_db = VectorDBService()
        await vector_db.initialize()
        
        # 检查连接
        health = await vector_db.health_check()
        if not health:
            print("❌ Vector DB health check failed")
            return False
        
        print("✅ Vector database connection working")
        
        # 获取统计信息
        stats = await vector_db.get_collection_stats()
        print(f"✅ Collection stats: {stats}")
        
        return True
        
    except Exception as e:
        print(f"❌ Vector database test failed: {str(e)}")
        return False


async def test_ai_model():
    """测试 AI 模型服务"""
    print("\n🧪 Testing AI Model Service...")
    
    try:
        ai_service = AIModelService()
        
        # 健康检查
        health = await ai_service.health_check()
        if health:
            print("✅ AI model service available")
            return True
        else:
            print("⚠️ AI model service not available (check API keys)")
            return False
        
    except Exception as e:
        print(f"❌ AI model service test failed: {str(e)}")
        return False


async def test_bug_shoot_service():
    """测试 Bug-Shoot 服务"""
    print("\n🧪 Testing Bug-Shoot Service...")
    
    try:
        # 初始化依赖服务
        vector_db = VectorDBService()
        await vector_db.initialize()
        
        embedding_service = EmbeddingService()
        await embedding_service.initialize()
        
        bug_shoot_service = BugShootService(vector_db, embedding_service)
        
        # 创建测试请求
        test_request = BugShootRequest(
            query="My Python script shows 'ImportError: No module named requests'. How do I fix this?",
            code_snippet="import requests\nresponse = requests.get('https://api.example.com')",
            programming_language="python"
        )
        
        # 执行诊断
        response = await bug_shoot_service.diagnose_bug(test_request)
        
        print(f"✅ Bug-Shoot service working")
        print(f"   Request ID: {response.request_id}")
        print(f"   Analysis: {response.analysis.root_cause[:100]}...")
        print(f"   Fix suggestions: {len(response.fix_suggestions)} steps")
        print(f"   Processing time: {response.processing_time:.3f}s")
        
        return True
        
    except Exception as e:
        print(f"❌ Bug-Shoot service test failed: {str(e)}")
        return False


async def test_full_integration():
    """完整集成测试"""
    print("\n🧪 Running Full Integration Test...")
    
    results = {
        "embedding": await test_embedding_service(),
        "vector_db": await test_vector_db(),
        "ai_model": await test_ai_model(),
        "bug_shoot": await test_bug_shoot_service()
    }
    
    print(f"\n📊 Test Results:")
    for component, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {component}: {status}")
    
    all_passed = all(results.values())
    if all_passed:
        print("\n🎉 All tests passed! System is ready to use.")
    else:
        print("\n⚠️ Some tests failed. Please check the configuration.")
    
    return all_passed


async def main():
    """主函数"""
    print("🚀 InsightLint System Test")
    print("=" * 50)
    
    try:
        success = await test_full_integration()
        return 0 if success else 1
        
    except Exception as e:
        print(f"\n💥 Test execution failed: {str(e)}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)