# ResumeMatch - AI 简历岗位匹配系统

ResumeMatch 是一个基于 AI 的智能简历分析和岗位匹配推荐系统，集成了向量数据库和飞书 API，为求职者提供精准的岗位匹配服务。

## 🎯 功能特性

### 核心功能
- 🤖 **智能简历解析**: 使用 AI 模型自动提取简历结构化信息
- 🎯 **精准岗位匹配**: 基于多维度算法进行岗位匹配和评分
- 📱 **飞书 API 集成**: 实时获取最新岗位信息
- 🔍 **向量语义搜索**: 基于向量数据库的智能岗位搜索
- 📊 **匹配度分析**: 详细的匹配原因和改进建议

### 技术亮点
- 🚀 **高性能**: FastAPI + 异步处理架构
- 🧠 **多模型支持**: Ark Model + OpenAI 双重保障
- 📈 **可扩展性**: 模块化设计，易于扩展新功能
- 🛡️ **健壮性**: 完善的错误处理和降级机制
- 📱 **企业集成**: 支持飞书等企业级应用集成

## 🏗️ 架构设计

### 系统架构图

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   前端应用      │────│   API 网关      │────│   业务服务层    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                        │
                        ┌─────────────────────────────────┼─────────────────────────────────┐
                        │                                 │                                 │
                ┌───────▼──────┐                ┌────────▼────────┐                ┌─────▼─────┐
                │ 简历解析服务  │                │  岗位匹配服务   │                │ 飞书API   │
                └──────────────┘                └─────────────────┘                └───────────┘
                        │                                 │                                 │
                ┌───────▼──────┐                ┌────────▼────────┐                ┌─────▼─────┐
                │ AI 模型服务   │                │  向量数据库     │                │  外部API  │
                └──────────────┘                └─────────────────┘                └───────────┘
```

### 核心组件

1. **简历解析模块**
   - AI 智能解析：提取个人信息、教育经历、工作经验
   - 技能识别：自动识别技能类别和熟练度
   - 经验评估：推断候选人经验级别

2. **岗位匹配模块**
   - 多维度匹配：技能、经验、教育、地点等
   - 智能评分：基于权重的综合匹配算法
   - 推荐解释：提供详细的匹配原因和建议

3. **向量数据库模块**
   - 语义搜索：基于 Milvus 的向量检索
   - 岗位索引：岗位信息的向量化存储
   - 相似性计算：高效的语义相似度计算

4. **飞书集成模块**
   - API 对接：获取组织架构和岗位信息
   - 数据同步：定时同步最新岗位数据
   - 权限管理：安全的企业数据访问

## 🚀 快速开始

### 环境要求

- Python 3.9+
- uv 包管理器
- （可选）Milvus 向量数据库
- （可选）飞书应用凭证

### 安装部署

#### 1. 一键安装

```bash
# 克隆项目
git clone <your-repo>
cd ResumeMatch

# 运行安装脚本
./setup.sh

# 配置环境变量
cp .env.example .env
nano .env  # 填入实际配置

# 启动服务
./start.sh
```

#### 2. 手动安装

```bash
# 安装 uv 包管理器
curl -LsSf https://astral.sh/uv/install.sh | sh

# 创建虚拟环境
uv venv

# 安装依赖
uv sync

# 启动服务
uv run python scripts/run_server.py
```

### 配置说明

#### 必需配置
```bash
# AI 模型配置（至少配置一个）
ARK_MODEL_API_KEY="your-ark-api-key"
OPENAI_API_KEY="your-openai-api-key"
```

#### 可选配置
```bash
# 飞书集成
FEISHU_APP_ID="your-app-id"
FEISHU_APP_SECRET="your-app-secret"

# 向量数据库
MILVUS_HOST="localhost"
MILVUS_PORT=19530
```

## 📖 API 文档

### 核心接口

#### 1. 简历分析和岗位匹配
```http
POST /api/v1/resume/analyze-and-match
```

**请求示例：**
```json
{
  "resume_text": "张三，软件工程师，3年工作经验...",
  "target_positions": ["Python工程师", "后端开发"],
  "location_preference": "北京",
  "user_preferences": {
    "salary_min": 15000,
    "job_types": ["full_time"]
  }
}
```

**响应示例：**
```json
{
  "request_id": "req_123456",
  "parsed_resume": {
    "personal_info": {...},
    "skills": [...],
    "experience_level": "mid_level"
  },
  "matched_positions": [
    {
      "job_position": {...},
      "overall_score": 0.85,
      "confidence": "high",
      "match_reasons": [...],
      "recommendations": [...]
    }
  ],
  "total_positions_found": 15,
  "processing_time": 1.23
}
```

#### 2. 岗位搜索
```http
GET /api/v1/jobs/search?keywords=Python&keywords=Django&limit=10
```

#### 3. 飞书数据同步
```http
POST /api/v1/jobs/sync-from-feishu
```

### 在线文档

启动服务后访问：
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🧪 测试验证

### 运行测试

```bash
# 运行所有测试
./start.sh --test

# 运行核心组件测试
uv run python scripts/test_core.py

