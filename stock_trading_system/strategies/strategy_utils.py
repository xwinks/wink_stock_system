"""
策略工具模块

提供策略开发常用的辅助函数和工具类。
"""

import pandas as pd
import numpy as np
from typing import Tuple, List, Dict, Optional, Union


def detect_crossover(series1: pd.Series, series2: pd.Series) -> pd.Series:
    """
    检测两个序列的交叉点

    Args:
        series1: 第一个序列（如短期均线）
        series2: 第二个序列（如长期均线）

    Returns:
        pd.Series: 交叉信号，1表示上穿，-1表示下穿，0表示无交叉

    Example:
        >>> short_ma = data['close'].rolling(5).mean()
        >>> long_ma = data['close'].rolling(20).mean()
        >>> crossover = detect_crossover(short_ma, long_ma)
        >>> print(crossover[crossover != 0])  # 只显示交叉点
    """
    diff = series1 - series2
    diff_prev = diff.shift(1)

    # 上穿：从负值或零变为正值
    crossover_above = (diff_prev <= 0) & (diff > 0)

    # 下穿：从正值或零变为负值
    crossover_below = (diff_prev >= 0) & (diff < 0)

    signals = pd.Series(0, index=series1.index)
    signals.loc[crossover_above] = 1
    signals.loc[crossover_below] = -1

    return signals


def calculate_position_size(
    current_price: float,
    available_cash: float,
    risk_per_trade: float = 0.02,
    stop_loss_pct: Optional[float] = None
) -> int:
    """
    计算合理的买入数量

    Args:
        current_price: 当前价格
        available_cash: 可用资金
        risk_per_trade: 每笔交易的风险比例（默认2%）
        stop_loss_pct: 止损百分比（如果提供，会根据止损计算仓位）

    Returns:
        建议买入数量

    Example:
        >>> quantity = calculate_position_size(
        ...     current_price=100.0,
        ...     available_cash=10000.0,
        ...     risk_per_trade=0.02,
        ...     stop_loss_pct=0.05
        ... )
        >>> print(f"建议买入: {quantity} 股")
    """
    if stop_loss_pct is not None:
        # 根据止损计算仓位：风险金额 / (每股止损金额)
        risk_amount = available_cash * risk_per_trade
        loss_per_share = current_price * stop_loss_pct
        max_shares_by_risk = int(risk_amount / loss_per_share)

        # 同时考虑资金限制
        max_shares_by_capital = int(available_cash / current_price)

        # 取较小值
        return min(max_shares_by_risk, max_shares_by_capital)
    else:
        # 固定风险比例的仓位
        max_investment = available_cash * (1 - risk_per_trade)
        return int(max_investment / current_price)


def filter_signals_by_volume(
    data: pd.DataFrame,
    signals: pd.Series,
    volume_ma_window: int = 20,
    min_volume_ratio: float = 1.2
) -> pd.Series:
    """
    通过成交量过滤信号

    只有当成交量高于平均成交量的一定比例时才发出信号。

    Args:
        data: 包含volume列的DataFrame
        signals: 原始信号序列
        volume_ma_window: 成交量均线窗口期
        min_volume_ratio: 最小成交量比例

    Returns:
        过滤后的信号序列

    Example:
        >>> signals = data['signal']
        >>> filtered = filter_signals_by_volume(data, signals)
        >>> print(f"原始信号数: {(signals != 0).sum()}")
        >>> print(f"过滤后信号数: {(filtered != 0).sum()}")
    """
    if 'volume' not in data.columns:
        return signals

    # 计算成交量均线
    volume_ma = data['volume'].rolling(window=volume_ma_window).mean()

    # 判断成交量是否足够大
    volume_confirmed = data['volume'] >= (volume_ma * min_volume_ratio)

    # 只保留成交量确认的信号
    filtered_signals = signals.copy()
    filtered_signals[~volume_confirmed] = 0

    return filtered_signals


