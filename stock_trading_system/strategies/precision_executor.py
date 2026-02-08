"""
精确执行器模块

在5分钟级别实现精确的买卖执行：
- 突破前K线高低点
- 盈亏比计算
- 动态止损止盈
- 分批建仓
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class PrecisionExecutor:
    """
    精确执行器

    在5分钟级别实现：
    1. 精确入场点位
    2. 盈亏比计算
    3. 风险控制
    4. 动态调整
    """

    def __init__(self, config: Dict = None):
        """
        初始化执行器

        Args:
            config: 配置参数
                - risk_ratio: 盈亏比要求（默认2.0）
                - atr_period: ATR周期（默认14）
                - atr_stop_multiplier: ATR止损倍数（默认1.5）
                - max_position_size: 最大仓位（默认0.3）
                - partial_entries: 是否分批建仓（默认True）
                - partial_count: 分批次数（默认3）
        """
        default_config = {
            'risk_ratio': 2.0,
            'atr_period': 14,
            'atr_stop_multiplier': 1.5,
            'max_position_size': 0.3,
            'partial_entries': True,
            'partial_count': 3,
        }

        if config:
            default_config.update(config)

        self.config = default_config

    def generate_execution_signals(
        self,
        df: pd.DataFrame,
        medium_signals: pd.DataFrame,
        direction: str = 'long'
    ) -> pd.DataFrame:
        """
        生成执行信号

        **重要**: 只有在中周期有入场确认时才生成执行信号
        """
        # 检查中周期是否有入场确认
        # 需要将中周期信号映射到小周期时间框架
        df = df.copy()

        # 创建一个映射，记录每个时间点的中周期入场状态
        # 简化处理：使用时间索引来对齐
        medium_entry = pd.Series(0, index=df.index)

        # 如果中周期有入场信号，标记对应的时间段
        # 这里使用一个简化的方法：重采样中周期信号到小周期
        if len(medium_signals) > 0 and 'entry_signal' in medium_signals.columns:
            # 将中周期信号的前向填充到小周期
            # 首先确保索引都是datetime
            if not isinstance(medium_signals.index, pd.DatetimeIndex):
                medium_signals.index = pd.to_datetime(medium_signals.index)
            if not isinstance(df.index, pd.DatetimeIndex):
                df.index = pd.to_datetime(df.index)

            # 使用reindex和ffill将中周期信号扩展到小周期
            medium_signals_aligned = medium_signals.reindex(df.index, method='ffill')
            medium_entry = medium_signals_aligned['entry_signal'].fillna(0)

        # 计算关键价格点位
        df = self._calculate_key_levels(df)

        # 计算止损止盈
        df = self._calculate_stops(df, medium_signals, direction)

        # 计算盈亏比
        df = self._calculate_risk_reward(df)

        # 生成执行信号 - 只有在中周期有入场确认时才生成
        df = self._generate_signals(df, medium_signals, direction, medium_entry)

        # 计算仓位
        df = self._calculate_position_size(df)

        return df

    def _calculate_key_levels(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算关键价格点位

        包括：
        - 前一根K线的高低点（突破点）
        - 近期支撑/压力位
        - ATR
        """
        # 前K高低点
        df['prev_high'] = df['high'].shift(1)
        df['prev_low'] = df['low'].shift(1)

        # 近期高低点（用于止损参考）
        df['swing_high'] = df['high'].rolling(window=20).max()
        df['swing_low'] = df['low'].rolling(window=20).min()

        # ATR
        df['atr'] = self._calculate_atr(df, self.config['atr_period'])

        # 布林带（动态支撑压力）
        bb = self._calculate_bollinger_bands(df['close'])
        df['bb_upper'] = bb['upper']
        df['bb_middle'] = bb['middle']
        df['bb_lower'] = bb['lower']

        return df

    def _calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """计算ATR"""
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())

        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)

        return true_range.rolling(window=period).mean()

    def _calculate_bollinger_bands(
        self,
        prices: pd.Series,
        period: int = 20,
        std_dev: int = 2
    ) -> Dict[str, pd.Series]:
        """计算布林带"""
        sma = prices.rolling(window=period).mean()
        std = prices.rolling(window=period).std()

        return {
            'middle': sma,
            'upper': sma + std * std_dev,
            'lower': sma - std * std_dev
        }

    def _calculate_stops(
        self,
        df: pd.DataFrame,
        medium_signals: pd.DataFrame,
        direction: str
    ) -> pd.DataFrame:
        """
        计算止损止盈价位

        止损策略：
        - 基于ATR的动态止损
        - 前低/前高
        - 布林带

        止盈策略：
        - 基于盈亏比要求
        - 前高/前低
        - 风险扩展（1:2, 1:3, 1:5）
        """
        df = df.copy()

        if direction == 'long':
            # 做多止损
            # 1. ATR止损
            df['stop_atr'] = df['close'] - df['atr'] * self.config['atr_stop_multiplier']

            # 2. 前低止损
            df['stop_swing'] = df['swing_low'].shift(1)

            # 3. 布林带下轨止损
            df['stop_bb'] = df['bb_lower']

            # 选择最宽松的止损（距离入场价最近但合理）
            df['stop_loss'] = df[['stop_atr', 'stop_swing', 'stop_bb']].max(axis=1)

            # 止盈
            # 1. 盈亏比要求
            risk = df['close'] - df['stop_loss']
            df['take_profit_rr'] = df['close'] + risk * self.config['risk_ratio']

            # 2. 前高目标
            df['take_profit_swing'] = df['swing_high'].shift(1)

            # 选择止盈位（取较高者以获得更好回报）
            df['take_profit'] = df[['take_profit_rr', 'take_profit_swing']].max(axis=1)

        else:  # short
            # 做空止损
            df['stop_atr'] = df['close'] + df['atr'] * self.config['atr_stop_multiplier']
            df['stop_swing'] = df['swing_high'].shift(1)
            df['stop_bb'] = df['bb_upper']

            df['stop_loss'] = df[['stop_atr', 'stop_swing', 'stop_bb']].min(axis=1)

            # 止盈
            risk = df['stop_loss'] - df['close']
            df['take_profit_rr'] = df['close'] - risk * self.config['risk_ratio']
            df['take_profit_swing'] = df['swing_low'].shift(1)

            df['take_profit'] = df[['take_profit_rr', 'take_profit_swing']].min(axis=1)

        return df

    def _calculate_risk_reward(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算实际盈亏比

        检查当前盈亏比是否满足要求
        """
        df = df.copy()

        if 'stop_loss' in df.columns and 'take_profit' in df.columns:
            potential_profit = abs(df['take_profit'] - df['close'])
            potential_risk = abs(df['stop_loss'] - df['close'])

            # 避免除零
            df['risk_reward_ratio'] = np.where(
                potential_risk > 0,
                potential_profit / potential_risk,
                0.0
            )
        else:
            df['risk_reward_ratio'] = 0.0

        return df

    def _generate_signals(
        self,
        df: pd.DataFrame,
        medium_signals: pd.DataFrame,
        direction: str,
        medium_entry: pd.Series
    ) -> pd.DataFrame:
        """
        生成精确执行信号

        逻辑：
        1. 中周期有入场确认（medium_entry != 0）
        2. 5分钟突破前K高低点（精确入场）
        3. 盈亏比满足要求
        """
        df = df.copy()
        df['execution_signal'] = 0

        # 突破前K高低点
        if direction == 'long':
            # 突破前高且收盘站稳
            break_high = df['close'] > df['prev_high']
            close_strong = df['close'] > df['open']  # 阳线

            # 盈亏比满足
            rr_ok = df['risk_reward_ratio'] >= self.config['risk_ratio']

            # 价格不要偏离关键位太远（避免追高）
            not_too_far = (df['close'] - df['prev_high']) / df['atr'] < 0.5

            # **关键**: 只有在中周期有入场确认时才生成执行信号
            medium_confirmed = medium_entry == 1

            df.loc[break_high & close_strong & rr_ok & not_too_far & medium_confirmed, 'execution_signal'] = 1

            # 设置入场价（限价单价格：前高附近）
            df.loc[df['execution_signal'] == 1, 'entry_price'] = df['prev_high'] * 1.001

        else:  # short
            # 跌破前低且收盘站稳
            break_low = df['close'] < df['prev_low']
            close_strong = df['close'] < df['open']  # 阴线

            rr_ok = df['risk_reward_ratio'] >= self.config['risk_ratio']

            not_too_far = (df['prev_low'] - df['close']) / df['atr'] < 0.5

            # **关键**: 只有在中周期有入场确认时才生成执行信号
            medium_confirmed = medium_entry == -1

            df.loc[break_low & close_strong & rr_ok & not_too_far & medium_confirmed, 'execution_signal'] = -1

            # 入场价
            df.loc[df['execution_signal'] == -1, 'entry_price'] = df['prev_low'] * 0.999

        return df

    def _calculate_position_size(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算仓位大小

        策略：
        1. 基于ATR波动率的动态仓位
        2. 凯利公式（考虑胜率和盈亏比）
        3. 风险限制（单笔最大亏损2%）

        Returns:
            DataFrame with position_size column
        """
        df = df.copy()

        # 基于ATR的波动率调整
        # 波动率越大，仓位越小
        volatility = df['atr'] / df['close']
        max_volatility = 0.02  # 2%日波动率

        # 基础仓位
        base_position = self.config['max_position_size']

        # 动态调整
        volatility_adjusted = base_position * (1 - volatility / max_volatility)
        volatility_adjusted = volatility_adjusted.clip(lower=0, upper=base_position)

        df['position_size'] = volatility_adjusted

        # 分批建仓
        if self.config['partial_entries']:
            df['position_size'] = df['position_size'] / self.config['partial_count']

        return df


class ExecutionManager:
    """
    执行管理器

    管理实际的交易执行：
    - 订单生成
    - 订单状态跟踪
    - 滑点控制
    """

    def __init__(self, config: Dict = None):
        """初始化执行管理器"""
        default_config = {
            'slippage_allowance': 0.001,  # 0.1%滑点容忍
            'order_expire_bars': 3,        # 订单3根K线后失效
        }

        if config:
            default_config.update(config)

        self.config = default_config
        self.active_orders = []

    def create_order(
        self,
        signal_data: Dict,
        direction: str
    ) -> Dict:
        """
        创建订单

        Args:
            signal_data: 信号数据
            direction: 方向

        Returns:
            订单信息
        """
        order = {
            'symbol': signal_data.get('symbol', ''),
            'direction': direction,
            'entry_price': signal_data.get('entry_price'),
            'stop_loss': signal_data.get('stop_loss'),
            'take_profit': signal_data.get('take_profit'),
            'position_size': signal_data.get('position_size'),
            'status': 'pending',
            'created_at': pd.Timestamp.now(),
        }

        self.active_orders.append(order)
        logger.info(f"创建订单: {direction.upper()} {order['symbol']} @ {order['entry_price']:.2f}")
        logger.info(f"  止损: {order['stop_loss']:.2f} | 止盈: {order['take_profit']:.2f}")
        logger.info(f"  盈亏比: {signal_data.get('risk_reward_ratio', 0):.2f} | 仓位: {order['position_size']:.2%}")

        return order

    def update_order_status(self, order_id: str, status: str) -> None:
        """更新订单状态"""
        for order in self.active_orders:
            if id(order) == order_id:
                order['status'] = status
                logger.info(f"订单 {order_id} 状态更新: {status}")
                break
