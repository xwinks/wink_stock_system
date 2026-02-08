"""
策略模块

提供交易策略的基类、注册中心和具体策略实现。
"""

from .registry import (
    STRATEGY_REGISTRY,
    register_strategy,
    get_strategy,
    list_strategies
)

# 多周期策略模块
from .multi_timeframe_strategy import (
    MultiTimeFrameStrategy,
    align_timeframes
)

from .trend_filter import (
    TrendFilter,
    AdvancedTrendFilter
)

from .entry_confirmation import (
    EntryConfirmation,
    PullbackEntry,
    ResonanceEntry,
    TimeFrameResonanceEntry,
    PatternEntry,
    create_entry_confirmation
)

from .precision_executor import (
    PrecisionExecutor,
    ExecutionManager
)

# 具体的多周期策略实现
from .mtf_strategies import (
    MTFPullbackStrategy,
    MTFResonanceStrategy,
    MTFTimeFrameResonanceStrategy,
    MTFPatternStrategy,
    MTFConservativeStrategy,
    MTFAggressiveStrategy
)

__all__ = [
    'STRATEGY_REGISTRY',
    'register_strategy',
    'get_strategy',
    'list_strategies',
    # Multi-timeframe strategy
    'MultiTimeFrameStrategy',
    'align_timeframes',
    # Trend filtering
    'TrendFilter',
    'AdvancedTrendFilter',
    # Entry confirmation
    'EntryConfirmation',
    'PullbackEntry',
    'ResonanceEntry',
    'TimeFrameResonanceEntry',
    'PatternEntry',
    'create_entry_confirmation',
    # Precision execution
    'PrecisionExecutor',
    'ExecutionManager',
    # Concrete MTF strategies
    'MTFPullbackStrategy',
    'MTFResonanceStrategy',
    'MTFTimeFrameResonanceStrategy',
    'MTFPatternStrategy',
    'MTFConservativeStrategy',
    'MTFAggressiveStrategy',
]
