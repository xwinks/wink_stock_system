"""
实用的双向交易回测系统

特点：
1. 支持做多做空
2. 更宽松的入场条件
3. 动态止损止盈
4. 详细的交易记录
"""

import sys
sys.path.insert(0, '/Users/wink/Desktop/my_ai_agent/stock_trading_system')

from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType
from stock_trading_system.data.resampler import KLineResampler
import pandas as pd
import numpy as np
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class PracticalBacktester:
    """实用型双向交易回测器"""

    def __init__(self, initial_cash=100000.0, commission_rate=0.0003):
        self.initial_cash = initial_cash
        self.commission_rate = commission_rate

        self.cash = initial_cash
        self.position = 0  # 正数=多头，负数=空头，0=空仓
        self.entry_price = None
        self.entry_datetime = None
        self.stop_loss = None
        self.take_profit = None
        self.margin_held = 0  # 空头保证金

        self.trades = []
        self.equity_curve = []

    def backtest(self, symbol='000001', start_date='2021-01-01', end_date='2025-01-31'):
        """运行回测"""
        logger.info(f"{'='*60}")
        logger.info(f"实用双向交易回测")
        logger.info(f"{'='*60}")
        logger.info(f"股票: {symbol}")
        logger.info(f"期间: {start_date} 至 {end_date}")
        logger.info(f"初始资金: {self.initial_cash:,.2f} 元")
        logger.info(f"{'='*60}\n")

        # 加载数据
        dm = DataManager()
        minute_data = dm.get_minute_data(symbol, MarketType.A_SHARE, start_date, end_date, '5min')
        logger.info(f"5分钟数据: {len(minute_data):,} 条")

        resampler = KLineResampler(minute_data)
        daily_data = resampler.resample('1D')
        minute_data.index = pd.to_datetime(minute_data.index)
        daily_data.index = pd.to_datetime(daily_data.index)

        logger.info(f"日线数据: {len(daily_data):,} 条\n")

        # 先计算日线MA
        daily_data['ma20'] = daily_data['close'].rolling(20).mean()
        daily_data['ma60'] = daily_data['close'].rolling(60).mean()

        # 计算指标
        minute_data = self._calculate_indicators(minute_data, daily_data)

        # 生成交易信号（更宽松的条件）
        # 做多：短期上涨动力
        long_signal = (
            (minute_data['close'] > minute_data['open']) &  # 阳线
            (minute_data['close'] > minute_data['ma20']) &  # 价格在MA20之上
            (minute_data['volume'] > minute_data['volume_ma'])  # 成交量放大
        )

        # 做空：短期下跌动力
        short_signal = (
            (minute_data['close'] < minute_data['open']) &  # 阴线
            (minute_data['close'] < minute_data['ma20']) &  # 价格在MA20之下
            (minute_data['volume'] > minute_data['volume_ma'])  # 成交量放大
        )

        logger.info(f"做多信号: {long_signal.sum()} 个")
        logger.info(f"做空信号: {short_signal.sum()} 个\n")

        if long_signal.sum() == 0 and short_signal.sum() == 0:
            logger.warning("没有交易信号！")
            return None

        # 执行回测
        logger.info("开始回测...\n")

        for i, (idx, row) in enumerate(minute_data.iterrows()):
            # 记录净值
            current_price = row['close']
            if self.position != 0:
                unrealized_pnl = self.position * (current_price - self.entry_price)
                current_equity = self.cash + self.position * current_price
            else:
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
            if self._check_exit_signals(row, idx):
                continue

            # 开仓
            if self.position == 0:  # 只有空仓时才开新仓
                if long_signal.iloc[i]:
                    self._open_long(row, idx)
                elif short_signal.iloc[i]:
                    self._open_short(row, idx)

        # 平仓剩余持仓
        if self.position > 0:
            self._close_long_position(minute_data.iloc[-1]['close'], minute_data.index[-1], "回测结束")
        elif self.position < 0:
            self._close_short_position(minute_data.iloc[-1]['close'], minute_data.index[-1], "回测结束")

        # 计算结果
        return self._calculate_results()

    def _calculate_indicators(self, minute_data, daily_data):
        """计算技术指标"""
        # 将日线指标扩展到分钟线
        daily_aligned = daily_data[['ma20', 'ma60']].reindex(minute_data.index, method='ffill')
        minute_data['ma20'] = daily_aligned['ma20']
        minute_data['ma60'] = daily_aligned['ma60']

        # ATR
        high_low = minute_data['high'] - minute_data['low']
        high_close = np.abs(minute_data['high'] - minute_data['close'].shift())
        low_close = np.abs(minute_data['low'] - minute_data['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        minute_data['atr'] = ranges.max(axis=1).rolling(14).mean()

        # 成交量均线
        minute_data['volume_ma'] = minute_data['volume'].rolling(20).mean()

        # RSI
        delta = minute_data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        minute_data['rsi'] = 100 - (100 / (1 + rs))

        return minute_data

    def _open_long(self, row, idx):
        """开多仓"""
        entry_price = row['close']
        position_size = 0.3  # 30%仓位

        # 计算股数：使用30%的可用资金
        available_cash = self.cash * position_size
        shares = int(available_cash / entry_price / 100) * 100  # 整手买入

        if shares <= 0:
            return

        commission = shares * entry_price * self.commission_rate
        self.cash -= (shares * entry_price + commission)
        self.position = shares
        self.entry_price = entry_price
        self.entry_datetime = idx

        # 动态止损止盈
        self.stop_loss = entry_price - row['atr'] * 2.0
        self.take_profit = entry_price + row['atr'] * 3.0

        self.trades.append({
            'datetime': idx,
            'action': 'BUY',
            'direction': 'long',
            'price': entry_price,
            'shares': shares,
            'stop_loss': self.stop_loss,
            'take_profit': self.take_profit
        })

    def _open_short(self, row, idx):
        """开空仓"""
        entry_price = row['close']
        position_size = 0.3

        # 计算可卖出的股数：使用30%的可用资金作为保证金
        margin_available = self.cash * position_size
        shares = int(margin_available / entry_price / 100) * 100

        if shares <= 0:
            return

        # 做空的正确会计处理：
        # 1. 卖出股票获得 proceeds = shares * entry_price
        # 2. 卖出金额被冻结作为 collateral
        # 3. 从现金中扣除 margin（30%的 collateral）
        proceeds = shares * entry_price
        margin = proceeds * position_size  # 30%保证金
        commission = shares * entry_price * self.commission_rate

        self.cash -= (margin + commission)  # 扣除保证金和手续费
        self.position = -shares
        self.entry_price = entry_price
        self.entry_datetime = idx
        self.margin_held = margin  # 记录冻结的保证金

        self.stop_loss = entry_price + row['atr'] * 2.0
        self.take_profit = entry_price - row['atr'] * 3.0

        self.trades.append({
            'datetime': idx,
            'action': 'SELL_SHORT',
            'direction': 'short',
            'price': entry_price,
            'shares': shares,
            'stop_loss': self.stop_loss,
            'take_profit': self.take_profit
        })

    def _close_long_position(self, price, idx, reason):
        """平多仓"""
        if self.position <= 0:
            return

        shares = abs(self.position)
        commission = shares * price * self.commission_rate
        pnl = shares * (price - self.entry_price)
        pnl_pct = (price - self.entry_price) / self.entry_price

        self.cash += (shares * price - commission)

        self.trades.append({
            'datetime': idx,
            'action': 'SELL',
            'direction': 'long',
            'price': price,
            'shares': shares,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'reason': reason
        })

        if abs(pnl) > 200:
            logger.info(f"{idx.strftime('%Y-%m-%d %H:%M')} - 平多: "
                       f"{shares}股 @ {price:.2f}, 盈亏: {pnl:+.2f} ({pnl_pct*100:+.2f}%) - {reason}")

        self.position = 0
        self.entry_price = None
        self.stop_loss = None
        self.take_profit = None

    def _close_short_position(self, price, idx, reason):
        """平空仓"""
        if self.position >= 0:
            return

        shares = abs(self.position)
        commission = shares * price * self.commission_rate

        # 空头盈亏 = (开仓价 - 平仓价) * 股数
        pnl = shares * (self.entry_price - price)
        pnl_pct = (self.entry_price - price) / self.entry_price

        # 返回保证金 + 盈亏 - 手续费
        # pnl > 0 表示盈利，pn1 < 0 表示亏损
        self.cash += (self.margin_held + pnl - commission)

        self.trades.append({
            'datetime': idx,
            'action': 'BUY_TO_COVER',
            'direction': 'short',
            'price': price,
            'shares': shares,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'reason': reason
        })

        if abs(pnl) > 200:
            logger.info(f"{idx.strftime('%Y-%m-%d %H:%M')} - 平空: "
                       f"{shares}股 @ {price:.2f}, 盈亏: {pnl:+.2f} ({pnl_pct*100:+.2f}%) - {reason}")

        self.position = 0
        self.entry_price = None
        self.margin_held = 0
        self.stop_loss = None
        self.take_profit = None

    def _check_exit_signals(self, row, idx):
        """检查退出信号"""
        if self.position == 0:
            return False

        price = row['close']
        action_taken = False

        if self.position > 0:  # 多头持仓
            # 止损
            if self.stop_loss and price <= self.stop_loss:
                self._close_long_position(self.stop_loss, idx, "止损")
                action_taken = True
            # 止盈
            elif self.take_profit and price >= self.take_profit:
                self._close_long_position(self.take_profit, idx, "止盈")
                action_taken = True
            # 时间止损（持仓超过20根K线）
            elif (idx - self.entry_datetime).days > 5:
                self._close_long_position(price, idx, "时间止损")
                action_taken = True

        elif self.position < 0:  # 空头持仓
            # 止损
            if self.stop_loss and price >= self.stop_loss:
                self._close_short_position(self.stop_loss, idx, "止损")
                action_taken = True
            # 止盈
            elif self.take_profit and price <= self.take_profit:
                self._close_short_position(self.take_profit, idx, "止盈")
                action_taken = True
            # 时间止损
            elif (idx - self.entry_datetime).days > 5:
                self._close_short_position(price, idx, "时间止损")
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

        # 交易统计
        closes = trades_df[trades_df['action'].isin(['SELL', 'BUY_TO_COVER'])]

        if len(closes) > 0:
            winning = closes[closes['pnl'] > 0]
            losing = closes[closes['pnl'] < 0]
            win_rate = len(winning) / len(closes)
            avg_win = winning['pnl'].mean()
            avg_loss = losing['pnl'].mean()
        else:
            winning = pd.DataFrame()
            losing = pd.DataFrame()
            win_rate = 0
            avg_win = 0
            avg_loss = 0

        return {
            'initial_cash': self.initial_cash,
            'final_equity': final_equity,
            'total_return': total_return,
            'total_return_pct': total_return * 100,
            'max_drawdown': max_drawdown * 100,
            'total_trades': len(closes),
            'winning_trades': len(winning),
            'losing_trades': len(losing),
            'win_rate': win_rate * 100,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'equity_curve': equity_df,
            'trades': trades_df
        }


if __name__ == '__main__':
    backtester = PracticalBacktester(initial_cash=100000.0)
    results = backtester.backtest()

    if results:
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
