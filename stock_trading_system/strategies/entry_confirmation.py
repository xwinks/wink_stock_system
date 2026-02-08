"""
入场确认器模块

提供4种中周期（1小时/4小时）入场确认策略：
1. PullbackEntry - 回调入场策略
2. ResonanceEntry - 多指标共振策略
3. TimeFrameResonanceEntry - 周期共振策略
4. PatternEntry - 形态确认策略
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class EntryConfirmation:
    """
    入场确认器基类

    用于中周期（1小时/4小时）的入场时机确认
    """

    def __init__(self, config: Dict = None):
        """初始化入场确认器"""
        default_config = {
            'atr_period': 14,
            'atr_multiplier': 1.5,
            'rsi_period': 14,
            'rsi_oversold': 30,
            'rsi_overbought': 70,
        }

        if config:
            default_config.update(config)

        self.config = default_config

    def confirm(
        self,
        df: pd.DataFrame,
        large_signals: pd.DataFrame,
        direction: str = 'long'
    ) -> pd.DataFrame:
        """
        确认入场时机

        Args:
            df: 中周期数据
            large_signals: 大周期信号
            direction: 'long' 或 'short'

        Returns:
            添加了入场信号的DataFrame
        """
        raise NotImplementedError("子类需要实现此方法")


class PullbackEntry(EntryConfirmation):
    """
    回调入场策略

    等待大周期信号后，在中周期出现回调/反弹到关键位置时入场
    """

    def confirm(
        self,
        df: pd.DataFrame,
        large_signals: pd.DataFrame,
        direction: str = 'long'
    ) -> pd.DataFrame:
        """
        回调入场确认

        逻辑：
        - 做多：等待价格回调到EMA20或前期支撑位
        - 做空：等待价格反弹到EMA20或前期压力位

        Args:
            df: 中周期数据
            large_signals: 大周期信号
            direction: 'long' 或 'short'

        Returns:
            带入场信号的数据
        """
        df = df.copy()

        # 计算关键位置
        df['ema20'] = df['close'].ewm(span=20).mean()
        df['ema60'] = df['close'].ewm(span=60).mean()

        # ATR用于判断回调深度
        df['atr'] = self._calculate_atr(df, self.config['atr_period'])

        # 前期支撑/压力位
        df['support'] = df['low'].rolling(window=20).min()
        df['resistance'] = df['high'].rolling(window=20).max()

        # 生成入场信号
        df['entry_signal'] = 0

        if direction == 'long':
            # 回调到EMA20附近
            pullback_to_ema20 = (
                (df['low'] <= df['ema20'] * 1.02) &  # 接近EMA20（2%容差）
                (df['low'] >= df['ema20'] * 0.98) &
                (df['close'] > df['open'])  # 收盘上涨
            )

            # 回调到支撑位
            pullback_to_support = (
                (df['low'] <= df['support'].shift(1) * 1.01) &
                (df['close'] > df['open'])
            )

            # 结合大周期的趋势背景
            large_trend_ok = large_signals['trend'].iloc[-1] == 1

            df.loc[
                (pullback_to_ema20 | pullback_to_support) & large_trend_ok,
                'entry_signal'
            ] = 1

        else:  # short
            # 反弹到EMA20附近
            rally_to_ema20 = (
                (df['high'] >= df['ema20'] * 0.98) &
                (df['high'] <= df['ema20'] * 1.02) &
                (df['close'] < df['open'])
            )

            # 反弹到压力位
            rally_to_resistance = (
                (df['high'] >= df['resistance'].shift(1) * 0.99) &
                (df['close'] < df['open'])
            )

            large_trend_ok = large_signals['trend'].iloc[-1] == -1

            df.loc[
                (rally_to_ema20 | rally_to_resistance) & large_trend_ok,
                'entry_signal'
            ] = -1

        return df

    def _calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """计算ATR"""
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())

        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)

        return true_range.rolling(window=period).mean()


class ResonanceEntry(EntryConfirmation):
    """
    多指标共振策略

    中周期多指标（MACD + KDJ + RSI + 均线）全部同向时确认
    """

    def confirm(
        self,
        df: pd.DataFrame,
        large_signals: pd.DataFrame,
        direction: str = 'long'
    ) -> pd.DataFrame:
        """
        多指标共振确认

        逻辑：
        - 至少3个指标同向
        - 成交量配合
        - 考虑大周期趋势

        Args:
            df: 中周期数据
            large_signals: 大周期信号
            direction: 'long' 或 'short'

        Returns:
            带入场信号的数据
        """
        df = df.copy()

        # 计算指标
        df = self._calculate_indicators(df)

        # 生成共振信号
        df['entry_signal'] = 0

        if direction == 'long':
            # 各指标看多信号
            macd_bull = df['macd'] > df['macd_signal']
            kdj_bull = (df['kdj_k'] > df['kdj_d']) & (df['kdj_d'] > 20)
            rsi_bull = (df['rsi'] > 40) & (df['rsi'] < 70)  # 不超买
            ma_bull = df['ema20'] > df['ema60']

            # 成交量放大
            volume_ma = df['volume'].rolling(window=20).mean()
            volume_ok = df['volume'] > volume_ma * 1.1

            # 计数
            bull_count = (
                macd_bull.astype(int) +
                kdj_bull.astype(int) +
                rsi_bull.astype(int) +
                ma_bull.astype(int)
            )

            # 至少3个指标看多且成交量配合
            df.loc[(bull_count >= 3) & volume_ok, 'entry_signal'] = 1

        else:  # short
            macd_bear = df['macd'] < df['macd_signal']
            kdj_bear = (df['kdj_k'] < df['kdj_d']) & (df['kdj_d'] < 80)
            rsi_bear = (df['rsi'] < 60) & (df['rsi'] > 30)
            ma_bear = df['ema20'] < df['ema60']

            volume_ma = df['volume'].rolling(window=20).mean()
            volume_ok = df['volume'] > volume_ma * 1.1

            bear_count = (
                macd_bear.astype(int) +
                kdj_bear.astype(int) +
                rsi_bear.astype(int) +
                ma_bear.astype(int)
            )

            df.loc[(bear_count >= 3) & volume_ok, 'entry_signal'] = -1

        return df

    def _calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算所需指标"""
        # EMA
        df['ema20'] = df['close'].ewm(span=20).mean()
        df['ema60'] = df['close'].ewm(span=60).mean()

        # MACD
        ema12 = df['close'].ewm(span=12).mean()
        ema26 = df['close'].ewm(span=26).mean()
        df['macd'] = ema12 - ema26
        df['macd_signal'] = df['macd'].ewm(span=9).mean()

        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))

        # KDJ
        low_9 = df['low'].rolling(window=9).min()
        high_9 = df['high'].rolling(window=9).max()
        rsv = (df['close'] - low_9) / (high_9 - low_9) * 100
        df['kdj_k'] = rsv.ewm(com=3).mean()
        df['kdj_d'] = df['kdj_k'].ewm(com=3).mean()
        df['kdj_j'] = 3 * df['kdj_k'] - 2 * df['kdj_d']

        return df


