"""
测试多周期交易策略

验证多周期策略系统的信号生成功能
"""

import sys
sys.path.insert(0, '/Users/wink/Desktop/my_ai_agent/stock_trading_system')

from stock_trading_system.strategies import get_strategy
from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType
from stock_trading_system.data.resampler import KLineResampler
import pandas as pd
import logging

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_mtf_strategy():
    """测试多周期策略"""

    # 1. 获取策略实例
    logger.info("获取多周期回调入场策略...")
    strategy = get_strategy('mtf_pullback')

    # 2. 加载数据
    dm = DataManager()
    symbol = '000001'

    logger.info(f"加载 {symbol} 的数据...")

    # 加载日线数据（大周期）
    daily_data = dm.get_daily_data(symbol, MarketType.A_SHARE, start_date='2024-01-01', end_date='2025-01-31')
    logger.info(f"日线数据: {len(daily_data)} 条")

    # 加载5分钟数据（小周期）
    minute_data = dm.get_minute_data(symbol, MarketType.A_SHARE, start_date='2025-01-01', end_date='2025-01-31', period='5min')
    logger.info(f"5分钟数据: {len(minute_data)} 条")

    # 重采样5分钟数据到4小时（中周期）
    resampler = KLineResampler(minute_data)
    fourh_data = resampler.resample('4h')
    logger.info(f"4小时数据: {len(fourh_data)} 条")

    # 3. 设置多周期数据到策略
    logger.info("设置多周期数据...")
    strategy.set_multi_timeframe_data(
        large_df=daily_data,
        medium_df=fourh_data,
        small_df=minute_data
    )

    # 4. 生成多周期信号
    logger.info("生成多周期信号...")
    signals = strategy.generate_multi_timeframe_signals()

    # 5. 分析信号
    logger.info("\n=== 大周期信号（趋势过滤）===")
    large_signals = signals['large']
    logger.info(f"趋势方向统计:")
    logger.info(f"  看多 (1): {(large_signals['trend'] == 1).sum()}")
    logger.info(f"  看空 (-1): {(large_signals['trend'] == -1).sum()}")
    logger.info(f"  震荡 (0): {(large_signals['trend'] == 0).sum()}")

    logger.info(f"\n趋势过滤信号统计:")
    logger.info(f"  允许做多 (1): {(large_signals['trend_filter'] == 1).sum()}")
    logger.info(f"  允许做空 (-1): {(large_signals['trend_filter'] == -1).sum()}")
    logger.info(f"  不允许交易 (0): {(large_signals['trend_filter'] == 0).sum()}")

    logger.info("\n=== 中周期信号（入场确认）===")
    medium_signals = signals['medium']
    logger.info(f"入场信号统计:")
    logger.info(f"  做多信号 (1): {(medium_signals['entry_signal'] == 1).sum()}")
    logger.info(f"  做空信号 (-1): {(medium_signals['entry_signal'] == -1).sum()}")
    logger.info(f"  无信号 (0): {(medium_signals['entry_signal'] == 0).sum()}")

    logger.info("\n=== 小周期信号（精确执行）===")
    small_signals = signals['small']
    logger.info(f"执行信号统计:")
    logger.info(f"  做多执行 (1): {(small_signals['execution_signal'] == 1).sum()}")
    logger.info(f"  做空执行 (-1): {(small_signals['execution_signal'] == -1).sum()}")
    logger.info(f"  无执行 (0): {(small_signals['execution_signal'] == 0).sum()}")

    # 6. 显示最近的执行信号
    logger.info("\n=== 最近的执行信号 ===")
    exec_signals = small_signals[small_signals['execution_signal'] != 0]
    if len(exec_signals) > 0:
        for idx, row in exec_signals.tail(5).iterrows():
            direction = "做多" if row['execution_signal'] == 1 else "做空"
            logger.info(f"{idx}: {direction} @ {row.get('entry_price', 'N/A')}, "
                       f"止损: {row.get('stop_loss', 'N/A')}, "
                       f"止盈: {row.get('take_profit', 'N/A')}, "
                       f"盈亏比: {row.get('risk_reward_ratio', 'N/A'):.2f}")
    else:
        logger.info("暂无执行信号")

    logger.info("\n=== 测试完成 ===")
    return signals


if __name__ == '__main__':
    test_mtf_strategy()
