"""
股票回测系统

一个模块化的量化交易回测平台，支持策略开发、回测验证和参数优化。

核心模块:
    core: 回测引擎、投资组合管理、订单执行
    strategies: 交易策略（MA、MACD等）
    indicators: 技术指标计算
    data: 数据加载和处理
    analysis: 性能分析和参数优化
    utils: 工具函数（异常、日志）

Example:
    >>> from stock_trading_system.strategies.ma_strategy import MAStrategy
    >>> from stock_trading_system.core.engine import BacktestEngine
    >>> strategy = MAStrategy({'short_window': 5, 'long_window': 20})
    >>> engine = BacktestEngine(strategy)
    >>> results = engine.run(data)
"""

__version__ = "2.0.0"
__author__ = "Stock Trading System Team"

# 导入核心类，方便用户使用
# 注意：为避免循环导入，这些导入使用 try-except 包裹
# Web 应用应该直接导入子模块，而不是通过 __init__.py

try:
    from stock_trading_system.core.base_strategy import BaseStrategy
except ImportError:
    BaseStrategy = None

try:
    from stock_trading_system.core.engine import BacktestEngine
except ImportError:
    BacktestEngine = None

try:
    from stock_trading_system.core.portfolio import Portfolio
except ImportError:
    Portfolio = None

try:
    from stock_trading_system.strategies.ma_strategy import MAStrategy
except ImportError:
    MAStrategy = None

try:
    from stock_trading_system.strategies.macd_strategy import MACDStrategy
except ImportError:
    MACDStrategy = None

try:
    from stock_trading_system.strategies.registry import (
        register_strategy,
        get_strategy,
        list_strategies,
        STRATEGY_REGISTRY
    )
except ImportError:
    register_strategy = None
    get_strategy = None
    list_strategies = None
    STRATEGY_REGISTRY = {}

try:
    from stock_trading_system.indicators.calculator import IndicatorCalculator
except ImportError:
    IndicatorCalculator = None

try:
    from stock_trading_system.data.loader import DataLoader
except ImportError:
    DataLoader = None

try:
    from stock_trading_system.data.crawler_adapter import CrawlerDataAdapter
except ImportError:
    CrawlerDataAdapter = None

try:
    from stock_trading_system.analysis.performance import PerformanceAnalyzer
except ImportError:
    PerformanceAnalyzer = None

try:
    from stock_trading_system.analysis.optimizer import Optimizer
except ImportError:
    Optimizer = None

try:
    from stock_trading_system.utils.backtest_helper import BacktestAnalyzer
except ImportError:
    BacktestAnalyzer = None

__all__ = [
    # 版本信息
    "__version__",
    "__author__",

    # 核心类
    "BaseStrategy",
    "BacktestEngine",
    "Portfolio",

    # 策略
    "MAStrategy",
    "MACDStrategy",
    "register_strategy",
    "get_strategy",
    "list_strategies",
    "STRATEGY_REGISTRY",

    # 指标和数据
    "IndicatorCalculator",
    "DataLoader",
    "CrawlerDataAdapter",

    # 分析工具
    "PerformanceAnalyzer",
    "Optimizer",
    "BacktestAnalyzer",
]
