"""策略组合轮动模块"""

from .base import StrategyPerformance, AllocationResult, RotationDecision
from .performance import StrategyPerformanceTracker
from .allocator import (
    CapitalAllocator,
    EqualWeightAllocator,
    SharpeOptimizerAllocator,
    KellyCriterionAllocator
)
from .rotation import StrategyRotationEngine
from .market_state_adapter import (
    MarketStateStrategyAdapter,
    StrategyMetadata,
    StrategyCategory
)

__all__ = [
    'StrategyPerformance',
    'AllocationResult',
    'RotationDecision',
    'StrategyPerformanceTracker',
    'CapitalAllocator',
    'EqualWeightAllocator',
    'SharpeOptimizerAllocator',
    'KellyCriterionAllocator',
    'StrategyRotationEngine',
    'MarketStateStrategyAdapter',
    'StrategyMetadata',
    'StrategyCategory'
]
