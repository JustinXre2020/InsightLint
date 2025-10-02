"""日志配置工具"""

import sys
from pathlib import Path
from loguru import logger

from app.core.config import settings


def configure_logging():
    """配置日志系统"""
    
    # 移除默认处理器
    logger.remove()
    
    # 控制台日志
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.LOG_LEVEL,
        colorize=True,
    )
    
    # 文件日志
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # 应用日志
    logger.add(
        log_dir / "insightlint.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="INFO",
        rotation="1 day",
        retention="30 days",
        compression="zip",
    )
    
    # 错误日志
    logger.add(
        log_dir / "errors.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="ERROR",
        rotation="1 week",
        retention="12 weeks",
        compression="zip",
    )
    
    # 性能日志
    logger.add(
        log_dir / "performance.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {message}",
        level="INFO",
        filter=lambda record: "performance" in record["extra"],
        rotation="1 day",
        retention="7 days",
    )
    
    logger.info(f"Logging configured - Level: {settings.LOG_LEVEL}")


def get_performance_logger():
    """获取性能日志记录器"""
    return logger.bind(performance=True)


# 在模块加载时配置日志
if settings.DEBUG:
    configure_logging()