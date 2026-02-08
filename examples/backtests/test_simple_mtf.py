"""
创建一个更宽松的多周期策略进行回测
"""

import sys
sys.path.insert(0, '/Users/wink/Desktop/my_ai_agent/stock_trading_system')

from stock_trading_system.strategies import get_strategy
from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType
from stock_trading_system.data.resampler import KLineResampler
import pandas as pd
import numpy as np

# 加载数据
dm = DataManager()
minute_data = dm.get_minute_data('000001', MarketType.A_SHARE, start_date='2021-01-01', end_date='2025-01-31', period='5min')
print(f'5分钟数据: {len(minute_data):,} 条')

resampler = KLineResampler(minute_data)
daily_data = resampler.resample('1D')
fourh_data = resampler.resample('4h')

# 使用更激进的参数
strategy = get_strategy('mtf_aggressive')  # 使用激进型策略
print(f'策略参数: {strategy.params}')

strategy.set_multi_timeframe_data(daily_data, fourh_data, minute_data)
signals = strategy.generate_multi_timeframe_signals()

print(f'\n信号统计:')
print(f'  大周期趋势过滤: {(signals["large"]["trend_filter"] != 0).sum()}')
print(f'  中周期入场确认: {(signals["medium"]["entry_signal"] != 0).sum()}')
print(f'  小周期执行信号: {(signals["small"]["execution_signal"] != 0).sum()}')

# 如果还是没有信号，我们需要修改策略
if (signals['medium']['entry_signal'] != 0).sum() == 0:
    print('\n⚠️  中周期入场信号仍然为0！')
    print('需要进一步放宽条件或使用不同的入场策略')

    # 尝试直接在趋势方向上交易，不等待回调
    print('\n=== 尝试简化策略：趋势跟随 ===')

    # 创建一个简单的趋势跟随信号
    large = signals['large']
    fourh = signals['medium']
    five_min = signals['small']

    # 将大周期趋势映射到中周期
    large_aligned = large.reindex(fourh.index, method='ffill')
    fourh['trend_follow_signal'] = 0
    fourh.loc[large_aligned['trend_filter'] == 1, 'trend_follow_signal'] = 1
    fourh.loc[large_aligned['trend_filter'] == -1, 'trend_follow_signal'] = -1

    print(f'简化后的中周期信号: {(fourh["trend_follow_signal"] != 0).sum()}')

    # 将中周期信号映射到小周期
    medium_aligned = fourh[['trend_follow_signal']].reindex(five_min.index, method='ffill')

    # 在小周期上寻找突破前高的机会
    five_min['prev_high'] = five_min['high'].shift(1)
    five_min['prev_low'] = five_min['low'].shift(1)

    # 做多：大周期看多 + 中周期看多 + 突破前高
    long_entry = (
        (medium_aligned['trend_follow_signal'] == 1) &
        (five_min['close'] > five_min['prev_high']) &
        (five_min['close'] > five_min['open'])
    )

    # 做空：大周期看空 + 中周期看空 + 跌破前低
    short_entry = (
        (medium_aligned['trend_follow_signal'] == -1) &
        (five_min['close'] < five_min['prev_low']) &
        (five_min['close'] < five_min['open'])
    )

    print(f'小周期做多信号: {long_entry.sum()}')
    print(f'小周期做空信号: {short_entry.sum()}')
    print(f'总执行信号: {long_entry.sum() + short_entry.sum()}')

    # 保存这个简化策略的信号
    five_min['simplified_execution_signal'] = 0
    five_min.loc[long_entry, 'simplified_execution_signal'] = 1
    five_min.loc[short_entry, 'simplified_execution_signal'] = -1

    print(f'\n这个简化策略可以产生 {long_entry.sum() + short_entry.sum()} 个交易信号')
else:
    print('\n✓ 中周期入场信号生成成功！')
    print(f'小周期执行信号: {(signals["small"]["execution_signal"] != 0).sum()}')
