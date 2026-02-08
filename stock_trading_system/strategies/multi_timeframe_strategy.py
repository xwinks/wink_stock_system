"""
多时间周期交易策略基类

实现三层架构的多周期交易策略：
1. 大周期层（周线/日线）：趋势过滤
2. 中周期层（1小时/4小时）：入场时机确认
3. 小周期层（5分钟）：精确执行
"""

from stock_trading_system.core.base_strategy import BaseStrategy
from stock_trading_system.indicators.calculator import IndicatorCalculator
from stock_trading_system.utils.exceptions import InvalidParameterError, InsufficientDataError
from stock_trading_system.strategies.trend_filter import TrendFilter
from stock_trading_system.strategies.entry_confirmation import (
    EntryConfirmation,
    PullbackEntry,
    ResonanceEntry,
    TimeFrameResonanceEntry,
    PatternEntry
)
from stock_trading_system.strategies.precision_executor import PrecisionExecutor
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class MultiTimeFrameStrategy(BaseStrategy):
    """
    多时间周期交易策略基类

    实现三层过滤机制：
    - 大周期：判断趋势方向
    - 中周期：确认入场时机
    - 小周期：精确执行点位

    Attributes:
        params: 策略参数
            - large_timeframe: 大周期 ('daily', 'weekly')
            - medium_timeframe: 中周期 ('1h', '4h')
            - small_timeframe: 小周期 ('5min')
            - trend_filter: 趋势过滤器类型
            - entry_confirmation: 入场确认类型
    """

    def __init__(self, params=None):
        """初始化多周期策略"""
        default_params = {
            'large_timeframe': 'daily',      # 周线或日线
            'medium_timeframe': '4h',         # 1小时或4小时
            'small_timeframe': '5min',        # 5分钟
            'trend_filter': 'multi',          # 趋势过滤类型
            'entry_confirmation': 'pullback', # 入场确认类型
            'risk_ratio': 2.0,                # 盈亏比要求
            'position_size': 0.1,             # 仓位比例
        }

        if params:
            default_params.update(params)

        super().__init__(default_params)
        self.indicator_calc = IndicatorCalculator()

        # 三个周期的数据
        self.large_tf_data = None
        self.medium_tf_data = None
        self.small_tf_data = None

        # 初始化过滤器、确认器和执行器
        self.trend_filter = TrendFilter()
        self.entry_confirmer: Optional[EntryConfirmation] = None
        self.executor = PrecisionExecutor(config={
            'risk_ratio': self.params['risk_ratio'],
            'max_position_size': self.params['position_size']
        })

        # 根据参数选择入场确认器
        self._initialize_entry_confirmer()

    def _initialize_entry_confirmer(self):
        """根据参数初始化入场确认器"""
        entry_type = self.params['entry_confirmation']

        if entry_type == 'pullback':
            self.entry_confirmer = PullbackEntry()
        elif entry_type == 'resonance':
            self.entry_confirmer = ResonanceEntry()
        elif entry_type == 'timeframe':
            self.entry_confirmer = TimeFrameResonanceEntry()
        elif entry_type == 'pattern':
            self.entry_confirmer = PatternEntry()
        else:
            logger.warning(f"未知的入场确认类型: {entry_type}, 使用默认的pullback")
            self.entry_confirmer = PullbackEntry()

    def set_multi_timeframe_data(
        self,
        large_df: pd.DataFrame,
        medium_df: pd.DataFrame,
        small_df: pd.DataFrame
    ):
        """
        设置三个时间周期的数据

        Args:
            large_df: 大周期数据（日线或周线）
            medium_df: 中周期数据（1小时或4小时）
            small_df: 小周期数据（5分钟）
        """
        self.large_tf_data = large_df
        self.medium_tf_data = medium_df
        self.small_tf_data = small_df

        logger.info(f"多周期数据已设置:")
        logger.info(f"  大周期 ({self.params['large_timeframe']}): {len(large_df)} 条")
        logger.info(f"  中周期 ({self.params['medium_timeframe']}): {len(medium_df)} 条")
        logger.info(f"  小周期 ({self.params['small_timeframe']}): {len(small_df)} 条")

    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        生成交易信号

        注意：多周期策略应该使用 generate_multi_timeframe_signals

        Args:
            data: 价格数据

        Returns:
            包含交易信号的DataFrame
        """
        logger.warning("多周期策略应使用 generate_multi_timeframe_signals")
        return super().generate_signals(data)

    def generate_multi_timeframe_signals(
        self
    ) -> Dict[str, pd.DataFrame]:
        """
        生成多周期交易信号

        Returns:
            包含三个周期信号的字典：
            {
                'large': 大周期信号（趋势过滤）,
                'medium': 中周期信号（入场确认）,
                'small': 小周期信号（执行信号）
            }
        """
        if not all([self.large_tf_data is not None,
                   self.medium_tf_data is not None,
                   self.small_tf_data is not None]):
            raise InsufficientDataError("请先设置三个时间周期的数据")

        # 1. 大周期：趋势过滤
        large_signals = self._generate_large_timeframe_signals()

        # 2. 中周期：入场确认（在大周期允许的情况下）
        medium_signals = self._generate_medium_timeframe_signals(large_signals)

        # 3. 小周期：精确执行（在中周期确认的情况下）
        small_signals = self._generate_small_timeframe_signals(medium_signals)

        return {
            'large': large_signals,
            'medium': medium_signals,
            'small': small_signals
        }

    def _generate_large_timeframe_signals(self) -> pd.DataFrame:
        """
        生成大周期信号（趋势过滤）

        Returns:
            带趋势信号的大周期数据
        """
        df = self.large_tf_data.copy()

        # 计算趋势指标
        df = self._calculate_trend_indicators(df)

        # 识别趋势方向
        df['trend'] = self._identify_trend(df)

        # 使用TrendFilter应用趋势过滤器
        # 分别检查做多和做空信号
        df_long = self.trend_filter.filter(df, direction='long')
        df_short = self.trend_filter.filter(df, direction='short')

        # 合并信号
        df['trend_filter'] = 0
        df.loc[df_long['trend_filter'] == 1, 'trend_filter'] = 1
        df.loc[df_short['trend_filter'] == -1, 'trend_filter'] = -1

        return df

    def _generate_medium_timeframe_signals(
        self,
        large_signals: pd.DataFrame
    ) -> pd.DataFrame:
        """
        生成中周期信号（入场确认）

        Args:
            large_signals: 大周期信号，用于判断趋势背景

        Returns:
            带入场确认信号的中周期数据
        """
        df = self.medium_tf_data.copy()

        # 计算入场指标
        df = self._calculate_entry_indicators(df)

        # 使用EntryConfirmation生成入场信号
        # 分别检查做多和做空信号
        df_long = self.entry_confirmer.confirm(df, large_signals, direction='long')
        df_short = self.entry_confirmer.confirm(df, large_signals, direction='short')

        # 合并信号
        df['entry_signal'] = 0
        df.loc[df_long['entry_signal'] == 1, 'entry_signal'] = 1
        df.loc[df_short['entry_signal'] == -1, 'entry_signal'] = -1

        return df

    def _generate_small_timeframe_signals(
        self,
        medium_signals: pd.DataFrame
    ) -> pd.DataFrame:
        """
        生成小周期信号（精确执行）

        Args:
            medium_signals: 中周期信号，用于判断入场时机

        Returns:
            带执行信号的小周期数据
        """
        df = self.small_tf_data.copy()

        # 使用PrecisionExecutor生成执行信号
        # 分别检查做多和做空信号
        df_long = self.executor.generate_execution_signals(df, medium_signals, direction='long')
        df_short = self.executor.generate_execution_signals(df, medium_signals, direction='short')

        # 合并信号
        df['execution_signal'] = 0
        df.loc[df_long['execution_signal'] == 1, 'execution_signal'] = 1
        df.loc[df_short['execution_signal'] == -1, 'execution_signal'] = -1

        # 合并其他字段
        for col in ['entry_price', 'stop_loss', 'take_profit', 'position_size', 'risk_reward_ratio']:
            if col in df_long.columns:
                df[col] = df_long[col]
                df_short_mask = df_short['execution_signal'] == -1
                if col in df_short.columns:
                    df.loc[df_short_mask, col] = df_short.loc[df_short_mask, col]

        return df

    # ==================== 趋势指标计算 ====================

    def _calculate_trend_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算大周期趋势指标"""
        # 移动平均线
        df['ma20'] = df['close'].rolling(window=20).mean()
        df['ma60'] = df['close'].rolling(window=60).mean()
        df['ma250'] = df['close'].rolling(window=250).mean()

        # MACD
        macd_data = self.indicator_calc.macd(df['close'])
        df['macd'] = macd_data['macd']
        df['macd_signal'] = macd_data['signal']
        df['macd_hist'] = macd_data['histogram']

        # 成交量移动平均
        df['volume_ma20'] = df['volume'].rolling(window=20).mean()

        # ATR（用于波动率分析）
        df['atr'] = self._calculate_atr(df, period=14)

        return df

    def _calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """计算ATR (Average True Range)"""
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())

        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)

        return true_range.rolling(window=period).mean()

    def _identify_trend(self, df: pd.DataFrame) -> pd.Series:
        """
        识别趋势方向

        Returns:
            1=上涨, -1=下跌, 0=震荡
        """
        trend = pd.Series(0, index=df.index)

        # 均线排列判断
        ma_bullish = (df['ma20'] > df['ma60']) & (df['ma60'] > df['ma250'])
        ma_bearish = (df['ma20'] < df['ma60']) & (df['ma60'] < df['ma250'])

        # MACD判断
        macd_bullish = df['macd'] > df['macd_signal']
        macd_bearish = df['macd'] < df['macd_signal']

        # 综合判断
        trend[ma_bullish & macd_bullish] = 1
        trend[ma_bearish & macd_bearish] = -1
        # 其他情况保持0（震荡）

        return trend

    # ==================== 入场指标计算 ====================

    def _calculate_entry_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算中周期入场指标"""
        # 移动平均线
        df['ema20'] = df['close'].ewm(span=20).mean()
        df['ema60'] = df['close'].ewm(span=60).mean()

        # RSI
        df['rsi'] = self.indicator_calc.rsi(df['close'], period=14)

        # KDJ (简单实现)
        low_9 = df['low'].rolling(window=9).min()
        high_9 = df['high'].rolling(window=9).max()
        rsv = (df['close'] - low_9) / (high_9 - low_9) * 100
        df['kdj_k'] = rsv.ewm(com=3).mean()
        df['kdj_d'] = df['kdj_k'].ewm(com=3).mean()
        df['kdj_j'] = 3 * df['kdj_k'] - 2 * df['kdj_d']

        # MACD
        macd_data = self.indicator_calc.macd(df['close'])
        df['macd'] = macd_data['macd']
        df['macd_signal'] = macd_data['signal']

        return df

    # ==================== 辅助方法 ====================


def align_timeframes(
    large_df: pd.DataFrame,
    medium_df: pd.DataFrame,
    small_df: pd.DataFrame
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    对齐三个时间周期的数据

    Args:
        large_df: 大周期数据
        medium_df: 中周期数据
        small_df: 小周期数据

    Returns:
        对齐后的三个周期数据
    """
    # 确保索引是datetime类型
    for df in [large_df, medium_df, small_df]:
        if not isinstance(df.index, pd.DatetimeIndex):
            df.index = pd.to_datetime(df.index)

    # 获取共同的时间范围
    start_time = max(large_df.index.min(), medium_df.index.min(), small_df.index.min())
    end_time = min(large_df.index.max(), medium_df.index.max(), small_df.index.max())

    # 裁剪到共同范围
    large_aligned = large_df.loc[start_time:end_time]
    medium_aligned = medium_df.loc[start_time:end_time]
    small_aligned = small_df.loc[start_time:end_time]

    return large_aligned, medium_aligned, small_aligned
