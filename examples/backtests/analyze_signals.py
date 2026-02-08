"""
分析多周期策略的信号生成情况
"""

import sys
sys.path.insert(0, '/Users/wink/Desktop/my_ai_agent/stock_trading_system')

from stock_trading_system.strategies import get_strategy
from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType
from stock_trading_system.data.resampler import KLineResampler

# 加载数据
dm = DataManager()
minute_data = dm.get_minute_data('000001', MarketType.A_SHARE, start_date='2021-01-01', end_date='2025-01-31', period='5min')
print(f'5分钟数据: {len(minute_data)} 条')

resampler = KLineResampler(minute_data)
daily_data = resampler.resample('1D')
print(f'日线数据: {len(daily_data)} 条')

# 生成信号
strategy = get_strategy('mtf_pullback')
strategy.set_multi_timeframe_data(daily_data, resampler.resample('4h'), minute_data)
signals = strategy.generate_multi_timeframe_signals()

print(f'\n大周期趋势统计:')
large = signals['large']
print(f'  看多: {(large["trend"] == 1).sum()}')
print(f'  看空: {(large["trend"] == -1).sum()}')
print(f'  震荡: {(large["trend"] == 0).sum()}')
print(f'  趋势过滤信号: {(large["trend_filter"] != 0).sum()}')

print(f'\n中周期入场信号:')
medium = signals['medium']
print(f'  入场信号: {(medium["entry_signal"] != 0).sum()}')

print(f'\n小周期执行信号:')
small = signals['small']
print(f'  执行信号: {(small["execution_signal"] != 0).sum()}')

# 分析最近的信号
print(f'\n最近的大周期趋势（最后20天）:')
recent_large = large.tail(20)
for idx, row in recent_large.iterrows():
    trend_str = '看多' if row['trend'] == 1 else '看空' if row['trend'] == -1 else '震荡'
    filter_str = '做多' if row['trend_filter'] == 1 else '做空' if row['trend_filter'] == -1 else '无'
    print(f'  {idx.strftime("%Y-%m-%d")}: {trend_str} | {filter_str}')

# 分析大周期趋势过滤的信号分布
print(f'\n大周期趋势过滤信号年分布:')
large_filtered = large[large['trend_filter'] != 0]
if len(large_filtered) > 0:
    yearly_counts = large_filtered.groupby(large_filtered.index.year).size()
    for year, count in yearly_counts.items():
        print(f'  {year}年: {count}个信号')
else:
    print('  没有大周期趋势过滤信号！')
