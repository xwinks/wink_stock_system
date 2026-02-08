"""
数据模块

提供数据加载、缓存、爬虫和数据管理功能。
"""

from .loader import DataLoader
from .unified_crawler import (
    UnifiedCrawler,
    MarketType,
    fetch_stock_data
)
from .data_manager import (
    DataManager,
    get_data_manager,
    STANDARD_COLUMNS,
    STANDARD_DTYPES
)

__all__ = [
    'DataLoader',
    'UnifiedCrawler',
    'MarketType',
    'fetch_stock_data',
    'DataManager',
    'get_data_manager',
    'STANDARD_COLUMNS',
    'STANDARD_DTYPES'
]
