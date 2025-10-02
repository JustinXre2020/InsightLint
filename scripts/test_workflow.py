#!/usr/bin/env python3
"""
快速测试脚本 - 测试完整的 Bug-Shoot 工作流程
"""

import sys
import os
import asyncio
import json

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.vector_db import VectorDBService
from app.services.embedding import EmbeddingService
from app.services.bug_shoot import BugShootService
from app.models.schemas import BugShootRequest

async def test_bug_shoot_workflow():
    """测试完整的 Bug-Shoot 工作流程"""
    print("🧪 测试 Bug-Shoot 工作流程")
    print("=" * 40)
    
    try:
        # 初始化服务
        print("📦 初始化服务...")
        vector_db = VectorDBService()
        embedding_service = EmbeddingService()
        
        await vector_db.initialize()
        await embedding_service.initialize()
        
        bug_shoot_service = BugShootService(vector_db, embedding_service)
        
        # 测试用例
        test_cases = [
            {
                "name": "Python 导入错误",
                "request": BugShootRequest(
                    query="我的 Python 代码出现了 ModuleNotFoundError，不知道怎么解决",
                    code_snippet="import some_module\n\n# ModuleNotFoundError: No module named 'some_module'",
                    programming_language="python"
                )
            },
            {
                "name": "JavaScript Promise 错误",
                "request": BugShootRequest(
                    query="JavaScript Promise 总是报错，不知道如何正确处理异常",
                    code_snippet="fetch('/api/data').then(response => response.json())",
                    programming_language="javascript"
                )
            },
            {
                "name": "API 调用超时",
                "request": BugShootRequest(
                    query="API 调用经常超时，需要实现重试机制",
                    programming_language="python"
                )
            }
        ]
        
        # 运行测试用例
        results = []
        for i, test_case in enumerate(test_cases):
            print(f"\n🔍 测试用例 {i+1}: {test_case['name']}")
            print("-" * 30)
            
            try:
                response = await bug_shoot_service.diagnose_bug(test_case["request"])
                
                print(f"  ✅ 请求ID: {response.request_id}")
                print(f"  📊 处理时间: {response.processing_time:.3f}s")
                print(f"  🐛 问题类型: {response.analysis.bug_type.value}")
                print(f"  ⚡ 严重程度: {response.analysis.severity.value}")
                print(f"  🎯 置信度: {response.analysis.confidence_score:.2f}")
                print(f"  📚 相关文档: {len(response.related_docs)} 个")
                print(f"  🔧 修复建议: {len(response.fix_suggestions)} 个步骤")
                
                # 显示第一个修复建议
                if response.fix_suggestions:
                    first_suggestion = response.fix_suggestions[0]
                    print(f"  💡 建议: {first_suggestion.description}")
                
                results.append({
                    "test_case": test_case["name"],
                    "success": True,
                    "processing_time": response.processing_time,
                    "confidence": response.analysis.confidence_score
                })
                
            except Exception as e:
                print(f"  ❌ 测试失败: {str(e)}")
                results.append({
                    "test_case": test_case["name"],
                    "success": False,
                    "error": str(e)
                })
        
        # 汇总结果
        print(f"\n📊 测试结果汇总")
        print("=" * 40)
        
        successful_tests = sum(1 for r in results if r["success"])
        total_tests = len(results)
        
        print(f"通过: {successful_tests}/{total_tests} 个测试")
        
        if successful_tests > 0:
            avg_time = sum(r.get("processing_time", 0) for r in results if r["success"]) / successful_tests
            avg_confidence = sum(r.get("confidence", 0) for r in results if r["success"]) / successful_tests
            
            print(f"平均处理时间: {avg_time:.3f}s")
            print(f"平均置信度: {avg_confidence:.2f}")
        
        # 输出详细结果
        print(f"\n📋 详细结果:")
        for result in results:
            status = "✅" if result["success"] else "❌"
            print(f"  {status} {result['test_case']}")
            if not result["success"]:
                print(f"     错误: {result.get('error', 'Unknown error')}")
        
        await vector_db.close()
        
        return successful_tests == total_tests
        
    except Exception as e:
        print(f"❌ 工作流程测试失败: {str(e)}")
        return False

async def main():
    """主函数"""
    print("🚀 InsightLint Bug-Shoot 工作流程测试")
    print("=" * 50)
    
    success = await test_bug_shoot_workflow()
    
    if success:
        print("\n🎉 所有测试通过！Bug-Shoot 服务正常工作。")
        return 0
    else:
        print("\n⚠️ 部分测试失败，请检查服务配置。")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)