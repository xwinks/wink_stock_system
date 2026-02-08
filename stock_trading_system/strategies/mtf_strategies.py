"""
具体的多周期交易策略实现

提供预配置的多周期策略：
1. MTFPullbackStrategy - 回调入场策略
2. MTFResonanceStrategy - 多指标共振策略
3. MTFTimeFrameResonanceStrategy - 周期共振策略
4. MTFPatternStrategy - 形态确认策略
"""

from stock_trading_system.strategies.multi_timeframe_strategy import MultiTimeFrameStrategy
import logging

logger = logging.getLogger(__name__)


class MTFPullbackStrategy(MultiTimeFrameStrategy):
    """
    多周期回调入场策略

    配置：
    - 大周期：日线趋势过滤
    - 中周期：4小时回调入场
    - 小周期：5分钟精确执行

    适合：趋势明确的市场环境
    """

    def __init__(self, params=None):
        """初始化回调入场策略"""
        default_params = {
            'large_timeframe': 'daily',
            'medium_timeframe': '4h',
            'small_timeframe': '5min',
            'trend_filter': 'multi',
            'entry_confirmation': 'pullback',  # 回调入场
            'risk_ratio': 2.0,
            'position_size': 0.1,
        }

        if params:
            default_params.update(params)

        super().__init__(default_params)
        logger.info(f"初始化多周期回调入场策略: {self.params}")


class MTFResonanceStrategy(MultiTimeFrameStrategy):
    """
    多周期多指标共振策略

    配置：
    - 大周期：日线趋势过滤
    - 中周期：4小时多指标共振
    - 小周期：5分钟精确执行

    适合：需要多重确认的稳健交易
    """

    def __init__(self, params=None):
        """初始化多指标共振策略"""
        default_params = {
            'large_timeframe': 'daily',
            'medium_timeframe': '4h',
            'small_timeframe': '5min',
            'trend_filter': 'multi',
            'entry_confirmation': 'resonance',  # 多指标共振
            'risk_ratio': 2.0,
            'position_size': 0.1,
        }

        if params:
            default_params.update(params)

        super().__init__(default_params)
        logger.info(f"初始化多周期多指标共振策略: {self.params}")


class MTFTimeFrameResonanceStrategy(MultiTimeFrameStrategy):
    """
    多周期周期共振策略

    配置：
    - 大周期：日线趋势过滤
    - 中周期：4小时和1小时周期共振
    - 小周期：5分钟精确执行

    适合：多周期趋势一致时的交易机会
    """

    def __init__(self, params=None):
        """初始化周期共振策略"""
        default_params = {
            'large_timeframe': 'daily',
            'medium_timeframe': '4h',
            'small_timeframe': '5min',
            'trend_filter': 'multi',
            'entry_confirmation': 'timeframe',  # 周期共振
            'risk_ratio': 2.0,
            'position_size': 0.1,
        }

        if params:
            default_params.update(params)

        super().__init__(default_params)
        logger.info(f"初始化多周期周期共振策略: {self.params}")


class MTFPatternStrategy(MultiTimeFrameStrategy):
    """
    多周期形态确认策略

    配置：
    - 大周期：日线趋势过滤
    - 中周期：4小时形态确认
    - 小周期：5分钟精确执行

    适合：整理形态突破后的交易
    """

    def __init__(self, params=None):
        """初始化形态确认策略"""
        default_params = {
            'large_timeframe': 'daily',
            'medium_timeframe': '4h',
            'small_timeframe': '5min',
            'trend_filter': 'multi',
            'entry_confirmation': 'pattern',  # 形态确认
            'risk_ratio': 2.0,
            'position_size': 0.1,
        }

        if params:
            default_params.update(params)

        super().__init__(default_params)
        logger.info(f"初始化多周期形态确认策略: {self.params}")


class MTFConservativeStrategy(MultiTimeFrameStrategy):
    """
    保守型多周期策略

    配置：
    - 大周期：周线趋势过滤（更长周期）
    - 中周期：日线回调入场
    - 小周期：1小时精确执行
    - 更高的盈亏比要求（3:1）
    - 更小的仓位（5%）

    适合：风险厌恶型交易者
    """

    def __init__(self, params=None):
        """初始化保守型策略"""
        default_params = {
            'large_timeframe': 'weekly',
            'medium_timeframe': 'daily',
            'small_timeframe': '1h',
            'trend_filter': 'multi',
            'entry_confirmation': 'pullback',
            'risk_ratio': 3.0,  # 更高的盈亏比
            'position_size': 0.05,  # 更小的仓位
        }

        if params:
            default_params.update(params)

        super().__init__(default_params)
        logger.info(f"初始化保守型多周期策略: {self.params}")


class MTFAggressiveStrategy(MultiTimeFrameStrategy):
    """
    激进型多周期策略

    配置：
    - 大周期：日线趋势过滤
    - 中周期：1小时多指标共振
    - 小周期：5分钟精确执行
    - 较低的盈亏比要求（1.5:1）
    - 较大的仓位（20%）
    - 分批建仓（3批）

    适合：风险承受能力强的交易者
    """

    def __init__(self, params=None):
        """初始化激进型策略"""
        default_params = {
            'large_timeframe': 'daily',
            'medium_timeframe': '1h',
            'small_timeframe': '5min',
            'trend_filter': 'multi',
            'entry_confirmation': 'resonance',
            'risk_ratio': 1.5,  # 较低的盈亏比
            'position_size': 0.2,  # 较大的仓位
        }

        if params:
            default_params.update(params)

        super().__init__(default_params)
        logger.info(f"初始化激进型多周期策略: {self.params}")
