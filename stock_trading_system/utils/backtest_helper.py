"""
回测辅助工具模块

提供回测结果分析和可视化的辅助功能。
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime


class BacktestAnalyzer:
    """
    回测结果分析器

    提供回测结果的深度分析功能。

    Attributes:
        results: 回测结果字典
        trades: 交易记录列表
        equity_curve: 净值曲线

    Example:
        >>> analyzer = BacktestAnalyzer(backtest_results)
        >>> print(analyzer.summary())
        >>> analyzer.plot_equity_curve()
    """

    def __init__(self, results: Dict):
        """
        初始化分析器

        Args:
            results: BacktestEngine.run()返回的结果字典
        """
        self.results = results
        self.trades = results.get('trades', [])
        self.equity_curve = results.get('equity_curve', pd.Series())

    def summary(self) -> Dict:
        """
        生成回测摘要

        Returns:
            包含关键指标的字典
        """
        return {
            'initial_cash': self.results.get('initial_cash', 0),
            'final_value': self.results.get('final_value', 0),
            'total_return': self.results.get('total_return', 0),
            'total_trades': len(self.trades),
            'max_drawdown': self.results.get('max_drawdown', 0),
            'sharpe_ratio': self.results.get('sharpe_ratio', 0),
            'win_rate': self._calculate_win_rate(),
            'avg_return_per_trade': self._calculate_avg_return_per_trade(),
            'profit_factor': self._calculate_profit_factor(),
            'avg_hold_period': self._calculate_avg_hold_period()
        }

    def _calculate_win_rate(self) -> float:
        """计算胜率"""
        if not self.trades:
            return 0.0

        # 配对买卖交易
        buy_trades = [t for t in self.trades if t['action'] == 'buy']
        sell_trades = [t for t in self.trades if t['action'] == 'sell']

        if not buy_trades or not sell_trades:
            return 0.0

        # 计算每笔交易的盈亏
        winning_trades = 0
        total_completed = 0

        for buy in buy_trades:
            symbol = buy['symbol']
            buy_price = buy['price']

            # 找到对应的卖出交易
            for sell in sell_trades:
                if sell['symbol'] == symbol and sell['date'] > buy['date']:
                    sell_price = sell['price']
                    if sell_price > buy_price:
                        winning_trades += 1
                    total_completed += 1
                    break

        return winning_trades / total_completed if total_completed > 0 else 0.0

    def _calculate_avg_return_per_trade(self) -> float:
        """计算平均每笔交易收益率"""
        if not self.trades:
            return 0.0

        buy_trades = [t for t in self.trades if t['action'] == 'buy']
        sell_trades = [t for t in self.trades if t['action'] == 'sell']

        if not buy_trades or not sell_trades:
            return 0.0

        returns = []

        for buy in buy_trades:
            symbol = buy['symbol']
            buy_price = buy['price']

            for sell in sell_trades:
                if sell['symbol'] == symbol and sell['date'] > buy['date']:
                    sell_price = sell['price']
                    ret = (sell_price - buy_price) / buy_price
                    returns.append(ret)
                    break

        return np.mean(returns) if returns else 0.0

    def _calculate_profit_factor(self) -> float:
        """计算盈亏比（总盈利/总亏损）"""
        if not self.trades:
            return 0.0

        buy_trades = [t for t in self.trades if t['action'] == 'buy']
        sell_trades = [t for t in self.trades if t['action'] == 'sell']

        if not buy_trades or not sell_trades:
            return 0.0

        gross_profit = 0.0
        gross_loss = 0.0

        for buy in buy_trades:
            symbol = buy['symbol']
            buy_price = buy['price']
            quantity = buy['quantity']

            for sell in sell_trades:
                if sell['symbol'] == symbol and sell['date'] > buy['date']:
                    sell_price = sell['price']
                    pnl = (sell_price - buy_price) * quantity

                    if pnl > 0:
                        gross_profit += pnl
                    else:
                        gross_loss += abs(pnl)
                    break

        return gross_profit / gross_loss if gross_loss > 0 else 0.0

    def _calculate_avg_hold_period(self) -> float:
        """计算平均持仓天数"""
        if not self.trades:
            return 0.0

        buy_trades = [t for t in self.trades if t['action'] == 'buy']
        sell_trades = [t for t in self.trades if t['action'] == 'sell']

        if not buy_trades or not sell_trades:
            return 0.0

        hold_periods = []

        for buy in buy_trades:
            symbol = buy['symbol']
            buy_date = buy['date']

            for sell in sell_trades:
                if sell['symbol'] == symbol and sell['date'] > buy_date:
                    sell_date = sell['date']
                    if isinstance(buy_date, str):
                        buy_date = pd.Timestamp(buy_date)
                    if isinstance(sell_date, str):
                        sell_date = pd.Timestamp(sell_date)

                    hold_days = (sell_date - buy_date).days
                    hold_periods.append(hold_days)
                    break

        return np.mean(hold_periods) if hold_periods else 0.0

    def get_trade_details(self) -> pd.DataFrame:
        """
        获取交易详情

        Returns:
            交易详情DataFrame
        """
        if not self.trades:
            return pd.DataFrame()

        return pd.DataFrame(self.trades)

    def analyze_drawdowns(self) -> pd.DataFrame:
        """
        分析回撤详情

        Returns:
            回撤详情DataFrame，包含所有显著回折
        """
        if len(self.equity_curve) < 2:
            return pd.DataFrame()

        # 计算回撤
        cumulative_max = self.equity_curve.cummax()
        drawdown = (self.equity_curve - cumulative_max) / cumulative_max

        # 找到所有回撤区间
        in_drawdown = False
        drawdowns = []
        start_idx = None

        for i, dd in enumerate(drawdown):
            if dd < 0 and not in_drawdown:
                in_drawdown = True
                start_idx = i
            elif dd >= 0 and in_drawdown:
                in_drawdown = False
                # 回撤结束
                end_idx = i - 1
                max_dd = drawdown[start_idx:end_idx+1].min()
                drawdowns.append({
                    'start_date': self.equity_curve.index[start_idx],
                    'end_date': self.equity_curve.index[end_idx],
                    'duration_days': (self.equity_curve.index[end_idx] - self.equity_curve.index[start_idx]).days,
                    'max_drawdown': max_dd
                })

        return pd.DataFrame(drawdowns)

    def get_monthly_returns(self) -> pd.Series:
        """
        获取月度收益率

        Returns:
            月度收益率序列
        """
        if len(self.equity_curve) < 2:
            return pd.Series(dtype=float)

        # 计算每日收益率
        daily_returns = self.equity_curve.pct_change().fillna(0)

        # 按月聚合
        monthly_returns = daily_returns.resample('M').apply(
            lambda x: (1 + x).prod() - 1
        )

        return monthly_returns

    def get_rolling_metrics(self, window: int = 20) -> pd.DataFrame:
        """
        获取滚动指标

        Args:
            window: 滚动窗口期

        Returns:
            滚动指标DataFrame
        """
        if len(self.equity_curve) < window:
            return pd.DataFrame()

        daily_returns = self.equity_curve.pct_change().fillna(0)

        metrics = pd.DataFrame({
            'rolling_return': daily_returns.rolling(window).sum(),
            'rolling_volatility': daily_returns.rolling(window).std(),
            'rolling_sharpe': daily_returns.rolling(window).mean() / daily_returns.rolling(window).std()
        }, index=self.equity_curve.index)

        return metrics

    def compare_to_benchmark(
        self,
        benchmark_prices: pd.Series,
        benchmark_name: str = 'Benchmark'
    ) -> Dict:
        """
        与基准对比

        Args:
            benchmark_prices: 基准价格序列
            benchmark_name: 基准名称

        Returns:
            对比结果字典
        """
        # 计算基准收益率
        benchmark_returns = benchmark_prices.pct_change().fillna(0)

        # 计算策略收益率
        strategy_returns = self.equity_curve.pct_change().fillna(0)

        # 对齐日期
        common_index = strategy_returns.index.intersection(benchmark_returns.index)
        strategy_returns = strategy_returns.loc[common_index]
        benchmark_returns = benchmark_returns.loc[common_index]

        # 计算超额收益
        excess_returns = strategy_returns - benchmark_returns

        # 计算追踪误差
        tracking_error = excess_returns.std() * np.sqrt(252)

        # 计算信息比率
        information_ratio = excess_returns.mean() / excess_returns.std() * np.sqrt(252)

        # 计算基准的最终收益
        benchmark_total_return = (benchmark_prices.iloc[-1] / benchmark_prices.iloc[0]) - 1

        return {
            'benchmark_name': benchmark_name,
            'benchmark_return': benchmark_total_return,
            'strategy_return': self.results.get('total_return', 0),
            'excess_return': self.results.get('total_return', 0) - benchmark_total_return,
            'tracking_error': tracking_error,
            'information_ratio': information_ratio,
            'correlation': strategy_returns.corr(benchmark_returns)
        }

    def print_summary(self):
        """打印回测摘要"""
        summary = self.summary()

        print("\n" + "="*60)
        print("回测结果摘要")
        print("="*60)
        print(f"初始资金: ¥{summary['initial_cash']:,.2f}")
        print(f"最终净值: ¥{summary['final_value']:,.2f}")
        print(f"总收益率: {summary['total_return']:.2%}")
        print(f"最大回撤: {summary['max_drawdown']:.2%}")
        print(f"夏普比率: {summary['sharpe_ratio']:.2f}")
        print(f"总交易次数: {summary['total_trades']}")
        print(f"胜率: {summary['win_rate']:.2%}")
        print(f"平均每笔收益率: {summary['avg_return_per_trade']:.2%}")
        print(f"盈亏比: {summary['profit_factor']:.2f}")
        print(f"平均持仓天数: {summary['avg_hold_period']:.1f}天")
        print("="*60 + "\n")


def calculate_rolling_beta(
    strategy_returns: pd.Series,
    benchmark_returns: pd.Series,
    window: int = 60
) -> pd.Series:
    """
    计算滚动Beta

    Args:
        strategy_returns: 策略收益率序列
        benchmark_returns: 基准收益率序列
        window: 滚动窗口期

    Returns:
        滚动Beta序列
    """
    # 对齐数据
    common_index = strategy_returns.index.intersection(benchmark_returns.index)
    strategy_aligned = strategy_returns.loc[common_index]
    benchmark_aligned = benchmark_returns.loc[common_index]

    # 计算协方差和方差
    rolling_cov = strategy_aligned.rolling(window).cov(benchmark_aligned)
    rolling_var = benchmark_aligned.rolling(window).var()

    # 计算Beta
    beta = rolling_cov / rolling_var

    return beta


def calculate_information_ratio(
    strategy_returns: pd.Series,
    benchmark_returns: pd.Series,
    annualize: bool = True
) -> float:
    """
    计算信息比率

    Args:
        strategy_returns: 策略收益率序列
        benchmark_returns: 基准收益率序列
        annualize: 是否年化

    Returns:
        信息比率
    """
    # 对齐数据
    common_index = strategy_returns.index.intersection(benchmark_returns.index)
    strategy_aligned = strategy_returns.loc[common_index]
    benchmark_aligned = benchmark_returns.loc[common_index]

    # 计算超额收益
    excess_returns = strategy_aligned - benchmark_aligned

    # 计算信息比率
    if excess_returns.std() == 0:
        return 0.0

    ir = excess_returns.mean() / excess_returns.std()

    if annualize:
        ir *= np.sqrt(252)

    return ir
