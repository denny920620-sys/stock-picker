"""资金分配器"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from abc import ABC, abstractmethod

from .base import (
    AllocationResult,
    AllocationMethod,
    StrategyPerformance
)


class CapitalAllocator(ABC):
    """资金分配器基类"""

    @abstractmethod
    def allocate(self, performances: Dict[str, StrategyPerformance]) -> AllocationResult:
        """
        根据策略绩效分配资金

        Args:
            performances: 策略名称到绩效对象的映射

        Returns:
            资金分配结果
        """
        pass


class EqualWeightAllocator(CapitalAllocator):
    """等权重分配器"""

    def __init__(self, max_strategies: Optional[int] = None):
        """
        初始化等权重分配器

        Args:
            max_strategies: 最大同时持仓策略数（None表示不限）
        """
        self.max_strategies = max_strategies

    def allocate(self, performances: Dict[str, StrategyPerformance]) -> AllocationResult:
        if not performances:
            return AllocationResult(
                allocations={},
                method=AllocationMethod.EQUAL_WEIGHT
            )

        # 筛选策略
        strategy_names = list(performances.keys())
        if self.max_strategies and len(strategy_names) > self.max_strategies:
            # 简单排序，选择夏普比率最高的
            sorted_strategies = sorted(
                strategy_names,
                key=lambda s: performances[s].sharpe_ratio,
                reverse=True
            )
            strategy_names = sorted_strategies[:self.max_strategies]

        n = len(strategy_names)
        weight = 1.0 / n if n > 0 else 0

        allocations = {name: weight for name in strategy_names}

        return AllocationResult(
            allocations=allocations,
            method=AllocationMethod.EQUAL_WEIGHT
        )


class SharpeOptimizerAllocator(CapitalAllocator):
    """基于夏普比率的优化分配器"""

    def __init__(self,
                 min_weight: float = 0.0,
                 max_weight: float = 0.5,
                 top_k: Optional[int] = None):
        """
        初始化夏普优化分配器

        Args:
            min_weight: 单个策略最小权重
            max_weight: 单个策略最大权重
            top_k: 只考虑前K个策略
        """
        self.min_weight = min_weight
        self.max_weight = max_weight
        self.top_k = top_k

    def allocate(self, performances: Dict[str, StrategyPerformance]) -> AllocationResult:
        if not performances:
            return AllocationResult(
                allocations={},
                method=AllocationMethod.SHARPE_OPTIMIZE
            )

        # 筛选策略
        strategy_names = list(performances.keys())

        if self.top_k and len(strategy_names) > self.top_k:
            sorted_strategies = sorted(
                strategy_names,
                key=lambda s: performances[s].sharpe_ratio,
                reverse=True
            )
            strategy_names = sorted_strategies[:self.top_k]

        # 计算夏普比率
        sharpes = {name: max(0, performances[name].sharpe_ratio) for name in strategy_names}
        total_sharpe = sum(sharpes.values())

        allocations = {}
        if total_sharpe > 0:
            # 按夏普比率加权
            for name in strategy_names:
                weight = sharpes[name] / total_sharpe
                # 限制权重范围
                weight = max(self.min_weight, min(self.max_weight, weight))
                allocations[name] = weight
        else:
            # 如果夏普比率都非正，等权分配
            n = len(strategy_names)
            weight = 1.0 / n if n > 0 else 0
            allocations = {name: weight for name in strategy_names}

        # 重新归一化
        total = sum(allocations.values())
        if total > 0:
            allocations = {name: w / total for name, w in allocations.items()}

        return AllocationResult(
            allocations=allocations,
            method=AllocationMethod.SHARPE_OPTIMIZE
        )


class KellyCriterionAllocator(CapitalAllocator):
    """凯利公式分配器"""

    def __init__(self,
                 max_weight: float = 0.3,
                 top_k: Optional[int] = None,
                 half_kelly: bool = True):
        """
        初始化凯利公式分配器

        Args:
            max_weight: 单个策略最大权重
            top_k: 只考虑前K个策略
            half_kelly: 是否使用半凯利（降低风险）
        """
        self.max_weight = max_weight
        self.top_k = top_k
        self.half_kelly = half_kelly

    def allocate(self, performances: Dict[str, StrategyPerformance]) -> AllocationResult:
        if not performances:
            return AllocationResult(
                allocations={},
                method=AllocationMethod.KELLY_CRITERION
            )

        # 筛选策略
        strategy_names = list(performances.keys())

        if self.top_k and len(strategy_names) > self.top_k:
            sorted_strategies = sorted(
                strategy_names,
                key=lambda s: performances[s].sharpe_ratio,
                reverse=True
            )
            strategy_names = sorted_strategies[:self.top_k]

        allocations = {}
        for name in strategy_names:
            perf = performances[name]

            # 凯利公式: K = W - (1-W)/L
            if perf.win_rate > 0 and perf.profit_factor > 0:
                win_rate = perf.win_rate
                loss_rate = 1 - win_rate
                # 盈亏比
                odd = perf.profit_factor if perf.profit_factor not in (0, float('inf')) else 1

                if win_rate < 1 and odd > 0:
                    kelly = win_rate - loss_rate / odd
                else:
                    kelly = 0
            else:
                kelly = 0

            # 限制凯利值为非负
            kelly = max(0, kelly)

            # 半凯利
            if self.half_kelly:
                kelly = kelly * 0.5

            # 限制单个策略最大权重
            kelly = min(self.max_weight, kelly)

            allocations[name] = kelly

        # 归一化
        total = sum(allocations.values())
        if total > 0:
            allocations = {name: w / total for name, w in allocations.items()}
        elif strategy_names:
            # 如果凯利计算结果都为0，等权分配
            n = len(strategy_names)
            weight = 1.0 / n
            allocations = {name: weight for name in strategy_names}

        return AllocationResult(
            allocations=allocations,
            method=AllocationMethod.KELLY_CRITERION
        )


def create_allocator(method: str, **kwargs) -> CapitalAllocator:
    """
    工厂函数：创建资金分配器

    Args:
        method: 分配方法名称
        **kwargs: 分配器参数

    Returns:
        资金分配器实例
    """
    method_map = {
        'equal_weight': EqualWeightAllocator,
        'sharpe_optimize': SharpeOptimizerAllocator,
        'kelly_criterion': KellyCriterionAllocator
    }

    if method not in method_map:
        raise ValueError(f"未知分配方法: {method}")

    return method_map[method](**kwargs)
