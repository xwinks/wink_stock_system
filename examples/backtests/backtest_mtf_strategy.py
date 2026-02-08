"""
多周期策略回测脚本

从2021年至今回测多周期交易策略的效果
"""

import sys
sys.path.insert(0, '/Users/wink/Desktop/my_ai_agent/stock_trading_system')

from stock_trading_system.strategies import get_strategy
from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType
from stock_trading_system.data.resampler import KLineResampler
import pandas as pd
import numpy as np
from datetime import datetime
import logging

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MTFBacktester:
    """多周期策略回测器"""

    def __init__(self, initial_cash=100000.0, commission_rate=0.0003):
        """
        初始化回测器

        Args:
            initial_cash: 初始资金
            commission_rate: 手续费率
        """
        self.initial_cash = initial_cash
        self.commission_rate = commission_rate

        # 账户状态
        self.cash = initial_cash
        self.position = 0  # 持仓数量（正数为多头，负数为空头）
        self.position_entry_price = None  # 持仓成本价
        self.stop_loss_price = None  # 止损价
        self.take_profit_price = None  # 止盈价

        # 交易记录
        self.trades = []
        self.equity_curve = []

    def backtest(
        self,
        strategy_name,
        symbol,
        start_date='2021-01-01',
        end_date='2025-01-31'
    ):
        """
        运行回测

        Args:
            strategy_name: 策略名称
            symbol: 股票代码
            start_date: 起始日期
            end_date: 结束日期
        """
        logger.info(f"{'='*60}")
        logger.info(f"多周期策略回测")
        logger.info(f"{'='*60}")
        logger.info(f"策略: {strategy_name}")
        logger.info(f"股票: {symbol}")
        logger.info(f"期间: {start_date} 至 {end_date}")
        logger.info(f"初始资金: {self.initial_cash:,.2f} 元")
        logger.info(f"{'='*60}\n")

        # 1. 获取策略实例
        strategy = get_strategy(strategy_name)
        logger.info(f"策略参数: {strategy.params}\n")

        # 2. 加载数据
        dm = DataManager()

        logger.info("加载数据...")
        # 加载5分钟数据
        minute_data = dm.get_minute_data(
            symbol, MarketType.A_SHARE,
            start_date=start_date,
            end_date=end_date,
            period='5min'
        )
        logger.info(f"  5分钟数据: {len(minute_data):,} 条")

        if len(minute_data) == 0:
            logger.error("没有可用的数据！")
            return None

        # 重采样到日线和4小时线
        resampler = KLineResampler(minute_data)
        daily_data = resampler.resample('1D')
        fourh_data = resampler.resample('4h')

        logger.info(f"  日线数据: {len(daily_data):,} 条")
        logger.info(f"  4小时数据: {len(fourh_data):,} 条\n")

        # 3. 设置多周期数据
        strategy.set_multi_timeframe_data(
            large_df=daily_data,
            medium_df=fourh_data,
            small_df=minute_data
        )

        # 4. 生成信号
        logger.info("生成多周期信号...")
        signals = strategy.generate_multi_timeframe_signals()
        small_signals = signals['small']

        logger.info(f"大周期趋势过滤信号: {(signals['large']['trend_filter'] != 0).sum()} 个")
        logger.info(f"中周期入场确认信号: {(signals['medium']['entry_signal'] != 0).sum()} 个")
        logger.info(f"小周期执行信号: {(small_signals['execution_signal'] != 0).sum()} 个\n")

        # 5. 逐根K线执行交易
        logger.info("开始回测...")

        for i, (idx, row) in enumerate(small_signals.iterrows()):
            # 记录当前净值
            current_price = row['close']
            if self.position != 0:
                # 有持仓
                unrealized_pnl = self.position * (current_price - self.position_entry_price)
                current_equity = self.cash + self.position * current_price
            else:
                # 无持仓
                unrealized_pnl = 0
                current_equity = self.cash

            self.equity_curve.append({
                'datetime': idx,
                'price': current_price,
                'position': self.position,
                'cash': self.cash,
                'equity': current_equity,
                'unrealized_pnl': unrealized_pnl
            })

            # 检查止损止盈
            if self.position != 0:
                if self._check_stop_loss(row, idx):
                    continue
                if self._check_take_profit(row, idx):
                    continue

            # 执行交易信号
            execution_signal = row.get('execution_signal', 0)

            if execution_signal == 1 and self.position <= 0:
                # 做多信号
                self._execute_long(row, idx)
            elif execution_signal == -1 and self.position >= 0:
                # 做空信号
                self._execute_short(row, idx)

        # 6. 计算最终结果
        results = self._calculate_results(small_signals, strategy_name)

        return results

    def _execute_long(self, row, idx):
        """执行做多"""
        entry_price = row.get('entry_price', row['close'])
        stop_loss = row.get('stop_loss')
        take_profit = row.get('take_profit')
        position_size = row.get('position_size', 0.1)

        # 如果有空头持仓，先平仓
        if self.position < 0:
            self._close_short_position(row['close'], idx, reason="信号反转")

        # 计算买入数量
        available_cash = self.cash * position_size
        shares = int(available_cash / entry_price / 100) * 100  # 整手买入

        if shares <= 0:
            return

        # 计算手续费
        commission = shares * entry_price * self.commission_rate

        # 更新账户
        self.cash -= (shares * entry_price + commission)
        self.position = shares
        self.position_entry_price = entry_price
        self.stop_loss_price = stop_loss
        self.take_profit_price = take_profit

        # 记录交易
        self.trades.append({
            'datetime': idx,
            'action': 'BUY',
            'price': entry_price,
            'shares': shares,
            'commission': commission,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'reason': '信号'
        })

    def _execute_short(self, row, idx):
        """执行做空（简化为平多仓）"""
        # 简化处理：做空信号作为平多仓信号
        if self.position > 0:
            self._close_long_position(row['close'], idx, reason="做空信号")

    def _close_long_position(self, price, idx, reason):
        """平多头仓位"""
        if self.position <= 0:
            return

        # 计算手续费
        commission = self.position * price * self.commission_rate

        # 计算盈亏
        pnl = self.position * (price - self.position_entry_price)
        pnl_pct = (price - self.position_entry_price) / self.position_entry_price

        # 更新账户
        self.cash += (self.position * price - commission)

        # 记录交易
        self.trades.append({
            'datetime': idx,
            'action': 'SELL',
            'price': price,
            'shares': self.position,
            'commission': commission,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'reason': reason
        })

        logger.info(f"{idx.strftime('%Y-%m-%d %H:%M')} - {reason}平多: "
                   f"{self.position}股 @ {price:.2f}, "
                   f"盈亏: {pnl:.2f} ({pnl_pct*100:.2f}%)")

        # 清空持仓
        self.position = 0
        self.position_entry_price = None
        self.stop_loss_price = None
        self.take_profit_price = None

    def _close_short_position(self, price, idx, reason):
        """平空头仓位"""
        # 暂不实现真正的做空
        pass

    def _check_stop_loss(self, row, idx):
        """检查止损"""
        if self.stop_loss_price is None or self.position <= 0:
            return False

        if row['low'] <= self.stop_loss_price:
            # 触发止损
            self._close_long_position(self.stop_loss_price, idx, reason="止损")
            return True

        return False

    def _check_take_profit(self, row, idx):
        """检查止盈"""
        if self.take_profit_price is None or self.position <= 0:
            return False

        if row['high'] >= self.take_profit_price:
            # 触发止盈
            self._close_long_position(self.take_profit_price, idx, reason="止盈")
            return True

        return False

    def _calculate_results(self, signals, strategy_name):
        """计算回测结果"""
        # 如果还有持仓，按最后价格平仓
        if self.position > 0:
            last_price = signals.iloc[-1]['close']
            last_idx = signals.index[-1]
            self._close_long_position(last_price, last_idx, reason="回测结束")

        # 转换为DataFrame
        equity_df = pd.DataFrame(self.equity_curve)
        trades_df = pd.DataFrame(self.trades)

        # 计算统计指标
        final_equity = self.cash
        total_return = (final_equity - self.initial_cash) / self.initial_cash

        # 计算最大回撤
        equity_df['max_equity'] = equity_df['equity'].cummax()
        equity_df['drawdown'] = (equity_df['equity'] - equity_df['max_equity']) / equity_df['max_equity']
        max_drawdown = equity_df['drawdown'].min()

        # 交易统计
        winning_trades = trades_df[trades_df['pnl'] > 0] if len(trades_df) > 0 else pd.DataFrame()
        losing_trades = trades_df[trades_df['pnl'] < 0] if len(trades_df) > 0 else pd.DataFrame()

        win_rate = len(winning_trades) / len(trades_df) if len(trades_df) > 0 else 0
        avg_win = winning_trades['pnl'].mean() if len(winning_trades) > 0 else 0
        avg_loss = losing_trades['pnl'].mean() if len(losing_trades) > 0 else 0

        # 计算夏普比率（简化版，无风险利率设为0）
        equity_df['returns'] = equity_df['equity'].pct_change()
        sharpe_ratio = np.sqrt(252) * equity_df['returns'].mean() / equity_df['returns'].std() if equity_df['returns'].std() > 0 else 0

        # 盈亏比
        profit_loss_ratio = abs(avg_win / avg_loss) if avg_loss != 0 else 0

        results = {
            'strategy': strategy_name,
            'initial_cash': self.initial_cash,
            'final_equity': final_equity,
            'total_return': total_return,
            'total_return_pct': total_return * 100,
            'max_drawdown': max_drawdown * 100,
            'max_drawdown_abs': max_drawdown,
            'total_trades': len(trades_df),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': win_rate * 100,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_loss_ratio': profit_loss_ratio,
            'sharpe_ratio': sharpe_ratio,
            'equity_curve': equity_df,
            'trades': trades_df
        }

        return results

    def print_results(self, results):
        """打印回测结果"""
        logger.info(f"\n{'='*60}")
        logger.info(f"回测结果")
        logger.info(f"{'='*60}\n")

        logger.info(f"初始资金: {results['initial_cash']:,.2f} 元")
        logger.info(f"最终资金: {results['final_equity']:,.2f} 元")
        logger.info(f"总收益率: {results['total_return_pct']:+.2f}%")
        logger.info(f"最大回撤: {results['max_drawdown']:.2f}%")
        logger.info(f"夏普比率: {results['sharpe_ratio']:.2f}")
        logger.info(f"\n交易统计:")
        logger.info(f"  总交易次数: {results['total_trades']}")
        logger.info(f"  盈利次数: {results['winning_trades']}")
        logger.info(f"  亏损次数: {results['losing_trades']}")
        logger.info(f"  胜率: {results['win_rate']:.2f}%")
        logger.info(f"  平均盈利: {results['avg_win']:,.2f} 元")
        logger.info(f"  平均亏损: {results['avg_loss']:,.2f} 元")
        logger.info(f"  盈亏比: {results['profit_loss_ratio']:.2f}")

        if results['total_trades'] > 0:
            logger.info(f"\n最近5笔交易:")
            recent_trades = results['trades'].tail(5)
            for _, trade in recent_trades.iterrows():
                if trade['action'] == 'SELL':
                    logger.info(f"  {trade['datetime'].strftime('%Y-%m-%d %H:%M')} - "
                               f"平仓: {trade['pnl']*100:+,.2f} 元 "
                               f"({trade['pnl_pct']:+.2f}%) - {trade['reason']}")

        logger.info(f"\n{'='*60}\n")


