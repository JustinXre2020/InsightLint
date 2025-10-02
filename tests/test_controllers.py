import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock

from app.main import app
from app.models.schemas import BugShootRequest


class TestBugShootController:
    """Bug-Shoot 控制器测试"""
    
    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        return TestClient(app)
    
    @pytest.fixture
    def mock_services(self):
        """模拟服务依赖"""
        with patch('app.controllers.bug_shoot.get_bug_shoot_service') as mock_service:
            mock_bug_shoot = Mock()
            mock_bug_shoot.diagnose_bug = AsyncMock()
            mock_bug_shoot.get_statistics = AsyncMock()
            mock_service.return_value = mock_bug_shoot
            yield mock_bug_shoot
    
    def test_diagnose_bug_success(self, client, mock_services):
        """测试成功的 Bug 诊断"""
        # 模拟成功响应
        from app.models.schemas import BugShootResponse, BugAnalysis, FixSuggestion, BugType, SeverityLevel
        from datetime import datetime
        
        mock_response = BugShootResponse(
            request_id="test-123",
            analysis=BugAnalysis(
                bug_type=BugType.API_MISUSE,
                severity=SeverityLevel.MEDIUM,
                root_cause="Missing import statement",
                affected_components=["main.py"],
                confidence_score=0.85
            ),
            fix_suggestions=[
                FixSuggestion(
                    step_number=1,
                    description="Install the requests package",
                    code_example="pip install requests",
                    explanation="The requests module needs to be installed",
                    references=["https://requests.readthedocs.io/"]
                )
            ],
            related_docs=[],
            processing_time=1.5,
            timestamp=datetime.now()
        )
        
        mock_services.diagnose_bug.return_value = mock_response
        
        # 发送请求
        request_data = {
            "query": "ImportError: No module named requests",
            "code_snippet": "import requests",
            "programming_language": "python"
        }
        
        response = client.post("/api/v1/bug-shoot/diagnose", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["request_id"] == "test-123"
        assert data["analysis"]["bug_type"] == "api_misuse"
    
    def test_diagnose_bug_validation_error(self, client):
        """测试验证错误"""
        # 发送无效请求 (query 太短)
        request_data = {
            "query": "short",  # 少于10个字符
        }
        
        response = client.post("/api/v1/bug-shoot/diagnose", json=request_data)
        assert response.status_code == 422  # 验证错误
    
    def test_get_bug_shoot_stats(self, client, mock_services):
        """测试获取统计信息"""
        mock_stats = {
            "vector_db": {"status": "healthy"},
            "embedding_service": {"status": "healthy"},
            "ai_model": {"status": "healthy"}
        }
        mock_services.get_statistics.return_value = mock_stats
        
        response = client.post("/api/v1/bug-shoot/stats")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "data" in data