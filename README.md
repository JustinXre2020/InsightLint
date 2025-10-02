# InsightLint - AI Bug Shooting Agent

InsightLint 是一个基于 AI 的代码问题诊断和修复助手，集成了向量数据库和专业的 Bug-Shoot Agent。

## 功能特性

- 🔍 **智能问题检索**: 基于向量数据库的语义检索
- 🤖 **AI Bug 修复**: 使用 Ark Model 提供专业的 debug 建议
- 📚 **知识库管理**: API 文档、术语的向量化存储
- 🚀 **高性能**: FastAPI + 异步处理
- 📊 **监控指标**: 准确率、响应时间、用户满意度追踪

## 架构设计

### 核心组件

1. **Vector DB 模块**
   - Embedding 模块：文档向量化
   - 存储与索引：基于 Milvus
   - Metadata 管理：文档元信息
   - 检索 API：kNN + 过滤查询

2. **Bug-Shoot Agent**
   - Prompt 构建器
   - 执行器：Ark Model 调用
   - 对话管理器
   - 反馈收集模块

### 验收标准

- ✅ Vector DB 检索准确率 ≥ 80%
- ✅ Bug-Shoot Agent 任务成功率 ≥ 70%
- ✅ 系统整体响应时间 ≤ 2s
- ✅ 幻觉率 ≤ 5%

## 快速开始

### 环境准备

```bash
# 创建虚拟环境
uv venv

# 激活虚拟环境
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# 安装依赖
uv sync
```

### 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件，填入必要的配置
```

### 启动服务

```bash
# 开发模式
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 生产模式
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## API 文档

启动服务后访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 项目结构

```
insight-lint/
├── app/
│   ├── controllers/         # API 控制器
│   ├── services/           # 业务逻辑服务
│   ├── models/             # 数据模型
│   ├── core/               # 核心配置
│   └── utils/              # 工具函数
├── tests/                  # 测试文件
├── docs/                   # 文档
├── scripts/                # 脚本工具
└── data/                   # 数据文件
```

## 开发指南

### 代码规范

```bash
# 格式化代码
uv run black .
uv run isort .

# 类型检查
uv run mypy .

# 运行测试
uv run pytest
```

## 贡献指南

1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建 Pull Request

## 许可证

MIT License