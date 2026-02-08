"""
移动平均线策略模块

实现基于移动平均线的交易策略，包括双均线交叉策略（金叉死叉）。
"""

from stock_trading_system.core.base_strategy import BaseStrategy
from stock_trading_system.indicators.calculator import IndicatorCalculator
from stock_trading_system.utils.exceptions import InvalidParameterError, InsufficientDataError
import pandas as pd
import numpy as np


class MAStrategy(BaseStrategy):
    """
    双均线交叉策略

    使用短期和长期两条移动平均线的交叉来产生买卖信号。
    - 金叉（短期均线上穿长期均线）：买入信号
    - 死叉（短期均线下穿长期均线）：卖出信号

    Attributes:
        params (Dict[str, Any]): 策略参数
            - short_window (int): 短期均线窗口期，默认5
            - long_window (int): 长期均线窗口期，默认20
            - ma_type (str): 均线类型，'sma'或'ema'，默认'sma'

    Example:
        >>> strategy = MAStrategy({
        ...     'short_window': 5,
        ...     'long_window': 20,
        ...     'ma_type': 'sma'
        ... })
        >>> signals = strategy.generate_signals(data)
        >>> print(signals['signal'].tail())
    """

    def __init__(self, params=None):
        """
        初始化均线策略

        Args:
            params: 策略参数字典
                - short_window: 短期均线窗口期，默认5
                - long_window: 长期均线窗口期，默认20
                - ma_type: 均线类型 ('sma' 或 'ema')，默认'sma'
        """
        # 设置默认参数
        default_params = {
            'short_window': 5,
            'long_window': 20,
            'ma_type': 'sma'
        }

        # 合并自定义参数
        if params is not None:
            default_params.update(params)

        super().__init__(default_params)

    def generate_signals(self, data):
        """
        生成交易信号

        基于双均线交叉策略生成买卖信号：
        - 短期均线上穿长期均线（金叉）：产生买入信号 (1)
        - 短期均线下穿长期均线（死叉）：产生卖出信号 (-1)
        - 其他情况：无信号 (0)

        Args:
            data: 包含OHLCV数据的DataFrame
                  必须包含列: open, high, low, close, volume

        Returns:
            DataFrame: 包含信号的DataFrame，添加了'signal'列
                      - signal: 1 (买入), -1 (卖出), 0 (无信号)

        Raises:
            InsufficientDataError: 当数据长度小于长期窗口期时
            StrategyError: 当信号生成过程中出现错误时

        Example:
            >>> data = pd.DataFrame({
            ...     'open': [100, 101, 102, ...],
            ...     'high': [102, 103, 104, ...],
            ...     'low': [98, 99, 100, ...],
            ...     'close': [100, 101, 102, ...],
            ...     'volume': [1000, 1100, 1200, ...]
            ... })
            >>> strategy = MAStrategy()
            >>> signals = strategy.generate_signals(data)
            >>> print(signals[['close', 'signal']].tail())
        """
        # 验证参数
        self.validate_params()

        # 检查数据长度
        min_required = self.params['long_window']
        if len(data) < min_required:
            raise InsufficientDataError(
                f"数据长度 {len(data)} 小于长期窗口期 {min_required}，无法生成信号"
            )

        # 创建结果DataFrame的副本
        result = data.copy()

        # 获取参数
        short_window = self.params['short_window']
        long_window = self.params['long_window']
        ma_type = self.params['ma_type'].lower()

        # 计算短期和长期均线
        if ma_type == 'sma':
            short_ma = IndicatorCalculator.sma(data['close'], window=short_window)
            long_ma = IndicatorCalculator.sma(data['close'], window=long_window)
        elif ma_type == 'ema':
            short_ma = IndicatorCalculator.ema(data['close'], window=short_window)
            long_ma = IndicatorCalculator.ema(data['close'], window=long_window)
        else:
            raise InvalidParameterError(
                f"不支持的均线类型: {ma_type}，必须是 'sma' 或 'ema'"
            )

        # 将均线添加到结果中（可选，用于调试和可视化）
        result['short_ma'] = short_ma
        result['long_ma'] = long_ma

        # 初始化信号列
        result['signal'] = 0

        # 计算均线差值
        ma_diff = short_ma - long_ma

        # 计算前一期的均线差值
        ma_diff_prev = ma_diff.shift(1)

        # 识别交叉点
        # 金叉：短期均线上穿长期均线（从负值变为正值）
        golden_cross = (ma_diff_prev <= 0) & (ma_diff > 0)

        # 死叉：短期均线下穿长期均线（从正值变为负值）
        death_cross = (ma_diff_prev >= 0) & (ma_diff < 0)

        # 生成信号
        result.loc[golden_cross, 'signal'] = 1   # 买入信号
        result.loc[death_cross, 'signal'] = -1  # 卖出信号

        return result

    def validate_params(self):
        """
        验证策略参数

        检查参数的有效性：
        - short_window: 必须是正整数，且小于long_window
        - long_window: 必须是正整数，且大于short_window
        - ma_type: 必须是 'sma' 或 'ema'

        Raises:
            InvalidParameterError: 当参数无效时
        """
        # 检查short_window
        if 'short_window' not in self.params:
            raise InvalidParameterError("缺少必需参数: short_window")

        short_window = self.params['short_window']
        if not isinstance(short_window, (int, float)):
            raise InvalidParameterError("short_window 必须是数字")

        if short_window <= 0:
            raise InvalidParameterError("short_window 必须大于0")

        if not float(short_window).is_integer():
            raise InvalidParameterError("short_window 必须是整数")

        # 检查long_window
        if 'long_window' not in self.params:
            raise InvalidParameterError("缺少必需参数: long_window")

        long_window = self.params['long_window']
        if not isinstance(long_window, (int, float)):
            raise InvalidParameterError("long_window 必须是数字")

        if long_window <= 0:
            raise InvalidParameterError("long_window 必须大于0")

        if not float(long_window).is_integer():
            raise InvalidParameterError("long_window 必须是整数")

        # 检查short_window < long_window
        if short_window >= long_window:
            raise InvalidParameterError(
                f"short_window ({short_window}) 必须小于 long_window ({long_window})"
            )

        # 检查ma_type
        if 'ma_type' not in self.params:
            raise InvalidParameterError("缺少必需参数: ma_type")

        ma_type = self.params['ma_type']
        if not isinstance(ma_type, str):
            raise InvalidParameterError("ma_type 必须是字符串")

        if ma_type.lower() not in ['sma', 'ema']:
            raise InvalidParameterError(
                f"ma_type 必须是 'sma' 或 'ema'，当前值: {ma_type}"
            )

    def get_param_space(self):
        """
        获取参数优化空间

        定义每个参数的取值范围，用于参数优化和网格搜索。

        Returns:
            Dict[str, Tuple[float, float]]: 参数空间字典
                - short_window: (3, 20) - 短期窗口范围
                - long_window: (20, 100) - 长期窗口范围
                注意：优化时需确保 short_window < long_window

        Example:
            >>> strategy = MAStrategy()
            >>> space = strategy.get_param_space()
            >>> print(space)
            {'short_window': (3, 20), 'long_window': (20, 100)}
        """
        return {
            'short_window': (3, 20),
            'long_window': (20, 100)
        }

    def __repr__(self):
        """
        策略的字符串表示

        Returns:
            str: 包含策略名称和参数的字符串
        """
        params_str = ', '.join(
            f'{k}={v}' for k, v in self.params.items()
            if k in ['short_window', 'long_window', 'ma_type']
        )
        return f"MAStrategy({params_str})"
