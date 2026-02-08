"""
MACD策略模块

实现基于MACD指标的交易策略。
MACD（Moving Average Convergence Divergence）是趋势跟踪动量指标。

策略逻辑：
- 当MACD线上穿Signal线时，产生买入信号（1）
- 当MACD线下穿Signal线时，产生卖出信号（-1）
- 其他情况持有（0）

MACD计算公式：
- MACD线 = EMA(fast) - EMA(slow)
- Signal线 = EMA(MACD, signal_period)
- Histogram = MACD - Signal
"""

import pandas as pd
import numpy as np
from typing import Dict, Any

from stock_trading_system.core.base_strategy import BaseStrategy
from stock_trading_system.indicators.calculator import IndicatorCalculator
from stock_trading_system.utils.exceptions import InvalidParameterError, InsufficientDataError


class MACDStrategy(BaseStrategy):
    """
    MACD交易策略

    基于MACD指标的趋势跟踪策略，通过MACD线和Signal线的交叉产生交易信号。

    Parameters:
        fast (int): 快速EMA周期，默认12
        slow (int): 慢速EMA周期，默认26
        signal (int): Signal线EMA周期，默认9

    Attributes:
        params (Dict[str, Any]): 策略参数字典
        name (str): 策略名称

    Example:
        >>> strategy = MACDStrategy(params={'fast': 12, 'slow': 26, 'signal': 9})
        >>> signals = strategy.generate_signals(data)
        >>> print(signals['signal'])
    """

    def __init__(self, params: Dict[str, Any] = None):
        """
        初始化MACD策略

        Args:
            params: 策略参数字典，包含：
                - fast: 快速EMA周期（必须为正整数且小于slow）
                - slow: 慢速EMA周期（必须为正整数且大于fast）
                - signal: Signal线EMA周期（必须为正整数）
        """
        # 设置默认参数
        default_params = {
            'fast': 12,
            'slow': 26,
            'signal': 9
        }

        # 更新自定义参数
        if params is not None:
            default_params.update(params)

        # 调用父类初始化
        super().__init__(default_params)

    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        生成MACD交易信号

        使用MACD指标生成买卖信号：
        - MACD上穿Signal：买入信号（1）
        - MACD下穿Signal：卖出信号（-1）
        - 其他情况：持有（0）

        Args:
            data: 包含OHLCV数据的DataFrame，必须包含'close'列

        Returns:
            pd.DataFrame: 输入数据的副本，添加了'signal'列

        Raises:
            InsufficientDataError: 当数据不足以计算MACD时
            StrategyError: 当信号生成过程中出现错误时

        Example:
            >>> data = pd.DataFrame({
            ...     'open': [100, 101, 102],
            ...     'high': [102, 103, 104],
            ...     'low': [99, 100, 101],
            ...     'close': [100, 101, 102],
            ...     'volume': [1000, 1100, 1200]
            ... })
            >>> strategy = MACDStrategy()
            >>> signals = strategy.generate_signals(data)
        """
        # 验证参数
        self.validate_params()

        # 检查数据是否包含必需的列
        required_columns = ['close']
        missing_columns = [col for col in required_columns if col not in data.columns]
        if missing_columns:
            raise ValueError(f"Data missing required columns: {missing_columns}")

        # 检查数据量是否足够
        min_periods = self.params['slow'] + self.params['signal']
        if len(data) < min_periods:
            raise InsufficientDataError(
                f"Insufficient data: need at least {min_periods} periods, "
                f"got {len(data)}"
            )

        # 复制数据以避免修改原始数据
        signals = data.copy()

        # 使用IndicatorCalculator计算MACD
        try:
            macd_result = IndicatorCalculator.macd(
                data['close'],
                fast=self.params['fast'],
                slow=self.params['slow'],
                signal=self.params['signal']
            )
        except Exception as e:
            from utils.exceptions import StrategyError
            raise StrategyError(f"Failed to calculate MACD: {str(e)}")

        # 提取MACD线和Signal线
        macd_line = macd_result['macd']
        signal_line = macd_result['signal']

        # 初始化信号列（默认为0）
        signals['signal'] = 0

        # 计算交叉点
        # MACD上穿Signal：前一天MACD <= Signal，今天MACD > Signal
        macd_crossover_above = (macd_line > signal_line) & (macd_line.shift(1) <= signal_line.shift(1))

        # MACD下穿Signal：前一天MACD >= Signal，今天MACD < Signal
        macd_crossover_below = (macd_line < signal_line) & (macd_line.shift(1) >= signal_line.shift(1))

        # 生成信号
        signals.loc[macd_crossover_above, 'signal'] = 1   # 买入
        signals.loc[macd_crossover_below, 'signal'] = -1  # 卖出

        return signals

    def validate_params(self) -> None:
        """
        验证MACD策略参数的有效性

        验证规则：
        - fast、slow、signal必须存在
        - fast、slow、signal必须为整数
        - fast、slow、signal必须为正数
        - fast必须小于slow

        Raises:
            InvalidParameterError: 当参数无效时

        Example:
            >>> strategy = MACDStrategy()
            >>> strategy.validate_params()  # 不抛出异常则参数有效
        """
        # 检查必需参数
        required_params = ['fast', 'slow', 'signal']
        for param in required_params:
            if param not in self.params:
                raise InvalidParameterError(f"Parameter '{param}' is required")

        # 检查参数类型（必须为整数）
        for param in required_params:
            if not isinstance(self.params[param], (int, np.integer)):
                raise InvalidParameterError(
                    f"Parameter '{param}' must be an integer, "
                    f"got {type(self.params[param]).__name__}"
                )

        # 检查参数为正数
        if self.params['fast'] <= 0:
            raise InvalidParameterError(
                f"Parameter 'fast' must be positive, got {self.params['fast']}"
            )

        if self.params['slow'] <= 0:
            raise InvalidParameterError(
                f"Parameter 'slow' must be positive, got {self.params['slow']}"
            )

        if self.params['signal'] <= 0:
            raise InvalidParameterError(
                f"Parameter 'signal' must be positive, got {self.params['signal']}"
            )

        # 检查fast < slow
        if self.params['fast'] >= self.params['slow']:
            raise InvalidParameterError(
                f"Parameter 'fast' ({self.params['fast']}) must be less than "
                f"parameter 'slow' ({self.params['slow']})"
            )

    def get_param_space(self) -> Dict[str, tuple]:
        """
        获取MACD策略的参数优化空间

        定义每个参数的取值范围，用于参数优化和网格搜索。

        Returns:
            Dict[str, tuple]: 参数空间字典
                - fast: (5, 20) - 快速EMA周期范围
                - slow: (20, 50) - 慢速EMA周期范围
                - signal: (5, 15) - Signal线周期范围

        Example:
            >>> strategy = MACDStrategy()
            >>> param_space = strategy.get_param_space()
            >>> print(param_space)
            {'fast': (5, 20), 'slow': (20, 50), 'signal': (5, 15)}
        """
        return {
            'fast': (5, 20),
            'slow': (20, 50),
            'signal': (5, 15)
        }

    def __repr__(self) -> str:
        """
        MACD策略的字符串表示

        Returns:
            str: 包含策略名称和参数的字符串

        Example:
            >>> strategy = MACDStrategy(params={'fast': 12, 'slow': 26, 'signal': 9})
            >>> print(repr(strategy))
            MACDStrategy(fast=12, slow=26, signal=9)
        """
        params_str = ', '.join(f'{k}={v}' for k, v in self.params.items())
        return f"MACDStrategy({params_str})"
