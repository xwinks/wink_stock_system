"""
支持做多做空的多周期回测系统

适用于A股（仅做多）、港股（双向）、美股（双向）
"""

import sys
sys.path.insert(0, '/Users/wink/Desktop/my_ai_agent/stock_trading_system')

from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType
from stock_trading_system.data.resampler import KLineResampler
import pandas as pd
import numpy as np
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DualDirectionMTFBacktester:
    """
    支持双向交易的多周期回测器

    Features:
    - 支持做多和做空
    - 自动止损止盈
    - 保证金管理
    - 适用于港股、美股
    """

    def __init__(
        self,
        initial_cash=100000.0,
        commission_rate=0.0003,
        allow_short=True,  # 是否允许做空
        margin_rate=1.0    # 保证金率（1.0=100%，2.0=50%保证金）
    ):
        """
        初始化回测器

        Args:
            initial_cash: 初始资金
            commission_rate: 手续费率
            allow_short: 是否允许做空
            margin_rate: 保证金率（做空时需要的保证金比例）
        """
        self.initial_cash = initial_cash
        self.commission_rate = commission_rate
        self.allow_short = allow_short
        self.margin_rate = margin_rate

        # 账户状态
        self.cash = initial_cash  # 可用现金
        self.long_position = 0    # 多头持仓数量
        self.short_position = 0    # 空头持仓数量

        self.long_entry_price = None  # 多头开仓价
        self.short_entry_price = None # 空头开仓价

        self.long_stop_loss = None    # 多头止损价
        self.long_take_profit = None  # 多头止盈价
        self.short_stop_loss = None   # 空头止损价
        self.short_take_profit = None # 空头止盈价

        # 交易记录
        self.trades = []
        self.equity_curve = []

    def backtest(
        self,
        symbol='000001',
        start_date='2021-01-01',
        end_date='2025-01-31',
        market_type='a_stock'
    ):
        """运行双向回测"""

        # 转换market_type
        if market_type == 'hk_stock':
            symbol = f"{symbol}.HK"
            self.allow_short = True
            logger.info("港股市场，启用双向交易")
        elif market_type == 'us_stock':
            self.allow_short = True
            logger.info("美股市场，启用双向交易")
        else:
            logger.info("A股市场，仅做多")

        logger.info(f"{'='*60}")
        logger.info(f"双向交易多周期回测")
        logger.info(f"{'='*60}")
        logger.info(f"股票: {symbol}")
        logger.info(f"期间: {start_date} 至 {end_date}")
        logger.info(f"初始资金: {self.initial_cash:,.2f} 元")
        logger.info(f"允许做空: {'是' if self.allow_short else '否'}")
        logger.info(f"{'='*60}\n")

        # 1. 加载数据
        dm = DataManager()

        if market_type == 'a_stock':
            market = MarketType.A_SHARE
        elif market_type == 'hk_stock':
            market = MarketType.HK_STOCK
        elif market_type == 'us_stock':
            market = MarketType.US_STOCK
        else:
            market = MarketType.A_SHARE

        try:
            minute_data = dm.get_minute_data(symbol, market, start_date, end_date, '5min')
        except Exception as e:
            logger.error(f"加载数据失败: {e}")
            return None

        logger.info(f"5分钟数据: {len(minute_data):,} 条")

        if len(minute_data) == 0:
            logger.error("没有可用数据")
            return None

        resampler = KLineResampler(minute_data)
        daily_data = resampler.resample('1D')

        # 确保索引都是datetime类型
        minute_data.index = pd.to_datetime(minute_data.index)
        daily_data.index = pd.to_datetime(daily_data.index)

        logger.info(f"日线数据: {len(daily_data):,} 条\n")

        # 2. 计算大周期趋势
        daily_data = self._calculate_trend(daily_data)

        logger.info(f"大周期趋势统计:")
        logger.info(f"  看多: {(daily_data['trend_filter'] == 1).sum()} 天")
        logger.info(f"  看空: {(daily_data['trend_filter'] == -1).sum()} 天")
        logger.info(f"  震荡: {(daily_data['trend_filter'] == 0).sum()} 天\n")

        # 3. 将大周期信号映射到小周期
        large_aligned = daily_data[['trend_filter']].reindex(minute_data.index, method='ffill')
        minute_data = minute_data.copy()
        minute_data['large_trend'] = large_aligned['trend_filter'].fillna(0)

        # 4. 生成双向交易信号
        minute_data['prev_high'] = minute_data['high'].shift(1)
        minute_data['prev_low'] = minute_data['low'].shift(1)
        minute_data['atr'] = self._calculate_atr(minute_data, 14)

        # 做多信号：大周期看多 + 突破前高 + 阳线
        long_signal = (
            (minute_data['large_trend'] == 1) &
            (minute_data['close'] > minute_data['prev_high']) &
            (minute_data['close'] > minute_data['open'])
        )

        # 做空信号：大周期看空 + 跌破前低 + 阴线
        if self.allow_short:
            short_signal = (
                (minute_data['large_trend'] == -1) &
                (minute_data['close'] < minute_data['prev_low']) &
                (minute_data['close'] < minute_data['open'])
            )
        else:
            short_signal = pd.Series(False, index=minute_data.index)

        logger.info(f"做多信号: {long_signal.sum()} 个")
        logger.info(f"做空信号: {short_signal.sum()} 个\n")

        # 如果没有任何信号
        if long_signal.sum() == 0 and short_signal.sum() == 0:
            logger.warning("⚠️  没有交易信号！")
            return None

        # 5. 逐根K线执行交易
        logger.info("开始回测...")

        for i, (idx, row) in enumerate(minute_data.iterrows()):
            # 记录净值
            current_price = row['close']

            # 计算当前净值（包括未实现盈亏）
            long_unrealized = 0
            short_unrealized = 0

            if self.long_position > 0:
                long_unrealized = self.long_position * (current_price - self.long_entry_price)

            if self.short_position < 0:
                short_unrealized = abs(self.short_position) * (self.short_entry_price - current_price)

            current_equity = self.cash + long_unrealized + short_unrealized

            self.equity_curve.append({
                'datetime': idx,
                'price': current_price,
                'long_position': self.long_position,
                'short_position': self.short_position,
                'cash': self.cash,
                'equity': current_equity,
                'long_unrealized_pnl': long_unrealized,
                'short_unrealized_pnl': short_unrealized
            })

            # 检查止损止盈
            if self._check_stops(row, idx):
                continue

            # 执行交易信号
            # 注意：每次只能持有一个方向的仓位
            if long_signal.iloc[i] and self.long_position == 0 and self.short_position == 0:
                self._open_long(row, idx)
            elif short_signal.iloc[i] and self.short_position == 0 and self.long_position == 0:
                if self.allow_short:
                    self._open_short(row, idx)

        # 6. 平仓剩余持仓
        if self.long_position > 0:
            self._close_long_position(minute_data.iloc[-1]['close'], minute_data.index[-1], "回测结束")

        if self.short_position < 0:
            self._close_short_position(minute_data.iloc[-1]['close'], minute_data.index[-1], "回测结束")

        # 7. 计算结果
        return self._calculate_results()

    def _calculate_trend(self, df):
        """计算大周期趋势"""
        df = df.copy()

        # 均线
        df['ma20'] = df['close'].rolling(20).mean()
        df['ma60'] = df['close'].rolling(60).mean()

        # 趋势判断
        df['trend_filter'] = 0
        df.loc[df['ma20'] > df['ma60'], 'trend_filter'] = 1
        df.loc[df['ma20'] < df['ma60'], 'trend_filter'] = -1

        return df

    def _calculate_atr(self, df, period=14):
        """计算ATR"""
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())

        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)

        return true_range.rolling(window=period).mean()

    def _open_long(self, row, idx):
        """开多仓"""
        # 使用20%仓位
        position_size = 0.2
        entry_price = row['prev_high'] * 1.001  # 前高附近

        available_cash = self.cash * position_size
        shares = int(available_cash / entry_price / 100) * 100  # 整手买入

        if shares <= 0:
            return

        commission = shares * entry_price * self.commission_rate
        self.cash -= (shares * entry_price + commission)
        self.long_position = shares
        self.long_entry_price = entry_price

        # ATR止损止盈
        stop_loss = entry_price - row['atr'] * 1.5
        take_profit = entry_price + (entry_price - stop_loss) * 2.0

        self.long_stop_loss = stop_loss
        self.long_take_profit = take_profit

        self.trades.append({
            'datetime': idx,
            'action': 'BUY',
            'direction': 'long',
            'price': entry_price,
            'shares': shares,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'commission': commission
        })

    def _open_short(self, row, idx):
        """开空仓"""
        # 使用20%仓位
        position_size = 0.2
        entry_price = row['prev_low'] * 0.999  # 前低附近

        # 计算需要的保证金
        margin_needed = self.cash * position_size

        # 计算可卖出的股数（考虑保证金）
        shares = int(margin_needed * self.margin_rate / entry_price / 100) * 100

        if shares <= 0:
            return

        commission = shares * entry_price * self.commission_rate

        # 记录空头持仓（负数表示）
        self.short_position = -shares
        self.short_entry_price = entry_price

        # 冻结保证金（不直接减少cash，但在计算净值时考虑）
        # 这里简化处理：实际上卖出获得的资金应该冻结
        self.short_stop_loss = entry_price + row['atr'] * 1.5
        self.short_take_profit = entry_price - (self.short_stop_loss - entry_price) * 2.0

        self.trades.append({
            'datetime': idx,
            'action': 'SELL_SHORT',
            'direction': 'short',
            'price': entry_price,
            'shares': shares,
            'stop_loss': self.short_stop_loss,
            'take_profit': self.short_take_profit,
            'commission': commission
        })

    def _close_long_position(self, price, idx, reason):
        """平多仓"""
        if self.long_position <= 0:
            return

        commission = self.long_position * price * self.commission_rate
        pnl = self.long_position * (price - self.long_entry_price)
        pnl_pct = (price - self.long_entry_price) / self.long_entry_price

        self.cash += (self.long_position * price - commission)

        self.trades.append({
            'datetime': idx,
            'action': 'SELL',
            'direction': 'long',
            'price': price,
            'shares': self.long_position,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'commission': commission,
            'reason': reason
        })

        if abs(pnl) > 100:  # 只打印大额盈亏
            logger.info(f"{idx.strftime('%Y-%m-%d %H:%M')} - 平多仓: "
                       f"{self.long_position}股 @ {price:.2f}, "
                       f"盈亏: {pnl:+.2f} ({pnl_pct*100:+.2f}%) - {reason}")

        self.long_position = 0
        self.long_entry_price = None
        self.long_stop_loss = None
        self.long_take_profit = None

    def _close_short_position(self, price, idx, reason):
        """平空仓（买回股票）"""
        if self.short_position >= 0:
            return

        shares = abs(self.short_position)
        commission = shares * price * self.commission_rate

        # 空头盈亏 = (开仓价 - 平仓价) * 股数
        pnl = shares * (self.short_entry_price - price)
        pnl_pct = (self.short_entry_price - price) / self.short_entry_price

        # 释放保证金 +/盈亏
        self.cash += pnl  # 净盈亏（已经扣除保证金释放）

        self.trades.append({
            'datetime': idx,
            'action': 'BUY_TO_COVER',
            'direction': 'short',
            'price': price,
            'shares': shares,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'commission': commission,
            'reason': reason
        })

        if abs(pnl) > 100:  # 只打印大额盈亏
            logger.info(f"{idx.strftime('%Y-%m-%d %H:%M')} - 平空仓: "
                       f"{shares}股 @ {price:.2f}, "
                       f"盈亏: {pnl:+.2f} ({pnl_pct*100:+.2f}%) - {reason}")

        self.short_position = 0
        self.short_entry_price = None
        self.short_stop_loss = None
        self.short_take_profit = None

    def _check_stops(self, row, idx):
        """检查止损止盈"""
        action_taken = False

        # 检查多头止损止盈
        if self.long_position > 0:
            if self.long_stop_loss and row['low'] <= self.long_stop_loss:
                self._close_long_position(self.long_stop_loss, idx, "多头止损")
                action_taken = True
            elif self.long_take_profit and row['high'] >= self.long_take_profit:
                self._close_long_position(self.long_take_profit, idx, "多头止盈")
                action_taken = True

        # 检查空头止损止盈
        if not action_taken and self.short_position < 0:
            if self.short_stop_loss and row['high'] >= self.short_stop_loss:
                self._close_short_position(self.short_stop_loss, idx, "空头止损")
                action_taken = True
            elif self.short_take_profit and row['low'] <= self.short_take_profit:
                self._close_short_position(self.short_take_profit, idx, "空头止盈")
                action_taken = True

        return action_taken

    def _calculate_results(self):
        """计算回测结果"""
        equity_df = pd.DataFrame(self.equity_curve)
        trades_df = pd.DataFrame(self.trades)

        final_equity = self.cash
        total_return = (final_equity - self.initial_cash) / self.initial_cash

        # 最大回撤
        equity_df['max_equity'] = equity_df['equity'].cummax()
        equity_df['drawdown'] = (equity_df['equity'] - equity_df['max_equity']) / equity_df['max_equity']
        max_drawdown = equity_df['drawdown'].min()

        # 分类统计交易
        long_closes = trades_df[trades_df['action'] == 'SELL'] if len(trades_df) > 0 else pd.DataFrame()
        short_closes = trades_df[trades_df['action'] == 'BUY_TO_COVER'] if len(trades_df) > 0 else pd.DataFrame()

        all_closes = pd.concat([long_closes, short_closes]) if len(long_closes) > 0 or len(short_closes) > 0 else pd.DataFrame()

        if len(all_closes) > 0:
            winning = all_closes[all_closes['pnl'] > 0]
            losing = all_closes[all_closes['pnl'] < 0]

            win_rate = len(winning) / len(all_closes)
            avg_win = winning['pnl'].mean()
            avg_loss = losing['pnl'].mean()
        else:
            winning = pd.DataFrame()
            losing = pd.DataFrame()
            win_rate = 0
            avg_win = 0
            avg_loss = 0

        # 分别统计多空
        long_trades = len(long_closes) if len(long_closes) > 0 else 0
        short_trades = len(short_closes) if len(short_closes) > 0 else 0

        long_pnl = long_closes['pnl'].sum() if len(long_closes) > 0 else 0
        short_pnl = short_closes['pnl'].sum() if len(short_closes) > 0 else 0

        results = {
            'initial_cash': self.initial_cash,
            'final_equity': final_equity,
            'total_return': total_return,
            'total_return_pct': total_return * 100,
            'max_drawdown': max_drawdown * 100,
            'total_trades': len(all_closes),
            'long_trades': long_trades,
            'short_trades': short_trades,
            'winning_trades': len(winning),
            'losing_trades': len(losing),
            'win_rate': win_rate * 100,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'long_pnl': long_pnl,
            'short_pnl': short_pnl,
            'profit_loss_ratio': abs(avg_win / avg_loss) if avg_loss != 0 else 0,
            'equity_curve': equity_df,
            'trades': trades_df
        }

        return results


