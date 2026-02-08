"""
投资组合管理模块

负责管理投资组合的状态，包括持仓、资金、收益等。
"""

import pandas as pd
from typing import Dict, Optional
from datetime import datetime
from collections import defaultdict
from dataclasses import dataclass


@dataclass
class Position:
    """持仓信息"""
    symbol: str
    quantity: int
    cost_price: float
    current_price: float

    @property
    def market_value(self) -> float:
        """市值"""
        return self.quantity * self.current_price

    @property
    def cost_value(self) -> float:
        """成本"""
        return self.quantity * self.cost_price

    @property
    def profit_loss(self) -> float:
        """盈亏"""
        return self.market_value - self.cost_value

    @property
    def profit_loss_ratio(self) -> float:
        """盈亏比例"""
        if self.cost_value == 0:
            return 0.0
        return self.profit_loss / self.cost_value


class Portfolio:
    """
    投资组合类

    管理投资组合的现金、持仓、平均成本、净值历史等信息。
    """

    def __init__(self, initial_cash: float = 100000.0):
        """
        初始化投资组合

        Args:
            initial_cash: 初始资金，默认100000
        """
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.current_value = initial_cash
        self.positions: Dict[str, int] = {}  # 股票代码 -> 持仓数量
        self.avg_costs: Dict[str, float] = {}  # 股票代码 -> 平均成本
        self.value_history: Dict[datetime, float] = {}  # 时间 -> 净值

    def buy(self, symbol: str, shares: int, price: float) -> None:
        """
        买入股票

        Args:
            symbol: 股票代码
            shares: 买入数量
            price: 买入价格

        Raises:
            ValueError: 如果资金不足、数量或价格不合法
        """
        # 参数验证
        if shares <= 0:
            raise ValueError("shares must be positive")
        if price <= 0:
            raise ValueError("price must be positive")

        # 检查资金
        cost = shares * price
        if cost > self.cash:
            raise ValueError(f"Insufficient cash: need {cost}, have {self.cash}")

        # 更新现金
        self.cash -= cost

        # 更新持仓
        if symbol in self.positions:
            # 已有持仓，计算新的平均成本
            old_shares = self.positions[symbol]
            old_cost = self.avg_costs[symbol]
            total_shares = old_shares + shares
            new_avg_cost = (old_shares * old_cost + shares * price) / total_shares

            self.positions[symbol] = total_shares
            self.avg_costs[symbol] = new_avg_cost
        else:
            # 新建持仓
            self.positions[symbol] = shares
            self.avg_costs[symbol] = price

        # 更新当前净值（使用成本价）
        self._update_current_value()

    def sell(self, symbol: str, shares: int, price: float) -> None:
        """
        卖出股票

        Args:
            symbol: 股票代码
            shares: 卖出数量
            price: 卖出价格

        Raises:
            ValueError: 如果持仓不足、数量或价格不合法
        """
        # 参数验证
        if shares <= 0:
            raise ValueError("shares must be positive")
        if price <= 0:
            raise ValueError("price must be positive")

        # 检查持仓
        if symbol not in self.positions:
            raise ValueError(f"No position for {symbol}")

        if shares > self.positions[symbol]:
            raise ValueError(
                f"Insufficient shares: trying to sell {shares}, "
                f"but only have {self.positions[symbol]}"
            )

        # 更新现金
        self.cash += shares * price

        # 更新持仓
        remaining_shares = self.positions[symbol] - shares
        if remaining_shares == 0:
            # 清仓，删除该股票
            del self.positions[symbol]
            del self.avg_costs[symbol]
        else:
            self.positions[symbol] = remaining_shares
            # 平均成本不变

        # 更新当前净值（使用成本价）
        self._update_current_value()

    def has_position(self, symbol: str) -> bool:
        """
        检查是否有持仓

        Args:
            symbol: 股票代码

        Returns:
            是否持有该股票
        """
        return symbol in self.positions and self.positions[symbol] > 0

    def update_value(self, prices: Dict[str, float]) -> None:
        """
        更新当前净值

        根据给定的市场价格更新投资组合的当前净值。
        如果某个股票没有提供价格，则使用其平均成本。

        Args:
            prices: 股票代码 -> 市场价格
        """
        # 计算持仓市值
        position_value = self.get_total_position_value(prices)

        # 更新净值
        self.current_value = self.cash + position_value

    def track_history(self, timestamp: datetime) -> None:
        """
        记录净值历史

        Args:
            timestamp: 时间戳
        """
        self.value_history[timestamp] = self.current_value

    def get_equity_curve(self) -> pd.Series:
        """
        获取净值曲线

        Returns:
            净值时间序列，索引为时间，值为净值
        """
        if not self.value_history:
            return pd.Series(dtype=float, name='value')

        # 按时间排序
        sorted_history = dict(sorted(self.value_history.items()))
        equity_curve = pd.Series(sorted_history)
        equity_curve.index.name = 'date'
        equity_curve.name = 'value'
        return equity_curve

    def get_position_value(self, symbol: str, price: Optional[float]) -> float:
        """
        获取指定股票的持仓市值

        Args:
            symbol: 股票代码
            price: 市场价格，如果为None则使用平均成本

        Returns:
            持仓市值，如果没有持仓则返回0
        """
        if not self.has_position(symbol):
            return 0.0

        shares = self.positions[symbol]
        if price is None:
            # 使用平均成本
            price = self.avg_costs[symbol]

        return shares * price

    def get_total_position_value(
        self, prices: Optional[Dict[str, float]]
    ) -> float:
        """
        获取总持仓市值

        Args:
            prices: 股票代码 -> 市场价格，如果为None则使用平均成本

        Returns:
            总持仓市值
        """
        total_value = 0.0

        for symbol in self.positions:
            if prices is not None and symbol in prices:
                # 使用市场价格
                total_value += self.positions[symbol] * prices[symbol]
            else:
                # 使用平均成本
                total_value += self.positions[symbol] * self.avg_costs[symbol]

        return total_value

    def get_cash_ratio(self) -> float:
        """
        获取现金占比

        Returns:
            现金占总资产的比例
        """
        if self.current_value == 0:
            return 1.0

        return self.cash / self.current_value

    def get_position_quantity(self, symbol: str) -> int:
        """
        获取持仓数量

        Args:
            symbol: 股票代码

        Returns:
            持仓数量，如果没有持仓则返回0
        """
        return self.positions.get(symbol, 0)

    def add_position(self, symbol: str, shares: int, price: float) -> None:
        """
        添加持仓（兼容OrderExecutor接口）

        Args:
            symbol: 股票代码
            shares: 买入数量
            price: 买入价格
        """
        self.buy(symbol, shares, price)

    def reduce_position(self, symbol: str, shares: int) -> None:
        """
        减少持仓（兼容OrderExecutor接口）

        注意：此方法不更新现金，因为卖出时已经在外部处理

        Args:
            symbol: 股票代码
            shares: 卖出数量
        """
        if symbol not in self.positions:
            raise ValueError(f"No position for {symbol}")

        if shares > self.positions[symbol]:
            raise ValueError(
                f"Insufficient shares: trying to sell {shares}, "
                f"but only have {self.positions[symbol]}"
            )

        # 更新持仓
        remaining_shares = self.positions[symbol] - shares
        if remaining_shares == 0:
            # 清仓，删除该股票
            del self.positions[symbol]
            del self.avg_costs[symbol]
        else:
            self.positions[symbol] = remaining_shares
            # 平均成本不变

        # 更新当前净值
        self._update_current_value()

    def get_return(self) -> float:
        """
        获取收益率

        Returns:
            收益率 = (当前净值 - 初始资金) / 初始资金
        """
        if self.initial_cash == 0:
            return 0.0

        return (self.current_value - self.initial_cash) / self.initial_cash

    def _update_current_value(self) -> None:
        """
        更新当前净值（内部方法）

        使用平均成本计算持仓价值
        """
        position_value = self.get_total_position_value(None)
        self.current_value = self.cash + position_value

    def __repr__(self) -> str:
        """
        字符串表示

        Returns:
            投资组合的字符串描述
        """
        return (
            f"Portfolio("
            f"cash={self.cash:.2f}, "
            f"positions={len(self.positions)}, "
            f"value={self.current_value:.2f}, "
            f"return={self.get_return():.2%}"
            f")"
        )