class TimeFrameResonanceEntry(EntryConfirmation):
    """
    周期共振策略

    快线（1小时）和慢线（4小时）同方向时才确认
    """

    def confirm(
        self,
        df: pd.DataFrame,
        large_signals: pd.DataFrame,
        direction: str = 'long',
        faster_df: Optional[pd.DataFrame] = None
    ) -> pd.DataFrame:
        """
        周期共振确认

        逻辑：
        - 1小时和4小时趋势相同
        - 1小时在4周期的趋势方向上

        Args:
            df: 中周期数据（4小时）
            large_signals: 大周期信号
            direction: 'long' 或 'short'
            faster_df: 更快周期的数据（1小时），可选

        Returns:
            带入场信号的数据
        """
        df = df.copy()

        # 计算当前周期趋势
        df['ema20'] = df['close'].ewm(span=20).mean()
        df['ema60'] = df['close'].ewm(span=60).mean()
        df['trend'] = 0
        df.loc[df['ema20'] > df['ema60'], 'trend'] = 1
        df.loc[df['ema20'] < df['ema60'], 'trend'] = -1

        # 如果有更快的周期数据，检查共振
        if faster_df is not None:
            faster_df = faster_df.copy()
            faster_df['ema20'] = faster_df['close'].ewm(span=20).mean()
            faster_df['ema60'] = faster_df['close'].ewm(span=60).mean()
            faster_df['trend'] = 0
            faster_df.loc[faster_df['ema20'] > faster_df['ema60'], 'trend'] = 1
            faster_df.loc[faster_df['ema20'] < faster_df['ema60'], 'trend'] = -1

            # 对齐时间并检查共振
            resonance = self._check_resonance(df, faster_df)
        else:
            # 没有更快周期，只看当前周期的趋势持续性
            df['trend_persist'] = df['trend'].rolling(window=3).sum()
            if direction == 'long':
                resonance = df['trend_persist'] == 3  # 连续3个周期都看多
            else:
                resonance = df['trend_persist'] == -3

        # 生成信号
        df['entry_signal'] = 0

        # 结合大周期趋势
        large_trend_ok = (direction == 'long' and large_signals['trend'].iloc[-1] == 1) or \
                          (direction == 'short' and large_signals['trend'].iloc[-1] == -1)

        if direction == 'long':
            df.loc[resonance & large_trend_ok, 'entry_signal'] = 1
        else:
            df.loc[resonance & large_trend_ok, 'entry_signal'] = -1

        return df

    def _check_resonance(
        self,
        slow_df: pd.DataFrame,
        fast_df: pd.DataFrame
    ) -> pd.Series:
        """检查周期共振"""
        # 简化实现：对齐时间戳并检查趋势是否一致
        resonance = pd.Series(False, index=slow_df.index)

        for i in range(len(slow_df)):
            try:
                # 找到快周期中对应的时间点
                slow_time = slow_df.index[i]
                if slow_time in fast_df.index:
                    fast_idx = fast_df.index.get_loc(slow_time)
                    # 检查前后几个时间点的趋势
                    fast_window = fast_df.iloc[max(0, fast_idx-2):fast_idx+3]
                    if len(fast_window) > 0:
                        fast_trend_ok = (fast_window['trend'] == slow_df['trend'].iloc[i]).all()
                        resonance.iloc[i] = fast_trend_ok
            except:
                continue

        return resonance


