"""
异常定义模块

定义系统中使用的自定义异常类。
"""


class BacktestError(Exception):
    """回测系统基础异常"""
    pass


class DataNotFoundError(BacktestError):
    """数据未找到异常"""
    pass


class InvalidParameterError(BacktestError):
    """无效参数异常"""
    pass


class InsufficientDataError(BacktestError):
    """数据不足异常"""
    pass


class StrategyError(BacktestError):
    """策略相关异常"""
    pass