def run_backtest_for_strategy(strategy_name, symbol='000001'):
    """为指定策略运行回测"""
    backtester = MTFBacktester(
        initial_cash=100000.0,
        commission_rate=0.0003  # 万三手续费
    )

    results = backtester.backtest(
        strategy_name=strategy_name,
        symbol=symbol,
        start_date='2021-01-01',
        end_date='2025-01-31'
    )

    if results:
        backtester.print_results(results)
        return results

    return None


if __name__ == '__main__':
    # 测试多个策略
    strategies_to_test = [
        'mtf_pullback',      # 回调入场
        'mtf_resonance',     # 多指标共振
        'mtf_conservative',  # 保守型
    ]

    symbol = '000001'  # 平安银行

    all_results = {}

    for strategy in strategies_to_test:
        try:
            results = run_backtest_for_strategy(strategy, symbol)
            all_results[strategy] = results
        except Exception as e:
            logger.error(f"策略 {strategy} 回测失败: {e}")
            import traceback
            traceback.print_exc()

    # 对比总结
    logger.info(f"\n{'='*60}")
    logger.info(f"策略对比总结")
    logger.info(f"{'='*60}\n")

    for strategy, results in all_results.items():
        if results:
            logger.info(f"{strategy}:")
            logger.info(f"  收益率: {results['total_return_pct']:+.2f}%")
            logger.info(f"  最大回撤: {results['max_drawdown']:.2f}%")
            logger.info(f"  夏普比率: {results['sharpe_ratio']:.2f}")
            logger.info(f"  交易次数: {results['total_trades']}")
            logger.info(f"  胜率: {results['win_rate']:.2f}%")
            logger.info("")
