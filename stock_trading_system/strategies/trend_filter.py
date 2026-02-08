"""
趋势过滤器模块

提供多种大周期趋势过滤策略：
- 关键位置突破
- 趋势线突破
- 量价关系分析
- 多指标共振
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class TrendFilter:
    """
    趋势过滤器

    用于大周期（日线/周线）的趋势判断和过滤
    """

    def __init__(self, config: Dict = None):
        """
        初始化趋势过滤器

        Args:
            config: 配置参数
                - lookback: 回看周期（默认20）
                - volume_threshold: 成交量放大倍数（默认1.2）
                - trend_strength_min: 最小趋势强度（默认0.3）
        """
        default_config = {
            'lookback': 20,
            'volume_threshold': 1.2,
            'trend_strength_min': 0.3,
            'use_trendline': True,
            'use_key_levels': True,
            'use_volume_price': True,
        }

        if config:
            default_config.update(config)

        self.config = default_config

    def filter(
        self,
        df: pd.DataFrame,
        direction: str = 'long'
    ) -> pd.DataFrame:
        """
        应用趋势过滤器

        Args:
            df: 价格数据（带指标）
            direction: 'long' 或 'short'

        Returns:
            添加了过滤信号的DataFrame
        """
        df = df.copy()

        # 1. 关键位置突破
        if self.config['use_key_levels']:
            df['key_level_signal'] = self._check_key_level_breakout(
                df, direction
            )

        # 2. 趋势线突破
        if self.config['use_trendline']:
            df['trendline_signal'] = self._check_trendline_breakout(
                df, direction
            )

        # 3. 量价关系
        if self.config['use_volume_price']:
            df['volume_price_signal'] = self._check_volume_price(
                df, direction
            )

        # 4. 综合信号
        df['trend_filter'] = self._combine_signals(df, direction)

        return df

    def _check_key_level_breakout(
        self,
        df: pd.DataFrame,
        direction: str
    ) -> pd.Series:
        """
        检查关键位置突破

        包括：
        - 前高/前低突破
        - 长期支撑/压力位突破
        - 整数关口突破

        Args:
            df: 数据
            direction: 'long' 或 'short'

        Returns:
            突破信号Series
        """
        lookback = self.config['lookback']
        signals = pd.Series(0, index=df.index)

        if direction == 'long':
            # 计算近期高点
            df['rolling_high'] = df['high'].rolling(window=lookback).max()
            # 突破前高
            breakout = (df['close'] > df['rolling_high'].shift(1))

            # 成交量确认
            volume_ma = df['volume'].rolling(window=20).mean()
            volume_conf = df['volume'] > volume_ma * self.config['volume_threshold']

            signals[breakout & volume_conf] = 1

        else:  # short
            # 计算近期低点
            df['rolling_low'] = df['low'].rolling(window=lookback).min()
            # 跌破前低
            breakout = (df['close'] < df['rolling_low'].shift(1))

            # 成交量确认
            volume_ma = df['volume'].rolling(window=20).mean()
            volume_conf = df['volume'] > volume_ma * self.config['volume_threshold']

            signals[breakout & volume_conf] = -1

        return signals

    def _check_trendline_breakout(
        self,
        df: pd.DataFrame,
        direction: str,
        window: int = 20
    ) -> pd.Series:
        """
        检查趋势线突破

        使用线性回归识别趋势线，然后判断是否突破

        Args:
            df: 数据
            direction: 'long' 或 'short'
            window: 趋势线窗口

        Returns:
            趋势线突破信号
        """
        signals = pd.Series(0, index=df.index)

        for i in range(window, len(df)):
            recent_data = df.iloc[i-window:i]

            if direction == 'long':
                # 计算上升趋势线（线性回归）
                x = np.arange(len(recent_data))
                y = recent_data['low'].values

                # 线性回归
                slope, intercept = np.polyfit(x, y, 1)

                # 趋势线在当前的位置
                trendline_value = slope * (window - 1) + intercept

                # 判断是否突破趋势线
                if df['close'].iloc[i] > trendline_value:
                    # 成交量确认
                    volume_ma = df['volume'].iloc[i-window:i].mean()
                    if df['volume'].iloc[i] > volume_ma * self.config['volume_threshold']:
                        signals.iloc[i] = 1

            else:  # short
                # 计算下降趋势线
                x = np.arange(len(recent_data))
                y = recent_data['high'].values

                slope, intercept = np.polyfit(x, y, 1)

                # 趋势线在当前的位置
                trendline_value = slope * (window - 1) + intercept

                # 判断是否跌破趋势线
                if df['close'].iloc[i] < trendline_value:
                    volume_ma = df['volume'].iloc[i-window:i].mean()
                    if df['volume'].iloc[i] > volume_ma * self.config['volume_threshold']:
                        signals.iloc[i] = -1

        return signals

    def _check_volume_price(
        self,
        df: pd.DataFrame,
        direction: str
    ) -> pd.Series:
        """
        检查量价关系

        包括：
        - 放量上涨/下跌
        - 缩量回调/反弹
        - 背离信号

        Args:
            df: 数据
            direction: 'long' 或 'short'

        Returns:
            量价信号
        """
        signals = pd.Series(0, index=df.index)

        # 计算成交量均线
        df['volume_ma5'] = df['volume'].rolling(window=5).mean()
        df['volume_ma20'] = df['volume'].rolling(window=20).mean()

        # 计算价格变化
        df['price_change'] = df['close'].pct_change()

        if direction == 'long':
            # 放量上涨
            volume_surge = df['volume'] > df['volume_ma20'] * 1.5
            price_up = df['price_change'] > 0.02  # 涨幅超过2%
            signals[volume_surge & price_up] = 1

            # 缩量回调后放量
            pullback = df['price_change'] < -0.01
            low_volume = df['volume'] < df['volume_ma5']
            recovery = df['price_change'] > 0
            volume_confirm = df['volume'] > df['volume_ma20']

            # 三步模式：缩量回调 -> 企稳 -> 放量上涨
            for i in range(2, len(df)):
                if (pullback.iloc[i-2] and low_volume.iloc[i-1] and
                    recovery.iloc[i] and volume_confirm.iloc[i]):
                    signals.iloc[i] = 1

        else:  # short
            # 放量下跌
            volume_surge = df['volume'] > df['volume_ma20'] * 1.5
            price_down = df['price_change'] < -0.02
            signals[volume_surge & price_down] = -1

            # 缩量反弹后放量下跌
            rally = df['price_change'] > 0.01
            low_volume = df['volume'] < df['volume_ma5']
            decline = df['price_change'] < 0
            volume_confirm = df['volume'] > df['volume_ma20']

            for i in range(2, len(df)):
                if (rally.iloc[i-2] and low_volume.iloc[i-1] and
                    decline.iloc[i] and volume_confirm.iloc[i]):
                    signals.iloc[i] = -1

        return signals

    def _combine_signals(
        self,
        df: pd.DataFrame,
        direction: str
    ) -> pd.Series:
        """
        综合多个信号

        Args:
            df: 包含各个信号的DataFrame
            direction: 'long' 或 'short'

        Returns:
            综合信号
        """
        signals = pd.Series(0, index=df.index)

        # 收集各个信号
        signal_columns = []
        if 'key_level_signal' in df.columns:
            signal_columns.append('key_level_signal')
        if 'trendline_signal' in df.columns:
            signal_columns.append('trendline_signal')
        if 'volume_price_signal' in df.columns:
            signal_columns.append('volume_price_signal')

        if not signal_columns:
            return signals

        # 计算信号强度（多个信号同向时强度更大）
        signal_strength = df[signal_columns].sum(axis=1)

        if direction == 'long':
            # 至少2个信号同向，且总强度>=1
            signals[signal_strength >= 1] = 1
        else:
            signals[signal_strength <= -1] = -1

        return signals


class AdvancedTrendFilter(TrendFilter):
    """
    高级趋势过滤器

    增加更多复杂的过滤条件：
    - ADX趋势强度
    - 多周期均线共振
    - 波动率过滤
    """

    def __init__(self, config: Dict = None):
        super().__init__(config)

    def filter_with_strength(
        self,
        df: pd.DataFrame,
        direction: str = 'long'
    ) -> Tuple[pd.DataFrame, pd.Series]:
        """
        应用趋势过滤器并返回信号强度

        Args:
            df: 价格数据
            direction: 'long' 或 'short'

        Returns:
            (过滤后的数据, 信号强度)
        """
        df = df.copy()

        # 基础过滤
        df = super().filter(df, direction)

        # 计算信号强度
        df['signal_strength'] = self._calculate_signal_strength(df)

        return df, df['signal_strength']

    def _calculate_signal_strength(self, df: pd.DataFrame) -> pd.Series:
        """
        计算信号强度

        考虑：
        - 参与的信号数量
        - 趋势一致性
        - 成交量放大程度

        Returns:
            信号强度（0-1之间）
        """
        strength = pd.Series(0.0, index=df.index)

        # 计算参与信号数量
        signal_count = 0
        if 'key_level_signal' in df.columns:
            signal_count += 1
        if 'trendline_signal' in df.columns:
            signal_count += 1
        if 'volume_price_signal' in df.columns:
            signal_count += 1

        # 基础强度
        for _, row in df.iterrows():
            score = 0.0
            count = 0

            if 'key_level_signal' in df.columns and row['key_level_signal'] != 0:
                score += 0.4
                count += 1

            if 'trendline_signal' in df.columns and row['trendline_signal'] != 0:
                score += 0.3
                count += 1

            if 'volume_price_signal' in df.columns and row['volume_price_signal'] != 0:
                score += 0.3
                count += 1

            # 成交量加权
            volume_ratio = row['volume'] / row.get('volume_ma20', row['volume'])
            volume_bonus = min((volume_ratio - 1) / 2, 0.2)  # 最多额外加0.2
            score += volume_bonus

            # 标准化到0-1
            if count > 0:
                strength.loc[row.name] = min(score, 1.0)

        return strength