class PatternEntry(EntryConfirmation):
    """
    形态确认策略

    等待中周期出现特定形态，如：
    - 旗形整理突破
    - 三角形整理突破
    - 楔形整理突破
    """

    def confirm(
        self,
        df: pd.DataFrame,
        large_signals: pd.DataFrame,
        direction: str = 'long'
    ) -> pd.DataFrame:
        """
        形态确认

        逻辑：
        - 识别整理形态
        - 等待突破
        - 成交量确认

        Args:
            df: 中周期数据
            large_signals: 大周期信号
            direction: 'long' 或 'short'

        Returns:
            带入场信号的数据
        """
        df = df.copy()

        # 检测各种形态
        df['flag_pattern'] = self._detect_flag_pattern(df)
        df['triangle_pattern'] = self._detect_triangle_pattern(df)
        df['wedge_pattern'] = self._detect_wedge_pattern(df)

        # 生成信号
        df['entry_signal'] = 0

        if direction == 'long':
            # 任何看多形态突破且成交量配合
            volume_ma = df['volume'].rolling(window=20).mean()
            volume_conf = df['volume'] > volume_ma * 1.2

            pattern_breakout = (
                (df['flag_pattern'] == 1) |
                (df['triangle_pattern'] == 1) |
                (df['wedge_pattern'] == 1)
            ) & volume_conf

            # 大周期趋势配合
            large_trend_ok = large_signals['trend'].iloc[-1] == 1

            df.loc[pattern_breakout & large_trend_ok, 'entry_signal'] = 1

        else:  # short
            volume_ma = df['volume'].rolling(window=20).mean()
            volume_conf = df['volume'] > volume_ma * 1.2

            pattern_breakout = (
                (df['flag_pattern'] == -1) |
                (df['triangle_pattern'] == -1) |
                (df['wedge_pattern'] == -1)
            ) & volume_conf

            large_trend_ok = large_signals['trend'].iloc[-1] == -1

            df.loc[pattern_breakout & large_trend_ok, 'entry_signal'] = -1

        return df

    def _detect_flag_pattern(self, df: pd.DataFrame) -> pd.Series:
        """
        检测旗形形态

        特征：
        - 强趋势后的横盘整理
        - 成交量萎缩
        - 突破时成交量放大
        """
        pattern = pd.Series(0, index=df.index)

        # 简化实现：检测低波动率后的大幅突破
        window = 10

        for i in range(window, len(df)):
            recent = df.iloc[i-window:i]

            # 计算波动率
            volatility = recent['high'].max() - recent['low'].min()
            avg_range = (recent['high'] - recent['low']).abs().mean()

            # 检查是否在整理（低波动）
            consolidation = volatility < avg_range * 2

            # 检查成交量是否萎缩
            volume_ma = df['volume'].iloc[i-window:i].mean()
            low_volume = df['volume'].iloc[i-1] < volume_ma * 0.8

            # 检查是否突破
            price_change = df['close'].pct_change()
            breakout = abs(price_change.iloc[i]) > 0.02  # 突破2%

            if consolidation and low_volume and breakout:
                if df['close'].iloc[i] > df['open'].iloc[i]:
                    pattern.iloc[i] = 1
                elif df['close'].iloc[i] < df['open'].iloc[i]:
                    pattern.iloc[i] = -1

        return pattern

    def _detect_triangle_pattern(self, df: pd.DataFrame) -> pd.Series:
        """检测三角形形态（简化）"""
        # TODO: 实现更复杂的三角形识别
        return pd.Series(0, index=df.index)

    def _detect_wedge_pattern(self, df: pd.DataFrame) -> pd.Series:
        """检测楔形形态（简化）"""
        # TODO: 实现更复杂的楔形识别
        return pd.Series(0, index=df.index)


# 工厂函数
def create_entry_confirmation(
    strategy_type: str,
    config: Dict = None
) -> EntryConfirmation:
    """
    创建入场确认器

    Args:
        strategy_type: 策略类型 ('pullback', 'resonance', 'timeframe', 'pattern')
        config: 配置参数

    Returns:
        入场确认器实例
    """
    strategies = {
        'pullback': PullbackEntry,
        'resonance': ResonanceEntry,
        'timeframe': TimeFrameResonanceEntry,
        'pattern': PatternEntry,
    }

    if strategy_type not in strategies:
        raise ValueError(f"未知的策略类型: {strategy_type}")

    return strategies[strategy_type](config)
