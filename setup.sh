# insightlint 依赖安装脚本

set -e

echo "🚀 InsightLint - AI Bug Shooting Agent"
echo "====================================="

# 检查 uv 是否安装
if ! command -v uv &> /dev/null; then
    echo "❌ uv is not installed. Please install it first:"
    echo "   curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# 创建虚拟环境（如果不存在）
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment..."
    uv venv
    source .venv/bin/activate
fi

# 激活虚拟环境并安装依赖
echo "📦 Installing dependencies..."
uv sync

# 配置 .env
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        print_warning "请编辑 .env 文件并填入实际的配置值"
        print_info "重要配置项："
        echo "  - ARK_MODEL_API_KEY: Ark 模型 API 密钥"
        echo "  - OPENAI_API_KEY: OpenAI API 密钥 (备用)"
        echo "  - MILVUS_HOST: Milvus 数据库地址"
    else
        print_error "找不到 .env.example 模板文件"
        exit 1
    fi
fi
