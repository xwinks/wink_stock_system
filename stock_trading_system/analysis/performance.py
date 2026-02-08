"""
性能分析模块

负责分析回测结果，计算各种性能指标，包括：
- 收益率指标（总收益率、年化收益率、CAGR）
- 风险指标（波动率、最大回撤、VaR、CVaR）
- 风险调整收益指标（夏普比率、卡尔玛比率、索提诺比率）
- 交易指标（胜率、盈亏比、平均盈利/亏损）
- 分布特征（偏度、峰度）
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from collections import deque


class PerformanceAnalyzer:
    """
    性能分析器

    计算策略的各种性能指标，用于评估策略表现。
    """

    def __init__(self):
        """初始化性能分析器"""
        pass

    def calculate_metrics(
        self,
        equity_curve: pd.Series,
        initial_capital: float,
        risk_free_rate: float = 0.0,
        benchmark_returns: Optional[pd.Series] = None
    ) -> Dict[str, float]:
        """
        计算所有性能指标

        参数:
            equity_curve: 净值曲线（时间序列）
            initial_capital: 初始资金
            risk_free_rate: 无风险利率（年化）
            benchmark_returns: 基准收益率序列（可选）

        返回:
            包含20+个性能指标的字典
        """
        if len(equity_curve) < 2:
            return self._empty_metrics()

        # 计算收益率序列
        returns = equity_curve.pct_change().fillna(0)

        # 基本收益指标
        total_return = self._calculate_total_return(equity_curve, initial_capital)
        annualized_return = self._calculate_annualized_return(
            returns, len(equity_curve)
        )
        cagr = self._calculate_cagr(
            equity_curve.iloc[0],
            equity_curve.iloc[-1],
            len(equity_curve)
        )

        # 风险指标
        volatility = self._calculate_volatility(returns, len(equity_curve))
        max_drawdown = self._calculate_max_drawdown(equity_curve)
        downside_risk = self._calculate_downside_risk(returns)

        # 风险调整收益指标
        sharpe_ratio = self._calculate_sharpe_ratio(
            returns, volatility, risk_free_rate, len(equity_curve)
        )
        sortino_ratio = self._calculate_sortino_ratio(
            returns, downside_risk, risk_free_rate, len(equity_curve)
        )
        calmar_ratio = self._calculate_calmar_ratio(cagr, max_drawdown)

        # 分布特征
        skewness = self._calculate_skewness(returns)
        kurtosis = self._calculate_kurtosis(returns)

        # 风险价值指标
        var_95 = self._calculate_var(returns, 0.95)
        cvar_95 = self._calculate_cvar(returns, 0.95)

        # 最好/最坏交易日
        best_day = returns.max()
        worst_day = returns.min()

        # 收益统计
        avg_daily_return = returns.mean()
        median_daily_return = returns.median()

        # 胜率（日级别）
        daily_win_rate = (returns > 0).sum() / len(returns)

        # 信息比率（如果提供基准）
        information_ratio = None
        if benchmark_returns is not None:
            information_ratio = self._calculate_information_ratio(
                returns, benchmark_returns
            )

        # 收益稳定性（月度收益标准差）
        monthly_returns = self._resample_returns(returns, 'M')
        return_stability = monthly_returns.std() if len(monthly_returns) > 1 else 0.0

        # 最大连续亏损天数
        max_consecutive_losses = self._calculate_max_consecutive_losses(returns)

        # 盈亏比（日级别）
        avg_win = returns[returns > 0].mean() if (returns > 0).any() else 0
        avg_loss = returns[returns < 0].mean() if (returns < 0).any() else 0
        profit_loss_ratio = abs(avg_win / avg_loss) if avg_loss != 0 else 0.0

        # Omega比率（阈值=0）
        omega_ratio = self._calculate_omega_ratio(returns, threshold=0.0)

        # 整合所有指标
        metrics = {
            # 收益指标
            'total_return': total_return,
            'annualized_return': annualized_return,
            'cagr': cagr,

            # 风险指标
            'volatility': volatility,
            'max_drawdown': max_drawdown,
            'downside_risk': downside_risk,

            # 风险调整收益指标
            'sharpe_ratio': sharpe_ratio,
            'sortino_ratio': sortino_ratio,
            'calmar_ratio': calmar_ratio,

            # 分布特征
            'skewness': skewness,
            'kurtosis': kurtosis,

            # 风险价值
            'var_95': var_95,
            'cvar_95': cvar_95,

            # 交易日统计
            'best_day': best_day,
            'worst_day': worst_day,
            'avg_daily_return': avg_daily_return,
            'median_daily_return': median_daily_return,

            # 其他指标
            'daily_win_rate': daily_win_rate,
            'return_stability': return_stability,
            'max_consecutive_losses': max_consecutive_losses,
            'profit_loss_ratio': profit_loss_ratio,
            'omega_ratio': omega_ratio,
        }

        # 添加信息比率（如果有）
        if information_ratio is not None:
            metrics['information_ratio'] = information_ratio

        return metrics

    def calculate_drawdowns(self, equity_curve: pd.Series) -> pd.Series:
        """
        计算回撤序列

        参数:
            equity_curve: 净值曲线

        返回:
            回撤序列（负数表示回撤）
        """
        if len(equity_curve) == 0:
            return pd.Series(dtype=float)

        # 计算累计最高净值
        cumulative_max = equity_curve.cummax()

        # 计算回撤
        drawdown = (equity_curve - cumulative_max) / cumulative_max

        return drawdown

    def calculate_trade_metrics(self, trades: List[Dict]) -> Dict[str, float]:
        """
        计算交易相关指标

        参数:
            trades: 交易记录列表，每个交易包含:
                - date: 交易日期
                - action: 'buy' 或 'sell'
                - price: 交易价格
                - quantity: 交易数量
                - commission: 手续费

        返回:
            交易指标字典
        """
        if not trades:
            return {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0.0,
                'profit_loss_ratio': 0.0,
                'avg_profit': 0.0,
                'avg_loss': 0.0,
                'avg_holding_days': 0.0,
                'total_profit': 0.0,
                'total_loss': 0.0,
                'largest_win': 0.0,
                'largest_loss': 0.0,
                'avg_trade_pnl': 0.0,
            }

        # 配对买卖交易（FIFO）
        paired_trades = self._pair_trades(trades)

        if not paired_trades:
            return {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0.0,
                'profit_loss_ratio': 0.0,
                'avg_profit': 0.0,
                'avg_loss': 0.0,
                'avg_holding_days': 0.0,
                'total_profit': 0.0,
                'total_loss': 0.0,
                'largest_win': 0.0,
                'largest_loss': 0.0,
                'avg_trade_pnl': 0.0,
            }

        # 计算每笔交易的盈亏
        pnls = []
        holding_days = []

        for trade in paired_trades:
            # 盈亏 = (卖出价 - 买入价) * 数量 - 手续费
            pnl = (trade['exit_price'] - trade['entry_price']) * trade['quantity']
            pnl -= trade['entry_commission'] + trade['exit_commission']
            pnls.append(pnl)

            # 持仓天数
            days = (trade['exit_date'] - trade['entry_date']).days
            holding_days.append(days)

        pnls = np.array(pnls)

        # 分类盈利和亏损交易
        winning_trades = pnls[pnls > 0]
        losing_trades = pnls[pnls < 0]

        total_trades = len(paired_trades)
        winning_count = len(winning_trades)
        losing_count = len(losing_trades)

        # 基本指标
        win_rate = winning_count / total_trades if total_trades > 0 else 0.0

        # 盈亏统计
        avg_profit = winning_trades.mean() if winning_count > 0 else 0.0
        avg_loss = losing_trades.mean() if losing_count > 0 else 0.0
        profit_loss_ratio = abs(avg_profit / avg_loss) if avg_loss != 0 else 0.0

        total_profit = winning_trades.sum() if winning_count > 0 else 0.0
        total_loss = losing_trades.sum() if losing_count > 0 else 0.0

        # 最大盈亏
        largest_win = winning_trades.max() if winning_count > 0 else 0.0
        largest_loss = losing_trades.min() if losing_count > 0 else 0.0

        # 平均持仓天数
        avg_holding_days = np.mean(holding_days) if holding_days else 0.0

        # 平均交易盈亏
        avg_trade_pnl = pnls.mean() if len(pnls) > 0 else 0.0

        return {
            'total_trades': total_trades,
            'winning_trades': winning_count,
            'losing_trades': losing_count,
            'win_rate': win_rate,
            'profit_loss_ratio': profit_loss_ratio,
            'avg_profit': avg_profit,
            'avg_loss': avg_loss,
            'avg_holding_days': avg_holding_days,
            'total_profit': total_profit,
            'total_loss': total_loss,
            'largest_win': largest_win,
            'largest_loss': largest_loss,
            'avg_trade_pnl': avg_trade_pnl,
        }

    def _pair_trades(self, trades: List[Dict]) -> List[Dict]:
        """
        配对买卖交易（FIFO）

        参数:
            trades: 交易记录列表

        返回:
            配对后的交易列表
        """
        # 使用队列存储买入交易
        buy_queue = deque()
        paired_trades = []

        for trade in trades:
            if trade['action'] == 'buy':
                # 添加买入队列
                buy_queue.append(trade)
            elif trade['action'] == 'sell':
                # 配对卖出交易
                if buy_queue:
                    buy_trade = buy_queue.popleft()
                    paired_trades.append({
                        'entry_date': buy_trade['date'],
                        'entry_price': buy_trade['price'],
                        'entry_commission': buy_trade.get('commission', 0),
                        'exit_date': trade['date'],
                        'exit_price': trade['price'],
                        'exit_commission': trade.get('commission', 0),
                        'quantity': trade['quantity'],
                    })

        return paired_trades

    def _calculate_total_return(
        self, equity_curve: pd.Series, initial_capital: float
    ) -> float:
        """计算总收益率"""
        if initial_capital == 0:
            return 0.0
        return (equity_curve.iloc[-1] - initial_capital) / initial_capital

    def _calculate_annualized_return(
        self, returns: pd.Series, num_periods: int
    ) -> float:
        """计算年化收益率"""
        if num_periods <= 1:
            return 0.0

        total_return = (1 + returns).prod() - 1
        # 假设252个交易日/年
        years = num_periods / 252
        if years == 0:
            return 0.0

        annualized_return = (1 + total_return) ** (1 / years) - 1
        return annualized_return

    def _calculate_cagr(
        self, start_value: float, end_value: float, num_periods: int
    ) -> float:
        """计算复合年化增长率(CAGR)"""
        if start_value <= 0 or num_periods <= 0:
            return 0.0

        years = num_periods / 252  # 假设252个交易日/年
        if years == 0:
            return 0.0

        cagr = (end_value / start_value) ** (1 / years) - 1
        return cagr

    def _calculate_volatility(
        self, returns: pd.Series, num_periods: int
    ) -> float:
        """计算年化波动率"""
        if len(returns) == 0:
            return 0.0

        # 年化波动率
        volatility = returns.std() * np.sqrt(252)
        return float(volatility)

    def _calculate_max_drawdown(self, equity_curve: pd.Series) -> float:
        """计算最大回撤"""
        if len(equity_curve) < 2:
            return 0.0

        # 计算累计最高净值
        cumulative_max = equity_curve.cummax()

        # 计算回撤
        drawdown = (equity_curve - cumulative_max) / cumulative_max

        # 返回最大回撤（负数）
        return float(drawdown.min())

    def _calculate_downside_risk(self, returns: pd.Series) -> float:
        """计算下行风险（只考虑负收益）"""
        negative_returns = returns[returns < 0]
        if len(negative_returns) == 0:
            return 0.0

        # 年化下行风险
        downside_risk = negative_returns.std() * np.sqrt(252)
        return float(downside_risk)

    def _calculate_sharpe_ratio(
        self, returns: pd.Series, volatility: float,
        risk_free_rate: float, num_periods: int
    ) -> Optional[float]:
        """计算夏普比率"""
        if volatility == 0:
            return 0.0

        # 年化收益率
        annualized_return = returns.mean() * 252

        # 年化无风险利率调整（假设提供的已经是年化）
        excess_return = annualized_return - risk_free_rate

        sharpe = excess_return / volatility
        return float(sharpe)

    def _calculate_sortino_ratio(
        self, returns: pd.Series, downside_risk: float,
        risk_free_rate: float, num_periods: int
    ) -> Optional[float]:
        """计算索提诺比率"""
        if downside_risk == 0:
            return 0.0

        # 年化收益率
        annualized_return = returns.mean() * 252

        # 超额收益
        excess_return = annualized_return - risk_free_rate

        sortino = excess_return / downside_risk
        return float(sortino)

    def _calculate_calmar_ratio(
        self, cagr: float, max_drawdown: float
    ) -> float:
        """计算卡尔玛比率"""
        if max_drawdown == 0:
            return 0.0

        # 使用max_drawdown的绝对值
        calmar = cagr / abs(max_drawdown)
        return float(calmar)

    def _calculate_skewness(self, returns: pd.Series) -> float:
        """计算收益率的偏度"""
        if len(returns) < 3:
            return 0.0
        return float(returns.skew())

    def _calculate_kurtosis(self, returns: pd.Series) -> float:
        """计算收益率的峰度"""
        if len(returns) < 4:
            return 0.0
        return float(returns.kurtosis())

    def _calculate_var(self, returns: pd.Series, confidence: float = 0.95) -> float:
        """计算风险价值(VaR)"""
        if len(returns) == 0:
            return 0.0
        var = np.percentile(returns, (1 - confidence) * 100)
        return float(var)

    def _calculate_cvar(self, returns: pd.Series, confidence: float = 0.95) -> float:
        """计算条件风险价值(CVaR)"""
        if len(returns) == 0:
            return 0.0

        var = self._calculate_var(returns, confidence)
        cvar = returns[returns <= var].mean()
        return float(cvar)

    def _calculate_information_ratio(
        self, returns: pd.Series, benchmark_returns: pd.Series
    ) -> float:
        """计算信息比率"""
        # 对齐索引
        aligned_returns, aligned_benchmark = returns.align(benchmark_returns, join='inner')

        if len(aligned_returns) == 0:
            return 0.0

        # 超额收益
        excess_returns = aligned_returns - aligned_benchmark

        # 跟踪误差（超额收益的标准差）
        tracking_error = excess_returns.std()
        if tracking_error == 0:
            return 0.0

        # 信息比率 = 年化超额收益 / 年化跟踪误差
        information_ratio = (excess_returns.mean() * 252) / (tracking_error * np.sqrt(252))
        return float(information_ratio)

    def _resample_returns(self, returns: pd.Series, freq: str = 'M') -> pd.Series:
        """重采样收益率"""
        if len(returns) == 0:
            return pd.Series(dtype=float)

        # 转换为累积收益，重采样，再计算收益率
        cumulative = (1 + returns).cumprod()
        resampled = cumulative.resample(freq).last()
        resampled_returns = resampled.pct_change().fillna(0)
        return resampled_returns

    def _calculate_max_consecutive_losses(self, returns: pd.Series) -> int:
        """计算最大连续亏损天数"""
        max_consecutive = 0
        current_consecutive = 0

        for ret in returns:
            if ret < 0:
                current_consecutive += 1
                max_consecutive = max(max_consecutive, current_consecutive)
            else:
                current_consecutive = 0

        return max_consecutive

    def _calculate_omega_ratio(
        self, returns: pd.Series, threshold: float = 0.0
    ) -> float:
        """计算Omega比率"""
        if len(returns) == 0:
            return 0.0

        # 计算超过和低于阈值的收益
        gains = (returns - threshold)
        gains_above = gains[gains > 0].sum()
        gains_below = -gains[gains < 0].sum()

        if gains_below == 0:
            return float('inf') if gains_above > 0 else 0.0

        omega = gains_above / gains_below
        return float(omega)

    def _empty_metrics(self) -> Dict[str, float]:
        """返回空的指标字典"""
        return {
            'total_return': 0.0,
            'annualized_return': 0.0,
            'cagr': 0.0,
            'volatility': 0.0,
            'max_drawdown': 0.0,
            'downside_risk': 0.0,
            'sharpe_ratio': 0.0,
            'sortino_ratio': 0.0,
            'calmar_ratio': 0.0,
            'skewness': 0.0,
            'kurtosis': 0.0,
            'var_95': 0.0,
            'cvar_95': 0.0,
            'best_day': 0.0,
            'worst_day': 0.0,
            'avg_daily_return': 0.0,
            'median_daily_return': 0.0,
            'daily_win_rate': 0.0,
            'return_stability': 0.0,
            'max_consecutive_losses': 0,
            'profit_loss_ratio': 0.0,
            'omega_ratio': 0.0,
        }
