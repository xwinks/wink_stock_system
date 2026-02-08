"""
简化版多周期回测 - 趋势跟随策略

不等待回调，直接在趋势方向上突破时入场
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


class SimpleMTFBacktester:
    """简化的多周期回测器"""

    def __init__(self, initial_cash=100000.0, commission_rate=0.0003):
        self.initial_cash = initial_cash
        self.commission_rate = commission_rate
        self.cash = initial_cash
        self.position = 0
        self.position_entry_price = None
        self.trades = []
        self.equity_curve = []

    def backtest(self, symbol='000001', start_date='2021-01-01', end_date='2025-01-31'):
        """运行回测"""
        logger.info(f"{'='*60}")
        logger.info(f"简化多周期趋势跟随策略回测")
        logger.info(f"{'='*60}")
        logger.info(f"股票: {symbol}")
        logger.info(f"期间: {start_date} 至 {end_date}")
        logger.info(f"初始资金: {self.initial_cash:,.2f} 元")
        logger.info(f"{'='*60}\n")

        # 1. 加载数据
        dm = DataManager()
        minute_data = dm.get_minute_data(symbol, MarketType.A_SHARE, start_date, end_date, '5min')
        logger.info(f"5分钟数据: {len(minute_data):,} 条")

        resampler = KLineResampler(minute_data)
        daily_data = resampler.resample('1D')
        fourh_data = resampler.resample('4h')

        # 确保索引都是datetime类型
        minute_data.index = pd.to_datetime(minute_data.index)
        daily_data.index = pd.to_datetime(daily_data.index)
        fourh_data.index = pd.to_datetime(fourh_data.index)

        logger.info(f"日线数据: {len(daily_data):,} 条")
        logger.info(f"4小时数据: {len(fourh_data):,} 条\n")

        # 2. 计算大周期趋势
        daily_data = self._calculate_trend(daily_data)
        logger.info(f"大周期趋势信号: {(daily_data['trend_filter'] != 0).sum()} 个")

        # 3. 将大周期信号映射到小周期
        large_aligned = daily_data[['trend_filter']].reindex(minute_data.index, method='ffill')
        minute_data = minute_data.copy()
        minute_data['large_trend'] = large_aligned['trend_filter'].fillna(0)

        # 4. 生成交易信号
        minute_data['prev_high'] = minute_data['high'].shift(1)
        minute_data['prev_low'] = minute_data['low'].shift(1)
        minute_data['atr'] = self._calculate_atr(minute_data, 14)

        # 做多信号：短期突破即可（突破前高 + 阳线）
        # 不考虑大周期趋势，寻找所有短期上涨机会
        long_signal = (
            (minute_data['close'] > minute_data['prev_high']) &  # 突破前高
            (minute_data['close'] > minute_data['open'])  # 阳线
        )

        # 不做空，A股只能做多
        short_signal = pd.Series(False, index=minute_data.index)

        logger.info(f"做多信号: {long_signal.sum()} 个")
        logger.info(f"做空信号: {short_signal.sum()} 个 (A股不支持做空，忽略)\n")

        # 如果没有做多信号，就不回测了
        if long_signal.sum() == 0:
            logger.warning("⚠️  没有做多信号！")
            return None

        # 5. 逐根K线执行交易
        logger.info("开始回测...")

        for i, (idx, row) in enumerate(minute_data.iterrows()):
            # 记录净值
            current_price = row['close']
            if self.position != 0:
                unrealized_pnl = self.position * (current_price - self.position_entry_price)
                current_equity = self.cash + self.position * current_price
            else:
                unrealized_pnl = 0
                current_equity = self.cash

            self.equity_curve.append({
                'datetime': idx,
                'price': current_price,
                'position': self.position,
                'cash': self.cash,
                'equity': current_equity
            })

            # 检查止损止盈
            if self.position != 0:
                if self._check_stops(row, idx):
                    continue

            # 执行交易信号
            if long_signal.iloc[i] and self.position <= 0:
                self._open_long(row, idx)
            elif short_signal.iloc[i] and self.position >= 0:
                self._open_short(row, idx)

        # 6. 平仓剩余持仓
        if self.position > 0:
            self._close_long_position(minute_data.iloc[-1]['close'], minute_data.index[-1], "回测结束")

        # 7. 计算结果
        return self._calculate_results()

    def _calculate_trend(self, df):
        """计算大周期趋势（简化版）"""
        df = df.copy()

        # 均线
        df['ma20'] = df['close'].rolling(20).mean()
        df['ma60'] = df['close'].rolling(60).mean()

        # 趋势判断（简化：只用均线）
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
        if self.position < 0:
            self._close_long_position(row['close'], idx, "反向信号")

        # 使用20%仓位
        position_size = 0.2
        entry_price = row['prev_high'] * 1.001

        available_cash = self.cash * position_size
        shares = int(available_cash / entry_price / 100) * 100

        if shares <= 0:
            return

        commission = shares * entry_price * self.commission_rate
        self.cash -= (shares * entry_price + commission)
        self.position = shares
        self.position_entry_price = entry_price

        # ATR止损
        stop_loss = entry_price - row['atr'] * 1.5
        take_profit = entry_price + (entry_price - stop_loss) * 2.0

        self.stop_loss_price = stop_loss
        self.take_profit_price = take_profit

        self.trades.append({
            'datetime': idx,
            'action': 'BUY',
            'price': entry_price,
            'shares': shares,
            'stop_loss': stop_loss,
            'take_profit': take_profit
        })

    def _open_short(self, row, idx):
        """开空仓（简化为平多）"""
        if self.position > 0:
            self._close_long_position(row['close'], idx, "做空信号")

    def _close_long_position(self, price, idx, reason):
        """平多仓"""
        if self.position <= 0:
            return

        commission = self.position * price * self.commission_rate
        pnl = self.position * (price - self.position_entry_price)
        pnl_pct = (price - self.position_entry_price) / self.position_entry_price

        self.cash += (self.position * price - commission)

        self.trades.append({
            'datetime': idx,
            'action': 'SELL',
            'price': price,
            'shares': self.position,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'reason': reason
        })

        if abs(pnl) > 100:  # 只打印大额盈亏
            logger.info(f"{idx.strftime('%Y-%m-%d %H:%M')} - {reason}平多: "
                       f"{self.position}股 @ {price:.2f}, "
                       f"盈亏: {pnl:+.2f} ({pnl_pct*100:+.2f}%)")

        self.position = 0
        self.position_entry_price = None
        self.stop_loss_price = None
        self.take_profit_price = None

    def _check_stops(self, row, idx):
        """检查止损止盈"""
        if self.position <= 0:
            return False

        # 检查止损
        if self.stop_loss_price and row['low'] <= self.stop_loss_price:
            self._close_long_position(self.stop_loss_price, idx, "止损")
            return True

        # 检查止盈
        if self.take_profit_price and row['high'] >= self.take_profit_price:
            self._close_long_position(self.take_profit_price, idx, "止盈")
            return True

        return False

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

        # 交易统计
        sell_trades = trades_df[trades_df['action'] == 'SELL'] if len(trades_df) > 0 else pd.DataFrame()

        winning = sell_trades[sell_trades['pnl'] > 0] if len(sell_trades) > 0 else pd.DataFrame()
        losing = sell_trades[sell_trades['pnl'] < 0] if len(sell_trades) > 0 else pd.DataFrame()

        win_rate = len(winning) / len(sell_trades) if len(sell_trades) > 0 else 0

        results = {
            'initial_cash': self.initial_cash,
            'final_equity': final_equity,
            'total_return': total_return,
            'total_return_pct': total_return * 100,
            'max_drawdown': max_drawdown * 100,
            'total_trades': len(sell_trades),
            'winning_trades': len(winning),
            'losing_trades': len(losing),
            'win_rate': win_rate * 100,
            'avg_win': winning['pnl'].mean() if len(winning) > 0 else 0,
            'avg_loss': losing['pnl'].mean() if len(losing) > 0 else 0,
            'equity_curve': equity_df,
            'trades': trades_df
        }

        return results


if __name__ == '__main__':
    backtester = SimpleMTFBacktester(initial_cash=100000.0)
    results = backtester.backtest()

    if results is None:
        logger.info("\n无法生成回测结果，请尝试其他股票或调整参数。")
    else:
        logger.info(f"\n{'='*60}")
        logger.info(f"回测结果")
        logger.info(f"{'='*60}\n")

        logger.info(f"初始资金: {results['initial_cash']:,.2f} 元")
        logger.info(f"最终资金: {results['final_equity']:,.2f} 元")
        logger.info(f"总收益率: {results['total_return_pct']:+.2f}%")
        logger.info(f"最大回撤: {results['max_drawdown']:.2f}%")
        logger.info(f"\n交易统计:")
        logger.info(f"  总交易次数: {results['total_trades']}")
        logger.info(f"  盈利次数: {results['winning_trades']}")
        logger.info(f"  亏损次数: {results['losing_trades']}")
        logger.info(f"  胜率: {results['win_rate']:.2f}%")
        logger.info(f"  平均盈利: {results['avg_win']:,.2f} 元")
        logger.info(f"  平均亏损: {results['avg_loss']:,.2f} 元")
