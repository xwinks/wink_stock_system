"""
诊断为什么中周期入场信号为0
"""

import sys
sys.path.insert(0, '/Users/wink/Desktop/my_ai_agent/stock_trading_system')

from stock_trading_system.strategies import get_strategy
from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType
from stock_trading_system.data.resampler import KLineResampler
import pandas as pd

# 加载数据
dm = DataManager()
minute_data = dm.get_minute_data('000001', MarketType.A_SHARE, start_date='2021-01-01', end_date='2025-01-31', period='5min')
resampler = KLineResampler(minute_data)
daily_data = resampler.resample('1D')
fourh_data = resampler.resample('4h')

# 生成信号
strategy = get_strategy('mtf_pullback')
strategy.set_multi_timeframe_data(daily_data, fourh_data, minute_data)
signals = strategy.generate_multi_timeframe_signals()

large = signals['large']
medium = signals['medium']

print('=== 大周期趋势过滤信号分析 ===')
print(f'总天数: {len(large)}')
print(f'趋势过滤信号数: {(large["trend_filter"] != 0).sum()}')
print(f'做多信号: {(large["trend_filter"] == 1).sum()}')
print(f'做空信号: {(large["trend_filter"] == -1).sum()}')

# 找出有大周期趋势信号的日期
trend_dates = large[large['trend_filter'] != 0].index
print(f'\n有趋势信号的日期示例（前10个）:')
for date in trend_dates[:10]:
    row = large.loc[date]
    trend_str = '看多' if row['trend'] == 1 else '看空' if row['trend'] == -1 else '震荡'
    filter_str = '做多' if row['trend_filter'] == 1 else '做空' if row['trend_filter'] == -1 else '无'
    print(f'  {date.strftime("%Y-%m-%d")}: {trend_str} | {filter_str}')

print('\n=== 中周期数据与大周期信号的对应关系 ===')
# 检查中周期数据的时间范围
print(f'中周期数据范围: {fourh_data.index.min()} 到 {fourh_data.index.max()}')
print(f'大周期数据范围: {daily_data.index.min()} 到 {daily_data.index.max()}')

# 统计在大周期有趋势信号期间的中周期K线数量
medium_in_trend = 0
for date in trend_dates:
    # 获取该天的4小时K线
    day_start = date.replace(hour=0, minute=0, second=0)
    day_end = date.replace(hour=23, minute=59, second=59)
    medium_bars = fourh_data[(fourh_data.index >= day_start) & (fourh_data.index <= day_end)]
    medium_in_trend += len(medium_bars)

print(f'\n在大周期有趋势信号期间，中周期共有 {medium_in_trend} 根K线')

# 分析中周期入场确认的条件
print('\n=== 中周期入场确认条件分析 ===')
print('PullbackEntry策略条件:')
print('  做多: 回调到EMA20附近 且 收盘上涨 且 大周期看多')
print('  做空: 反弹到EMA20附近 且 收盘下跌 且 大周期看空')

# 检查中周期数据的EMA20
if 'ema20' in medium.columns:
    print(f'\n中周期EMA20计算完成，范围: {medium["ema20"].min():.2f} - {medium["ema20"].max():.2f}')

    # 找出满足回调条件的K线（不考虑大周期）
    pullback_long = (
        (medium['low'] <= medium['ema20'] * 1.02) &
        (medium['low'] >= medium['ema20'] * 0.98) &
        (medium['close'] > medium['open'])
    )
    print(f'满足回调到EMA20条件的K线数（不考虑大周期）: {pullback_long.sum()}')

    # 结合大周期趋势
    # 将大周期信号扩展到中周期
    large_expand = large.reindex(medium.index, method='ffill')
    medium_with_trend = medium.copy()
    medium_with_trend['large_trend'] = large_expand['trend_filter'].fillna(0)

    pullback_with_trend = pullback_long & (medium_with_trend['large_trend'] == 1)
    print(f'结合大周期看多后，满足回调条件的K线数: {pullback_with_trend.sum()}')

    if pullback_with_trend.sum() > 0:
        print(f'\n满足条件的中周期K线示例（前5个）:')
        for idx in medium_with_trend[pullback_with_trend].head(5).index:
            row = medium_with_trend.loc[idx]
            print(f'  {idx.strftime("%Y-%m-%d %H:%M")}: close={row["close"]:.2f}, '
                  f'ema20={row["ema20"]:.2f}, low={row["low"]:.2f}, large_trend={row["large_trend"]}')
