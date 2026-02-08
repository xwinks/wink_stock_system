"""
策略注册中心模块

负责管理和注册所有可用的交易策略。
提供策略的动态注册、获取和列表查询功能。
"""

from typing import Dict, List, Type, Optional, Any
from stock_trading_system.core.base_strategy import BaseStrategy
from stock_trading_system.utils.exceptions import StrategyError


# 策略注册表字典
# 键: 策略名称 (str)
# 值: 策略类或策略实例 (Type[BaseStrategy] 或 BaseStrategy)
STRATEGY_REGISTRY: Dict[str, Any] = {}


def register_strategy(name: str, strategy: Any) -> None:
    """
    注册新策略到注册中心

    支持注册策略类或策略实例。如果指定的名称已存在，
    将覆盖原有的策略。

    Args:
        name: 策略名称，必须是非空字符串
        strategy: 策略类或策略实例，必须是BaseStrategy的子类或实例

    Raises:
        StrategyError: 当名称无效或策略类型无效时

    Example:
        >>> # 注册策略类
        >>> register_strategy('ma', MAStrategy)
        >>>
        >>> # 注册策略实例
        >>> register_strategy('custom_ma', MAStrategy(params={'period': 20}))
        >>>
        >>> # 覆盖已有策略
        >>> register_strategy('ma', NewMAStrategy)
    """
    # 验证名称
    if not name or not isinstance(name, str):
        raise StrategyError(f"Invalid strategy name: {name}. Name must be a non-empty string.")

    # 验证策略类型
    if strategy is None:
        raise StrategyError(f"Cannot register None as a strategy for name '{name}'")

    # 检查是否是BaseStrategy的实例或类
    if isinstance(strategy, type):
        # 策略类，检查是否是BaseStrategy的子类
        if not issubclass(strategy, BaseStrategy):
            raise StrategyError(
                f"Strategy class must inherit from BaseStrategy. "
                f"Got {strategy.__name__} for name '{name}'"
            )
    elif isinstance(strategy, BaseStrategy):
        # 策略实例，直接接受
        pass
    else:
        # 既不是类也不是实例
        raise StrategyError(
            f"Strategy must be a BaseStrategy subclass or instance. "
            f"Got type {type(strategy).__name__} for name '{name}'"
        )

    # 注册策略
    STRATEGY_REGISTRY[name] = strategy


def get_strategy(name: str, params: Optional[Dict[str, Any]] = None) -> BaseStrategy:
    """
    从注册中心获取策略实例

    如果注册的是策略类，将创建新实例并返回。
    如果注册的是策略实例，直接返回该实例。
    如果提供了params参数且注册的是策略类，将使用这些参数创建实例。

    Args:
        name: 策略名称
        params: 可选的策略参数字典，仅当注册的是策略类时使用

    Returns:
        BaseStrategy: 策略实例

    Raises:
        StrategyError: 当策略不存在或名称无效时

    Example:
        >>> # 获取策略实例（使用默认参数）
        >>> strategy = get_strategy('ma')
        >>>
        >>> # 获取策略实例（使用自定义参数）
        >>> strategy = get_strategy('ma', params={'period': 30})
        >>>
        >>> # 使用策略生成信号
        >>> signals = strategy.generate_signals(data)
    """
    # 验证名称
    if not name or not isinstance(name, str):
        raise StrategyError(f"Invalid strategy name: {name}. Name must be a non-empty string.")

    # 检查策略是否存在
    if name not in STRATEGY_REGISTRY:
        available = list_strategies()
        raise StrategyError(
            f"Strategy '{name}' not found in registry. "
            f"Available strategies: {available}"
        )

    strategy = STRATEGY_REGISTRY[name]

    # 如果是策略类，创建实例
    if isinstance(strategy, type):
        # 策略类，创建新实例
        try:
            instance = strategy(params=params)
        except Exception as e:
            raise StrategyError(
                f"Failed to create instance of strategy '{name}': {str(e)}"
            )
        return instance
    else:
        # 策略实例，直接返回
        return strategy


def list_strategies() -> List[str]:
    """
    列出所有已注册的策略名称

    Returns:
        List[str]: 策略名称列表，按注册顺序排列

    Example:
        >>> strategies = list_strategies()
        >>> print(f"Available strategies: {strategies}")
        ['ma', 'macd', 'rsi', 'custom']
    """
    return list(STRATEGY_REGISTRY.keys())


# 预注册常用策略（如果已实现）
def _initialize_default_strategies():
    """
    初始化默认策略

    此函数在模块导入时自动调用，
    尝试注册已实现的策略。
    """
    # 尝试注册MA策略
    try:
        # Try relative imports first (when running from stock_trading_system directory)
        try:
            from .ma_strategy import MAStrategy
        except ImportError:
            # Try absolute imports (when running from parent directory)
            from strategies.ma_strategy import MAStrategy

        if 'ma' not in STRATEGY_REGISTRY:
            register_strategy('ma', MAStrategy)
    except ImportError:
        # MA策略未实现或无法导入
        pass

    # 尝试注册MACD策略
    try:
        # Try relative imports first
        try:
            from .macd_strategy import MACDStrategy
        except ImportError:
            # Try absolute imports
            from strategies.macd_strategy import MACDStrategy

        if 'macd' not in STRATEGY_REGISTRY:
            register_strategy('macd', MACDStrategy)
    except (ImportError, StrategyError):
        # MACD策略未实现或无法导入，或BaseStrategy导入失败
        pass

    # 注册多周期策略
    try:
        from .mtf_strategies import (
            MTFPullbackStrategy,
            MTFResonanceStrategy,
            MTFTimeFrameResonanceStrategy,
            MTFPatternStrategy,
            MTFConservativeStrategy,
            MTFAggressiveStrategy
        )

        if 'mtf_pullback' not in STRATEGY_REGISTRY:
            register_strategy('mtf_pullback', MTFPullbackStrategy)
        if 'mtf_resonance' not in STRATEGY_REGISTRY:
            register_strategy('mtf_resonance', MTFResonanceStrategy)
        if 'mtf_timeframe' not in STRATEGY_REGISTRY:
            register_strategy('mtf_timeframe', MTFTimeFrameResonanceStrategy)
        if 'mtf_pattern' not in STRATEGY_REGISTRY:
            register_strategy('mtf_pattern', MTFPatternStrategy)
        if 'mtf_conservative' not in STRATEGY_REGISTRY:
            register_strategy('mtf_conservative', MTFConservativeStrategy)
        if 'mtf_aggressive' not in STRATEGY_REGISTRY:
            register_strategy('mtf_aggressive', MTFAggressiveStrategy)
    except ImportError as e:
        # 多周期策略未实现或无法导入
        import logging
        logging.getLogger(__name__).debug(f"无法导入多周期策略: {e}")
        pass


# 模块导入时自动初始化默认策略
_initialize_default_strategies()