# 运行系统集成测试
uv run python scripts/test_system.py
```

### 功能验证

```bash
# 测试简历解析
curl -X POST "http://localhost:8000/api/v1/resume/analyze-and-match" \
  -H "Content-Type: application/json" \
  -d '{
    "resume_text": "测试简历内容...",
    "target_positions": ["软件工程师"]
  }'

# 测试健康检查
curl "http://localhost:8000/api/v1/health"
```

## 📂 项目结构

```
ResumeMatch/
├── app/
│   ├── controllers/            # API 控制器层
│   │   ├── resume_matching.py  # 简历匹配接口
│   │   ├── health.py          # 健康检查接口
│   │   └── feedback.py        # 反馈收集接口
│   ├── services/              # 业务逻辑层
│   │   ├── resume_parser.py   # 简历解析服务
│   │   ├── job_matching.py    # 岗位匹配服务
│   │   ├── feishu_api.py      # 飞书API服务
│   │   ├── vector_db.py       # 向量数据库服务
│   │   ├── embedding.py       # 嵌入向量服务
│   │   └── ai_model.py        # AI模型服务
│   ├── models/                # 数据模型层
│   │   └── schemas.py         # Pydantic 模型定义
│   ├── core/                  # 核心配置
│   │   ├── config.py          # 应用配置
│   │   └── exceptions.py      # 异常定义
│   └── utils/                 # 工具函数
├── scripts/                   # 脚本工具
│   ├── run_server.py          # 服务启动脚本
│   ├── test_core.py           # 核心组件测试
│   └── test_system.py         # 系统集成测试
├── tests/                     # 单元测试
├── data/                      # 数据文件
├── docs/                      # 文档
├── setup.sh                   # 安装脚本
├── start.sh                   # 启动脚本
└── README.md                  # 项目说明
```

## ⚙️ 配置指南

### 环境变量配置

| 配置项 | 说明 | 必需 | 默认值 |
|--------|------|------|--------|
| `ARK_MODEL_API_KEY` | Ark 模型 API 密钥 | 是* | - |
| `OPENAI_API_KEY` | OpenAI API 密钥 | 是* | - |
| `FEISHU_APP_ID` | 飞书应用 ID | 否 | - |
| `FEISHU_APP_SECRET` | 飞书应用密钥 | 否 | - |
| `MILVUS_HOST` | Milvus 服务器地址 | 否 | localhost |
| `EMBEDDING_DEVICE` | 嵌入模型设备 | 否 | cpu |

*至少需要配置一个 AI 模型 API 密钥

### 性能调优

```bash
# GPU 加速（如果可用）
EMBEDDING_DEVICE="cuda"

# 增加并发处理能力
MAX_CONCURRENT_REQUESTS=20
REQUEST_TIMEOUT=60

# 优化向量搜索参数
VECTOR_SEARCH_LIMIT=20
VECTOR_SEARCH_THRESHOLD=0.5
```

## 🔧 开发指南

### 代码规范

```bash
# 代码格式化
uv run black .
uv run isort .

# 类型检查
uv run mypy .

# 代码质量检查
uv run flake8 .
```

### 扩展开发

#### 添加新的匹配维度

```python
# 在 job_matching.py 中添加新的匹配函数
def _calculate_new_dimension_match(self, resume, job):
    # 实现新的匹配逻辑
    return score, reason

# 更新权重配置
self.match_weights["new_dimension"] = 0.1
```

#### 集成新的数据源

```python
# 创建新的数据源服务
class NewDataSourceService:
    async def fetch_jobs(self):
        # 实现数据获取逻辑
        pass
```

## 🚨 故障排除

### 常见问题

**Q: 启动时提示 API 密钥错误？**
```bash
# 检查 .env 文件配置
cat .env | grep API_KEY

# 确保没有多余的空格或引号
ARK_MODEL_API_KEY=your_actual_key_here
```

**Q: 向量数据库连接失败？**
```bash
# 检查 Milvus 服务状态
docker ps | grep milvus

# 系统支持无向量数据库模式运行
# 仅会影响语义搜索功能
```

**Q: 简历解析结果不准确？**
- 确保简历内容完整且格式规范
- 检查 AI 模型 API 配额和网络连接
- 尝试不同的简历格式（纯文本效果更好）

### 日志调试

```bash
# 查看详细日志
LOG_LEVEL=DEBUG ./start.sh

# 检查特定组件日志
grep "ResumeParsingService" logs/app.log
grep "JobMatchingService" logs/app.log
```

## 🤝 贡献指南

1. Fork 本项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 贡献类型

- 🐛 Bug 修复
- ✨ 新功能开发
- 📚 文档改进
- 🎨 UI/UX 优化
- ⚡ 性能优化
- 🧪 测试完善

## 📄 许可证

本项目基于 MIT 许可证开源 - 查看 [LICENSE](LICENSE) 文件了解详情

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的 Python Web 框架
- [Milvus](https://milvus.io/) - 向量数据库
- [SentenceTransformers](https://www.sbert.net/) - 语义嵌入模型
- [飞书开放平台](https://open.feishu.cn/) - 企业级API集成

---

**ResumeMatch - 让每一份简历都找到最适合的岗位！** 🎯✨