def filter_signals_by_price_change(
    data: pd.DataFrame,
    signals: pd.Series,
    min_change_pct: float = 0.5
) -> pd.Series:
    """
    通过价格变化过滤信号

    只有当价格变化超过最小比例时才发出信号。

    Args:
        data: 包含close列的DataFrame
        signals: 原始信号序列
        min_change_pct: 最小价格变化百分比

    Returns:
        过滤后的信号序列

    Example:
        >>> signals = data['signal']
        >>> filtered = filter_signals_by_price_change(data, signals, min_change_pct=0.5)
    """
    if 'close' not in data.columns:
        return signals

    # 计算价格变化百分比
    price_change = data['close'].pct_change().abs()

    # 只保留价格变化足够大的信号
    price_confirmed = price_change >= (min_change_pct / 100)

    # 只保留价格变化确认的信号
    filtered_signals = signals.copy()
    filtered_signals[~price_confirmed] = 0

    return filtered_signals


def combine_signals(
    signals_list: List[pd.Series],
    method: str = 'majority'
) -> pd.Series:
    """
    组合多个信号序列

    Args:
        signals_list: 信号序列列表
        method: 组合方法
            - 'majority': 多数投票
            - 'unanimous': 一致同意
            - 'any': 任一即可

    Returns:
        组合后的信号序列

    Example:
        >>> sig1 = pd.Series([0, 1, -1, 1])
        >>> sig2 = pd.Series([0, 1, 0, 1])
        >>> combined = combine_signals([sig1, sig2], method='majority')
    """
    if not signals_list:
        return pd.Series(dtype=float)

    # 确保所有信号序列对齐
    aligned_signals = pd.concat(signals_list, axis=1).fillna(0)

    if method == 'majority':
        # 多数投票
        sums = aligned_signals.sum(axis=1)
        result = pd.Series(0, index=aligned_signals.index)
        result[sums > 0] = 1
        result[sums < 0] = -1

    elif method == 'unanimous':
        # 一致同意
        all_same = (aligned_signals == aligned_signals.iloc[:, 0]).all(axis=1)
        result = aligned_signals.iloc[:, 0].copy()
        result[~all_same] = 0

    elif method == 'any':
        # 任一即可（优先非零信号）
        result = aligned_signals.iloc[:, 0].copy()
        for i in range(1, len(aligned_signals.columns)):
            other = aligned_signals.iloc[:, i]
            # 只有当当前为0时才替换
            result = result.where((result != 0) | (other == 0), other)

    else:
        raise ValueError(f"不支持的组合方法: {method}")

    return result


def calculate_stop_loss(
    entry_price: float,
    stop_loss_pct: float,
    side: str = 'long'
) -> float:
    """
    计算止损价格

    Args:
        entry_price: 入场价格
        stop_loss_pct: 止损百分比
        side: 持仓方向 ('long' 或 'short')

    Returns:
        止损价格

    Example:
        >>> stop_price = calculate_stop_loss(100.0, 0.05, 'long')
        >>> print(f"止损价格: {stop_price}")  # 95.0
    """
    if side == 'long':
        return entry_price * (1 - stop_loss_pct)
    elif side == 'short':
        return entry_price * (1 + stop_loss_pct)
    else:
        raise ValueError(f"无效的持仓方向: {side}")


def calculate_take_profit(
    entry_price: float,
    take_profit_pct: float,
    side: str = 'long'
) -> float:
    """
    计算止盈价格

    Args:
        entry_price: 入场价格
        take_profit_pct: 止盈百分比
        side: 持仓方向 ('long' 或 'short')

    Returns:
        止盈价格

    Example:
        >>> tp_price = calculate_take_profit(100.0, 0.10, 'long')
        >>> print(f"止盈价格: {tp_price}")  # 110.0
    """
    if side == 'long':
        return entry_price * (1 + take_profit_pct)
    elif side == 'short':
        return entry_price * (1 - take_profit_pct)
    else:
        raise ValueError(f"无效的持仓方向: {side}")


