#!/bin/bash

# InsightLint 快速启动脚本

# 创建必要的目录
mkdir -p logs data

# 检查是否提供了文档路径参数
if [ "$1" = "--init-docs" ] && [ -n "$2" ]; then
    echo "📚 Initializing documentation database..."
    uv run python scripts/init_data.py --docs-path "$2"
elif [ "$1" = "--test" ]; then
    echo "🧪 Running system tests..."
    uv run python scripts/test_system.py
else
    echo "🔧 Running health checks..."
    uv run python scripts/test_system.py
    
    if [ $? -eq 0 ]; then
        echo ""
        echo "🎉 Starting InsightLint server..."
        echo "📖 API Documentation: http://localhost:8000/docs"
        echo "🔄 Health Check: http://localhost:8000/api/v1/health"
        echo ""
        uv run python scripts/run_server.py
    else
        echo ""
        echo "⚠️ Some health checks failed. You can still start the server, but some features may not work."
        echo "Run with --force to start anyway, or check the configuration."
        
        if [ "$1" = "--force" ]; then
            echo ""
            echo "🚀 Force starting server..."
            uv run python scripts/run_server.py
        fi
    fi
fi