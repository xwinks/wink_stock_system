"""
回测引擎模块

负责协调整个回测流程，包括数据加载、策略执行、订单处理等。
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional, Union, List
from pathlib import Path
from datetime import datetime

from stock_trading_system.core.portfolio import Portfolio
from stock_trading_system.core.executor import OrderExecutor
from stock_trading_system.core.base_strategy import BaseStrategy
from stock_trading_system.data.loader import DataLoader


class BacktestEngine:
    """
    回测引擎

    整合所有组件执行完整回测，包括：
    - 数据验证
    - 信号生成
    - 逐日回测
    - 结果生成
    - 止损止盈
    - 分批买入

    Attributes:
        strategy: 交易策略实例
        initial_cash: 初始资金
        commission_rate: 手续费率
        slippage_rate: 滑点率
        portfolio: 投资组合对象
        executor: 订单执行器
        stop_loss: 止损比例（可选）
        take_profit: 止盈比例（可选）
        position_size: 每次买入仓位比例（可选）
    """

    REQUIRED_COLUMNS = {'open', 'high', 'low', 'close', 'volume'}
    MIN_DATA_LENGTH = 5  # 最小数据长度要求

    def __init__(
        self,
        strategy: BaseStrategy,
        initial_cash: float = 100000.0,
        commission_rate: float = 0.0003,
        slippage_rate: float = 0.001,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
        position_size: Optional[float] = None
    ):
        """
        初始化回测引擎

        Args:
            strategy: 交易策略实例
            initial_cash: 初始资金，默认100000
            commission_rate: 手续费率，默认0.03%
            slippage_rate: 滑点率，默认0.1%
            stop_loss: 止损比例，例如0.05表示5%止损
            take_profit: 止盈比例，例如0.10表示10%止盈
            position_size: 每次买入仓位比例，例如0.3表示每次使用30%资金
        """
        self.strategy = strategy
        self.initial_cash = initial_cash
        self.commission_rate = commission_rate
        self.slippage_rate = slippage_rate
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.position_size = position_size

        # 初始化投资组合和执行器
        self.portfolio = Portfolio(initial_cash=initial_cash)
        self.executor = OrderExecutor(
            commission_rate=commission_rate,
            slippage_rate=slippage_rate
        )

        # 交易记录
        self.trades: List[Dict] = []

        # 记录每笔持仓的买入价格（用于止损止盈）
        self.position_entry_prices: Dict[str, float] = {}

    def run(
        self,
        data: Union[str, Path, pd.DataFrame],
        date_column: Optional[str] = None,
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None,
        symbol: Optional[str] = None
    ) -> Dict:
        """
        运行回测

        Args:
            data: 数据文件路径或DataFrame
            date_column: 日期列名
            start_date: 起始日期
            end_date: 结束日期
            symbol: 股票代码（用于交易记录）

        Returns:
            回测结果字典，包含：
            - initial_cash: 初始资金
            - final_value: 最终净值
            - total_return: 总收益率
            - total_trades: 总交易次数
            - equity_curve: 净值曲线
            - trades: 交易记录列表
            - max_drawdown: 最大回撤
            - sharpe_ratio: 夏普比率
        """
        # 重置状态
        self.reset()

        # 加载数据
        if isinstance(data, pd.DataFrame):
            # 直接使用DataFrame
            data_frame = data
        else:
            # 从文件加载
            loader = DataLoader(
                file_path=data,
                date_column=date_column,
                start_date=start_date,
                end_date=end_date
            )
            data_frame = loader.load()

        # 验证数据
        self._validate_data(data_frame)

        # 设置默认股票代码
        if symbol is None:
            symbol = 'STOCK'

        # 生成交易信号
        signals_data = self.strategy.generate_signals(data_frame)

        # 逐日回测
        for date, current_row in signals_data.iterrows():
            # 获取历史数据（到当前日期）
            current_data = signals_data.loc[:date]

            # 执行交易逻辑
            self._execute_trading(
                date=date,
                current_data=current_data,
                signal=current_row,
                symbol=symbol
            )

            # 更新投资组合价值
            current_price = current_row['close']
            self.portfolio.update_value({symbol: current_price})

            # 记录历史
            self.portfolio.track_history(date)

        # 生成结果
        results = self._generate_results(data)
        return results

    def _validate_data(self, data: pd.DataFrame) -> None:
        """
        验证数据

        Args:
            data: 数据DataFrame

        Raises:
            ValueError: 数据验证失败
        """
        # 检查数据不为空
        if len(data) == 0:
            raise ValueError("Data cannot be empty")

        # 检查数据长度
        if len(data) < self.MIN_DATA_LENGTH:
            raise ValueError(
                f"Insufficient data: {len(data)} rows, "
                f"minimum {self.MIN_DATA_LENGTH} rows required"
            )

        # 检查必需列
        missing_columns = self.REQUIRED_COLUMNS - set(data.columns)
        if missing_columns:
            raise ValueError(
                f"Required columns missing: {', '.join(missing_columns)}. "
                f"Required columns: {', '.join(sorted(self.REQUIRED_COLUMNS))}"
            )

        # 验证价格数据
        if not (data['open'] > 0).all():
            raise ValueError("Price data must be positive (open)")
        if not (data['high'] > 0).all():
            raise ValueError("Price data must be positive (high)")
        if not (data['low'] > 0).all():
            raise ValueError("Price data must be positive (low)")
        if not (data['close'] > 0).all():
            raise ValueError("Price data must be positive (close)")
        if not (data['volume'] >= 0).all():
            raise ValueError("Volume must be non-negative")

        # 验证价格关系
        if not (data['high'] >= data['low']).all():
            raise ValueError("High must be >= low")
        if not (data['close'] <= data['high']).all():
            raise ValueError("Close must be <= high")
        if not (data['close'] >= data['low']).all():
            raise ValueError("Close must be >= low")

    def _execute_trading(
        self,
        date: pd.Timestamp,
        current_data: pd.DataFrame,
        signal: pd.Series,
        symbol: str = 'STOCK'
    ) -> None:
        """
        执行交易逻辑

        Args:
            date: 当前日期
            current_data: 历史数据（到当前日期）
            signal: 当前交易信号
            symbol: 股票代码
        """
        signal_value = signal.get('signal', 0)

        # 买入信号
        if signal_value == 1:
            self._handle_buy_signal(date, current_data, signal, symbol)

        # 卖出信号
        elif signal_value == -1:
            self._handle_sell_signal(date, current_data, signal, symbol)

        # 检查止损止盈
        self._check_stop_loss_take_profit(date, signal, symbol)

    def _handle_buy_signal(
        self,
        date: pd.Timestamp,
        current_data: pd.DataFrame,
        signal: pd.Series,
        symbol: str
    ) -> None:
        """
        处理买入信号

        Args:
            date: 当前日期
            current_data: 历史数据
            signal: 当前信号
            symbol: 股票代码
        """
        # 如果已有持仓，不买入
        if self.portfolio.has_position(symbol):
            return

        # 获取当前价格
        current_price = float(signal['close'])

        # 计算买入数量
        quantity = self._calculate_buy_quantity(current_price, symbol)

        if quantity <= 0:
            return

        # 执行买入
        result = self.executor.execute(
            signal=pd.Series({
                'symbol': symbol,
                'action': 'buy',
                'price': current_price
            }),
            portfolio=self.portfolio,
            quantity=quantity
        )

        if result['success']:
            # 记录交易
            self.trades.append({
                'date': date,
                'symbol': symbol,
                'action': 'buy',
                'quantity': result['quantity'],
                'price': result['execution_price'],
                'commission': result['commission']
            })

            # 记录买入价格（用于止损止盈）
            self.position_entry_prices[symbol] = result['execution_price']

    def _handle_sell_signal(
        self,
        date: pd.Timestamp,
        current_data: pd.DataFrame,
        signal: pd.Series,
        symbol: str
    ) -> None:
        """
        处理卖出信号

        Args:
            date: 当前日期
            current_data: 历史数据
            signal: 当前信号
            symbol: 股票代码
        """
        # 如果没有持仓，不卖出
        if not self.portfolio.has_position(symbol):
            return

        # 获取当前价格
        current_price = float(signal['close'])

        # 获取持仓数量
        quantity = self.portfolio.get_position_quantity(symbol)

        if quantity <= 0:
            return

        # 执行卖出
        result = self.executor.execute(
            signal=pd.Series({
                'symbol': symbol,
                'action': 'sell',
                'price': current_price
            }),
            portfolio=self.portfolio,
            quantity=quantity
        )

        if result['success']:
            # 记录交易
            self.trades.append({
                'date': date,
                'symbol': symbol,
                'action': 'sell',
                'quantity': result['quantity'],
                'price': result['execution_price'],
                'commission': result['commission']
            })

            # 清除买入价格记录
            if symbol in self.position_entry_prices:
                del self.position_entry_prices[symbol]

    def _check_stop_loss_take_profit(
        self,
        date: pd.Timestamp,
        signal: pd.Series,
        symbol: str
    ) -> None:
        """
        检查止损止盈

        Args:
            date: 当前日期
            signal: 当前信号
            symbol: 股票代码
        """
        # 如果没有持仓或没有设置止损止盈，跳过
        if not self.portfolio.has_position(symbol):
            return

        if symbol not in self.position_entry_prices:
            return

        entry_price = self.position_entry_prices[symbol]
        current_price = float(signal['close'])

        # 计算盈亏比例
        pnl_ratio = (current_price - entry_price) / entry_price

        # 检查止损
        if self.stop_loss is not None and pnl_ratio <= -self.stop_loss:
            quantity = self.portfolio.get_position_quantity(symbol)
            if quantity > 0:
                result = self.executor.execute(
                    signal=pd.Series({
                        'symbol': symbol,
                        'action': 'sell',
                        'price': current_price
                    }),
                    portfolio=self.portfolio,
                    quantity=quantity
                )

                if result['success']:
                    self.trades.append({
                        'date': date,
                        'symbol': symbol,
                        'action': 'sell',
                        'quantity': result['quantity'],
                        'price': result['execution_price'],
                        'commission': result['commission'],
                        'reason': 'stop_loss'
                    })

                    if symbol in self.position_entry_prices:
                        del self.position_entry_prices[symbol]

        # 检查止盈
        elif self.take_profit is not None and pnl_ratio >= self.take_profit:
            quantity = self.portfolio.get_position_quantity(symbol)
            if quantity > 0:
                result = self.executor.execute(
                    signal=pd.Series({
                        'symbol': symbol,
                        'action': 'sell',
                        'price': current_price
                    }),
                    portfolio=self.portfolio,
                    quantity=quantity
                )

                if result['success']:
                    self.trades.append({
                        'date': date,
                        'symbol': symbol,
                        'action': 'sell',
                        'quantity': result['quantity'],
                        'price': result['execution_price'],
                        'commission': result['commission'],
                        'reason': 'take_profit'
                    })

                    if symbol in self.position_entry_prices:
                        del self.position_entry_prices[symbol]

    def _calculate_buy_quantity(self, price: float, symbol: str) -> int:
        """
        计算买入数量

        Args:
            price: 当前价格
            symbol: 股票代码

        Returns:
            买入数量
        """
        # 计算可用金额
        if self.position_size is not None:
            # 使用指定比例的资金
            available_cash = self.portfolio.current_value * self.position_size
        else:
            # 使用全部可用现金
            available_cash = self.portfolio.cash * 0.99  # 预留1%作为缓冲

        # 计算数量
        max_quantity = int(available_cash / price)

        return max(0, max_quantity)

    def _generate_results(self, data: pd.DataFrame) -> Dict:
        """
        生成回测结果

        Args:
            data: 原始数据

        Returns:
            结果字典
        """
        # 获取净值曲线
        equity_curve = self.portfolio.get_equity_curve()

        # 计算性能指标
        total_return = self.portfolio.get_return()
        max_drawdown = self._calculate_max_drawdown(equity_curve)
        sharpe_ratio = self._calculate_sharpe_ratio(equity_curve)

        # 构建结果
        results = {
            'initial_cash': self.initial_cash,
            'final_value': self.portfolio.current_value,
            'total_return': total_return,
            'total_trades': len(self.trades),
            'equity_curve': equity_curve,
            'trades': self.trades.copy(),
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe_ratio
        }

        return results

    def _calculate_max_drawdown(self, equity_curve: pd.Series) -> float:
        """
        计算最大回撤

        Args:
            equity_curve: 净值曲线

        Returns:
            最大回撤（负数表示）
        """
        if len(equity_curve) < 2:
            return 0.0

        # 计算累计最大值
        cumulative_max = equity_curve.cummax()

        # 计算回撤
        drawdown = (equity_curve - cumulative_max) / cumulative_max

        # 返回最大回撤
        return float(drawdown.min())

    def _calculate_sharpe_ratio(self, equity_curve: pd.Series) -> Optional[float]:
        """
        计算夏普比率

        Args:
            equity_curve: 净值曲线

        Returns:
            夏普比率，如果无法计算则返回None
        """
        if len(equity_curve) < 2:
            return None

        # 计算收益率
        returns = equity_curve.pct_change().dropna()

        if len(returns) == 0 or returns.std() == 0:
            return 0.0

        # 计算年化夏普比率（假设252个交易日）
        sharpe = (returns.mean() / returns.std()) * np.sqrt(252)

        return float(sharpe)

    def reset(self) -> None:
        """
        重置引擎状态

        用于多次运行回测时重置状态。
        """
        self.portfolio = Portfolio(initial_cash=self.initial_cash)
        self.executor = OrderExecutor(
            commission_rate=self.commission_rate,
            slippage_rate=self.slippage_rate
        )
        self.trades.clear()
        self.position_entry_prices.clear()

    def __repr__(self) -> str:
        """
        字符串表示

        Returns:
            引擎的字符串描述
        """
        return (
            f"BacktestEngine("
            f"strategy={self.strategy.name}, "
            f"initial_cash={self.initial_cash:.2f}, "
            f"commission_rate={self.commission_rate:.4f}, "
            f"slippage_rate={self.slippage_rate:.4f}"
            f")"
        )
