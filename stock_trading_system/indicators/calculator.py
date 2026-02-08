"""
技术指标计算器模块

提供各种技术指标的计算功能，包括：
- SMA (简单移动平均线)
- EMA (指数移动平均线)
- MACD (移动平均收敛散度)
- RSI (相对强弱指标)
- Bollinger Bands (布林带)
"""

import pandas as pd
import numpy as np
from typing import Dict, Union


class IndicatorCalculator:
    """
    技术指标计算器

    提供静态方法用于计算各种技术分析指标。
    所有方法都基于pandas Series进行计算，返回相同长度的Series或字典。
    """

    @staticmethod
    def sma(data: pd.Series, window: int) -> pd.Series:
        """
        简单移动平均线 (Simple Moving Average)

        计算指定窗口期内的简单算术平均值。

        Args:
            data: 价格数据序列
            window: 窗口期大小

        Returns:
            pd.Series: SMA值序列，前window-1个值为NaN

        Examples:
            >>> prices = pd.Series([1, 2, 3, 4, 5])
            >>> sma = IndicatorCalculator.sma(prices, window=3)
            >>> print(sma)
            0    NaN
            1    NaN
            2    2.0
            3    3.0
            4    4.0
        """
        if window <= 0:
            raise ValueError("Window must be greater than 0")

        return data.rolling(window=window).mean()

    @staticmethod
    def ema(data: pd.Series, window: int) -> pd.Series:
        """
        指数移动平均线 (Exponential Moving Average)

        使用指数加权方法计算移动平均，给予近期数据更高权重。
        相比SMA，EMA对价格变化更敏感，反应更快。

        Args:
            data: 价格数据序列
            window: 窗口期大小

        Returns:
            pd.Series: EMA值序列

        Examples:
            >>> prices = pd.Series([1, 2, 3, 4, 5])
            >>> ema = IndicatorCalculator.ema(prices, window=3)
            >>> print(ema)
        """
        if window <= 0:
            raise ValueError("Window must be greater than 0")

        # 使用pandas的ewm方法计算指数加权移动平均
        # adjust=False使用Wilder的平滑方法
        return data.ewm(span=window, adjust=False).mean()

    @staticmethod
    def macd(data: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        """
        MACD指标 (Moving Average Convergence Divergence)

        MACD是趋势跟踪动量指标，显示快速EMA和慢速EMA之间的关系。

        计算公式：
        - MACD线 = EMA(fast) - EMA(slow)
        - Signal线 = EMA(MACD, signal_period)
        - Histogram = MACD - Signal

        Args:
            data: 价格数据序列
            fast: 快速EMA窗口期，默认12
            slow: 慢速EMA窗口期，默认26
            signal: 信号线EMA窗口期，默认9

        Returns:
            dict: 包含三个键的字典
                - 'macd': MACD线序列
                - 'signal': 信号线序列
                - 'histogram': 柱状图序列

        Examples:
            >>> prices = pd.Series([100, 101, 102, 103, 104])
            >>> macd_result = IndicatorCalculator.macd(prices)
            >>> print(macd_result['macd'])
        """
        if fast >= slow:
            raise ValueError("Fast period must be less than slow period")
        if fast <= 0 or slow <= 0 or signal <= 0:
            raise ValueError("All periods must be greater than 0")

        # 计算快速和慢速EMA
        ema_fast = IndicatorCalculator.ema(data, window=fast)
        ema_slow = IndicatorCalculator.ema(data, window=slow)

        # 计算MACD线
        macd_line = ema_fast - ema_slow

        # 计算信号线（MACD的EMA）
        signal_line = IndicatorCalculator.ema(macd_line, window=signal)

        # 计算柱状图
        histogram = macd_line - signal_line

        return {
            'macd': macd_line,
            'signal': signal_line,
            'histogram': histogram
        }

    @staticmethod
    def rsi(data: pd.Series, period: int = 14) -> pd.Series:
        """
        RSI相对强弱指标 (Relative Strength Index)

        RSI是动量振荡器，衡量价格变动的速度和变化。
        取值范围0-100，通常70以上表示超买，30以下表示超卖。

        计算公式：
        - RSI = 100 - (100 / (1 + RS))
        - RS = 平均涨幅 / 平均跌幅

        使用Wilder平滑方法计算平均涨跌幅。

        Args:
            data: 价格数据序列
            period: RSI周期，默认14

        Returns:
            pd.Series: RSI值序列，范围0-100

        Examples:
            >>> prices = pd.Series([100, 102, 101, 103, 105])
            >>> rsi = IndicatorCalculator.rsi(prices, period=14)
            >>> print(rsi)
        """
        if period <= 0:
            raise ValueError("Period must be greater than 0")

        # 计算价格变化
        delta = data.diff()

        # 分离涨跌
        gains = delta.where(delta > 0, 0)
        losses = -delta.where(delta < 0, 0)

        # 使用Wilder平滑方法计算平均涨跌幅
        avg_gains = gains.ewm(span=period, adjust=False).mean()
        avg_losses = losses.ewm(span=period, adjust=False).mean()

        # 计算RS (Relative Strength)
        rs = avg_gains / avg_losses

        # 计算RSI
        rsi = 100 - (100 / (1 + rs))

        return rsi

    @staticmethod
    def bollinger_bands(data: pd.Series, window: int = 20, num_std: float = 2) -> Dict[str, pd.Series]:
        """
        布林带指标 (Bollinger Bands)

        布林带是波动率指标，包含三条线：
        - 中轨：简单移动平均线
        - 上轨：中轨 + N倍标准差
        - 下轨：中轨 - N倍标准差

        布林带可以衡量价格波动性和超买超卖水平。

        Args:
            data: 价格数据序列
            window: 移动平均窗口期，默认20
            num_std: 标准差倍数，默认2

        Returns:
            dict: 包含三个键的字典
                - 'upper': 上轨序列
                - 'middle': 中轨序列 (SMA)
                - 'lower': 下轨序列

        Examples:
            >>> prices = pd.Series([100, 101, 102, 103, 104])
            >>> bb = IndicatorCalculator.bollinger_bands(prices)
            >>> print(bb['upper'], bb['middle'], bb['lower'])
        """
        if window <= 0:
            raise ValueError("Window must be greater than 0")
        if num_std <= 0:
            raise ValueError("Number of standard deviations must be greater than 0")

        # 计算中轨（SMA）
        middle = IndicatorCalculator.sma(data, window=window)

        # 计算滚动标准差
        rolling_std = data.rolling(window=window).std()

        # 计算上轨和下轨
        upper = middle + (num_std * rolling_std)
        lower = middle - (num_std * rolling_std)

        return {
            'upper': upper,
            'middle': middle,
            'lower': lower
        }
