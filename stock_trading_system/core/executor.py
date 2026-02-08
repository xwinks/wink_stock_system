"""
订单执行器模块

负责执行交易订单，处理成交逻辑、滑点和手续费计算。
"""

import time
from typing import Optional
import pandas as pd
from stock_trading_system.core.portfolio import Portfolio


class OrderExecutor:
    """
    订单执行器

    模拟真实交易环境下的订单执行，包括：
    - 滑点计算
    - 手续费计算
    - 订单执行
    - 投资组合状态更新
    """

    def __init__(
        self,
        commission_rate: float = 0.0003,
        min_commission: float = 5.0,
        slippage_rate: float = 0.001
    ):
        """
        初始化订单执行器

        Args:
            commission_rate: 手续费率（默认0.03%）
            min_commission: 最低手续费（默认5元）
            slippage_rate: 滑点率（默认0.1%）
        """
        self.commission_rate = commission_rate
        self.min_commission = min_commission
        self.slippage_rate = slippage_rate

    def calculate_slippage(
        self,
        price: float,
        side: str,
        slippage_rate: Optional[float] = None
    ) -> float:
        """
        计算滑点后的价格

        Args:
            price: 原始价格
            side: 交易方向 ('buy' 或 'sell')
            slippage_rate: 滑点率，如果不指定则使用默认值

        Returns:
            滑点后的价格

        Raises:
            ValueError: 当side不是'buy'或'sell'时
        """
        if slippage_rate is None:
            slippage_rate = self.slippage_rate

        if side == 'buy':
            # 买入时价格上涨（滑点不利）
            return price * (1 + slippage_rate)
        elif side == 'sell':
            # 卖出时价格下跌（滑点不利）
            return price * (1 - slippage_rate)
        else:
            raise ValueError(f"无效的交易方向: {side}，必须是'buy'或'sell'")

    def calculate_commission(self, price: float, quantity: int) -> float:
        """
        计算手续费

        Args:
            price: 成交价格
            quantity: 成交数量

        Returns:
            手续费金额
        """
        # 计算手续费
        commission = price * quantity * self.commission_rate

        # 应用最低手续费
        return max(commission, self.min_commission)

    def execute(
        self,
        signal: pd.Series,
        portfolio: Portfolio,
        quantity: Optional[int] = None
    ) -> dict:
        """
        执行交易订单

        Args:
            signal: 交易信号，包含symbol, price, action, confidence等信息
            portfolio: 投资组合对象
            quantity: 交易数量，如果不指定则根据信号自动计算

        Returns:
            执行结果字典，包含：
            - success: 是否成功
            - symbol: 股票代码
            - action: 交易方向
            - quantity: 成交数量
            - execution_price: 成交价格（含滑点）
            - commission: 手续费
            - timestamp: 执行时间戳
            - reason: 失败原因（如果失败）
        """
        timestamp = time.time()

        # 提取信号信息
        symbol = signal.get('symbol')
        action = signal.get('action')
        price = float(signal.get('price', 0))

        # 验证信号
        if not symbol or not action or price <= 0:
            return {
                'success': False,
                'symbol': symbol,
                'action': action,
                'quantity': 0,
                'execution_price': 0,
                'commission': 0,
                'timestamp': timestamp,
                'reason': 'invalid_signal'
            }

        # 执行买入
        if action == 'buy':
            return self._execute_buy(
                symbol=symbol,
                price=price,
                portfolio=portfolio,
                quantity=quantity,
                timestamp=timestamp
            )

        # 执行卖出
        elif action == 'sell':
            return self._execute_sell(
                symbol=symbol,
                price=price,
                portfolio=portfolio,
                quantity=quantity,
                timestamp=timestamp
            )

        # 无效的操作
        else:
            return {
                'success': False,
                'symbol': symbol,
                'action': action,
                'quantity': 0,
                'execution_price': 0,
                'commission': 0,
                'timestamp': timestamp,
                'reason': 'invalid_action'
            }

    def _execute_buy(
        self,
        symbol: str,
        price: float,
        portfolio: Portfolio,
        quantity: Optional[int],
        timestamp: float
    ) -> dict:
        """
        执行买入订单

        Args:
            symbol: 股票代码
            price: 价格
            portfolio: 投资组合
            quantity: 数量
            timestamp: 时间戳

        Returns:
            执行结果
        """
        # 计算滑点后的价格
        execution_price = self.calculate_slippage(price, 'buy')

        # 如果没有指定数量，计算可买入的最大数量
        if quantity is None:
            # 可用金额（扣除手续费后）
            available_cash = portfolio.cash * 0.99  # 预留1%作为缓冲
            max_quantity = int(available_cash / execution_price)
            quantity = max(0, max_quantity)

        # 验证数量
        if quantity <= 0:
            return {
                'success': False,
                'symbol': symbol,
                'action': 'buy',
                'quantity': 0,
                'execution_price': execution_price,
                'commission': 0,
                'timestamp': timestamp,
                'reason': 'invalid_quantity'
            }

        # 计算手续费
        commission = self.calculate_commission(execution_price, quantity)

        # 计算总成本
        total_cost = execution_price * quantity + commission

        # 检查资金是否充足
        if total_cost > portfolio.cash:
            return {
                'success': False,
                'symbol': symbol,
                'action': 'buy',
                'quantity': 0,
                'execution_price': execution_price,
                'commission': commission,
                'timestamp': timestamp,
                'reason': 'insufficient_funds'
            }

        # 扣除现金
        portfolio.cash -= total_cost

        # 直接添加持仓（不通过buy方法避免重复扣款）
        if symbol in portfolio.positions:
            # 已有持仓，计算新的平均成本
            old_shares = portfolio.positions[symbol]
            old_cost = portfolio.avg_costs[symbol]
            total_shares = old_shares + quantity
            new_avg_cost = (old_shares * old_cost + quantity * execution_price) / total_shares

            portfolio.positions[symbol] = total_shares
            portfolio.avg_costs[symbol] = new_avg_cost
        else:
            # 新建持仓
            portfolio.positions[symbol] = quantity
            portfolio.avg_costs[symbol] = execution_price

        # 更新当前净值
        portfolio._update_current_value()

        return {
            'success': True,
            'symbol': symbol,
            'action': 'buy',
            'quantity': quantity,
            'execution_price': execution_price,
            'commission': commission,
            'timestamp': timestamp
        }

    def _execute_sell(
        self,
        symbol: str,
        price: float,
        portfolio: Portfolio,
        quantity: Optional[int],
        timestamp: float
    ) -> dict:
        """
        执行卖出订单

        Args:
            symbol: 股票代码
            price: 价格
            portfolio: 投资组合
            quantity: 数量
            timestamp: 时间戳

        Returns:
            执行结果
        """
        # 检查持仓是否存在
        current_quantity = portfolio.get_position_quantity(symbol)
        if current_quantity == 0:
            return {
                'success': False,
                'symbol': symbol,
                'action': 'sell',
                'quantity': 0,
                'execution_price': 0,
                'commission': 0,
                'timestamp': timestamp,
                'reason': 'no_position'
            }

        # 如果没有指定数量，卖出全部持仓
        if quantity is None:
            quantity = current_quantity

        # 验证数量
        if quantity <= 0:
            return {
                'success': False,
                'symbol': symbol,
                'action': 'sell',
                'quantity': 0,
                'execution_price': 0,
                'commission': 0,
                'timestamp': timestamp,
                'reason': 'invalid_quantity'
            }

        # 检查持仓是否充足
        if quantity > current_quantity:
            return {
                'success': False,
                'symbol': symbol,
                'action': 'sell',
                'quantity': 0,
                'execution_price': 0,
                'commission': 0,
                'timestamp': timestamp,
                'reason': 'insufficient_position'
            }

        # 计算滑点后的价格
        execution_price = self.calculate_slippage(price, 'sell')

        # 计算手续费
        commission = self.calculate_commission(execution_price, quantity)

        # 计算总收入
        total_income = execution_price * quantity - commission

        # 增加现金
        portfolio.cash += total_income

        # 减少持仓
        portfolio.reduce_position(symbol, quantity)

        return {
            'success': True,
            'symbol': symbol,
            'action': 'sell',
            'quantity': quantity,
            'execution_price': execution_price,
            'commission': commission,
            'timestamp': timestamp
        }