def analyze_signal_quality(
    data: pd.DataFrame,
    signals: pd.Series,
    forward_days: int = 5
) -> pd.DataFrame:
    """
    分析信号质量（前向验证）

    Args:
        data: 包含close列的价格数据
        signals: 信号序列
        forward_days: 前向验证天数

    Returns:
        信号质量分析结果

    Example:
        >>> quality = analyze_signal_quality(data, signals, forward_days=5)
        >>> print(quality.head())
    """
    if 'close' not in data.columns:
        raise ValueError("数据必须包含close列")

    results = []

    for idx in signals[signals != 0].index:
        signal = signals[idx]
        current_price = data.loc[idx, 'close']

        # 找到forward_days后的价格
        current_pos = data.index.get_loc(idx)
        future_idx = current_pos + forward_days

        if future_idx < len(data):
            future_price = data.iloc[future_idx]['close']
            future_return = (future_price - current_price) / current_price

            # 判断信号是否正确
            if signal == 1:  # 买入信号
                is_correct = future_return > 0
            else:  # 卖出信号
                is_correct = future_return < 0

            results.append({
                'date': idx,
                'signal': signal,
                'price': current_price,
                'future_price': future_price,
                'future_return': future_return,
                'is_correct': is_correct
            })

    if not results:
        return pd.DataFrame()

    return pd.DataFrame(results)


class SignalAggregator:
    """
    信号聚合器

    将多个策略的信号聚合成最终信号。

    Attributes:
        methods: 支持的聚合方法

    Example:
        >>> aggregator = SignalAggregator(method='weighted_average')
        >>> aggregator.add_strategy('ma', ma_signals, weight=0.4)
        >>> aggregator.add_strategy('macd', macd_signals, weight=0.6)
        >>> final_signals = aggregator.aggregate()
    """

    def __init__(self, method: str = 'weighted_average'):
        """
        初始化聚合器

        Args:
            method: 聚合方法
                - 'weighted_average': 加权平均
                - 'majority_vote': 多数投票
                - 'unanimous': 一致
        """
        self.method = method
        self.signals: Dict[str, Tuple[pd.Series, float]] = {}

    def add_strategy(self, name: str, signals: pd.Series, weight: float = 1.0):
        """
        添加策略信号

        Args:
            name: 策略名称
            signals: 信号序列
            weight: 权重（用于加权平均）
        """
        self.signals[name] = (signals, weight)

    def aggregate(self) -> pd.Series:
        """
        聚合所有策略信号

        Returns:
            聚合后的信号序列
        """
        if not self.signals:
            return pd.Series(dtype=float)

        if self.method == 'weighted_average':
            return self._weighted_average()
        elif self.method == 'majority_vote':
            return self._majority_vote()
        elif self.method == 'unanimous':
            return self._unanimous()
        else:
            raise ValueError(f"不支持的聚合方法: {self.method}")

    def _weighted_average(self) -> pd.Series:
        """加权平均聚合"""
        # 将所有信号对齐
        aligned = pd.DataFrame({
            name: sig for name, (sig, _) in self.signals.items()
        })

        weights = pd.Series({
            name: weight for name, (_, weight) in self.signals.items()
        })

        # 计算加权平均
        weighted_sum = (aligned.fillna(0) * weights).sum(axis=1)
        total_weight = weights.sum()

        result = weighted_sum / total_weight

        # 阈值化：>0.5为买入，<-0.5为卖出，中间为持有
        final_signals = pd.Series(0, index=result.index)
        final_signals[result > 0.5] = 1
        final_signals[result < -0.5] = -1

        return final_signals

    def _majority_vote(self) -> pd.Series:
        """多数投票聚合"""
        return combine_signals(
            [sig for sig, _ in self.signals.values()],
            method='majority'
        )

    def _unanimous(self) -> pd.Series:
        """一致聚合"""
        return combine_signals(
            [sig for sig, _ in self.signals.values()],
            method='unanimous'
        )
