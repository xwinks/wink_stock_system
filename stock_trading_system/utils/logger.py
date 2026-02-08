"""
日志工具模块

提供统一的日志记录功能。
"""

import logging
import os
from datetime import datetime
from typing import Optional


def setup_logger(name: str,
                log_file: str = None,
                level: int = logging.INFO,
                log_dir: str = 'logs') -> logging.Logger:
    """
    配置并返回日志记录器

    Args:
        name: 日志记录器名称
        log_file: 日志文件名（不含路径）
        level: 日志级别
        log_dir: 日志目录

    Returns:
        配置好的logger实例
    """
    # 获取已存在的logger或创建新的
    logger = logging.getLogger(name)

    # 如果logger已经有handler，说明已经配置过，直接返回
    if logger.handlers:
        return logger

    # 设置日志级别
    logger.setLevel(level)

    # 创建日志格式
    file_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_format = logging.Formatter(
        '%(levelname)s: %(message)s'
    )

    # 添加控制台handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)

    # 如果指定了日志文件，添加文件handler
    if log_file:
        # 确保日志目录存在
        os.makedirs(log_dir, exist_ok=True)

        # 生成带日期的日志文件名
        today = datetime.now().strftime('%Y%m%d')
        log_path = os.path.join(log_dir, f'{today}_{log_file}')

        # 创建文件handler
        file_handler = logging.FileHandler(log_path, encoding='utf-8')
        file_handler.setLevel(level)
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)

    return logger
