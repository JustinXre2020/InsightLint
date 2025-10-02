import pytest
import asyncio
from unittest.mock import AsyncMock, Mock, patch

from app.services.embedding import EmbeddingService
from app.core.exceptions import EmbeddingException


class TestEmbeddingService:
    """Embedding 服务测试"""
    
    @pytest.fixture
    def embedding_service(self):
        """创建 EmbeddingService 实例"""
        return EmbeddingService()
    
    @pytest.mark.asyncio
    async def test_initialize(self, embedding_service):
        """测试初始化"""
        with patch('sentence_transformers.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 768
            mock_st.return_value = mock_model
            
            await embedding_service.initialize()
            
            assert embedding_service.is_initialized
            assert embedding_service.model is not None
    
    @pytest.mark.asyncio
    async def test_encode_text(self, embedding_service):
        """测试文本编码"""
        # 模拟已初始化的服务
        embedding_service.is_initialized = True
        embedding_service.model = Mock()
        embedding_service.model.encode.return_value = Mock()
        embedding_service.model.encode.return_value.tolist.return_value = [0.1, 0.2, 0.3]
        
        result = await embedding_service.encode_text("test text")
        
        assert isinstance(result, list)
        assert len(result) == 3
        assert result == [0.1, 0.2, 0.3]
    
    @pytest.mark.asyncio
    async def test_encode_text_not_initialized(self, embedding_service):
        """测试未初始化时编码文本"""
        with pytest.raises(EmbeddingException):
            await embedding_service.encode_text("test text")
    
    def test_preprocess_text(self, embedding_service):
        """测试文本预处理"""
        text = "  This   is   a   test  text  "
        result = embedding_service._preprocess_text(text)
        assert result == "This is a test text"
    
    def test_count_tokens(self, embedding_service):
        """测试 token 计数"""
        text = "This is a test text"
        count = embedding_service._count_tokens(text)
        assert count > 0
    
    def test_chunk_text(self, embedding_service):
        """测试文本分块"""
        long_text = "This is a very long text. " * 50
        chunks = embedding_service.chunk_text(long_text, chunk_size=100, overlap=20)
        
        assert len(chunks) > 1
        assert all(len(chunk) <= 120 for chunk in chunks)  # 考虑重叠
    
    @pytest.mark.asyncio
    async def test_health_check_success(self, embedding_service):
        """测试健康检查 - 成功"""
        embedding_service.is_initialized = True
        embedding_service.model = Mock()
        
        with patch.object(embedding_service, 'encode_text', return_value=[0.1, 0.2]):
            result = await embedding_service.health_check()
            assert result is True
    
    @pytest.mark.asyncio
    async def test_health_check_failure(self, embedding_service):
        """测试健康检查 - 失败"""
        result = await embedding_service.health_check()
        assert result is False