def print_backtest_results(results, symbol):
    """打印回测结果"""
    logger.info(f"\n{'='*60}")
    logger.info(f"{symbol} 回测结果")
    logger.info(f"{'='*60}\n")

    logger.info(f"初始资金: {results['initial_cash']:,.2f} 元")
    logger.info(f"最终资金: {results['final_equity']:,.2f} 元")
    logger.info(f"总收益率: {results['total_return_pct']:+.2f}%")
    logger.info(f"最大回撤: {results['max_drawdown']:.2f}%\n")

    logger.info(f"交易统计:")
    logger.info(f"  总交易次数: {results['total_trades']}")
    logger.info(f"  多头交易: {results['long_trades']} 次")
    logger.info(f"  空头交易: {results['short_trades']} 次")
    logger.info(f"  多头盈亏: {results['long_pnl']:+,.2f} 元")
    logger.info(f"  空头盈亏: {results['short_pnl']:+,.2f} 元")
    logger.info(f"\n  盈利次数: {results['winning_trades']}")
    logger.info(f"  亏损次数: {results['losing_trades']}")
    logger.info(f"  胜率: {results['win_rate']:.2f}%")
    logger.info(f"  平均盈利: {results['avg_win']:,.2f} 元")
    logger.info(f"  平均亏损: {results['avg_loss']:,.2f} 元")
    logger.info(f"  盈亏比: {results['profit_loss_ratio']:.2f}")

    # 显示最近交易
    if results['total_trades'] > 0:
        logger.info(f"\n最近交易记录:")
        recent_trades = results['trades'].tail(10)
        for _, trade in recent_trades.iterrows():
            if trade['action'] in ['SELL', 'BUY_TO_COVER']:
                direction_str = "多头" if trade['direction'] == 'long' else "空头"
                logger.info(f"  {trade['datetime'].strftime('%Y-%m-%d %H:%M')} - "
                           f"{direction_str} {trade['action']}: "
                           f"盈亏 {trade['pnl']*100:+,.2f} 元 "
                           f"({trade['pnl_pct']:+.2f}%) - {trade['reason']}")

    logger.info(f"\n{'='*60}\n")


if __name__ == '__main__':
    # 测试A股（仅做多）
    logger.info("=== A股回测（仅做多）===\n")
    backtester_a = DualDirectionMTFBacktester(
        initial_cash=100000.0,
        allow_short=False  # A股不允许做空
    )
    results_a = backtester_a.backtest(
        symbol='000001',
        start_date='2021-01-01',
        end_date='2025-01-31',
        market_type='a_stock'
    )

    if results_a:
        print_backtest_results(results_a, '000001.SZ (A股)')

    # 注意：港股和美股需要对应的数据源
    # 如果有数据，可以这样测试：
    # backtester_hk = DualDirectionMTFBacktester(allow_short=True)
    # results_hk = backtester_hk.backtest(
    #     symbol='00700',
    #     start_date='2021-01-01',
    #     end_date='2025-01-31',
    #     market_type='hk_stock'
    # )
