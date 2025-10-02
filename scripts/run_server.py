#!/usr/bin/env python3
"""
开发服务器启动脚本
"""

import sys
import asyncio
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import uvicorn
from app.core.config import settings


def start_server():
    """启动开发服务器"""
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True,
        reload_dirs=[str(project_root / "app")]
    )


if __name__ == "__main__":
    print(f"Starting InsightLint server on {settings.HOST}:{settings.PORT}")
    print(f"Debug mode: {settings.DEBUG}")
    print(f"Documentation: http://{settings.HOST}:{settings.PORT}/docs")
    start_server()