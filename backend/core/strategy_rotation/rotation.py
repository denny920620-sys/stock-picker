"""策略轮动引擎"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime, date, timedelta
from collections import deque

from .base import (
    StrategyPerformance,
    AllocationResult,
    RotationDecision,
    AllocationMethod,
    RotationTrigger
)
from .performance import StrategyPerformanceTracker
from .allocator import (
    CapitalAllocator,
    EqualWeightAllocator,
    SharpeOptimizerAllocator,
    KellyCriterionAllocator,
    create_allocator
)


class StrategyRotationEngine:
    """
    策略轮动引擎

    根据策略表现和市场状态动态调整策略组合
    """

    def __init__(self,
                 allocator: Optional[CapitalAllocator] = None,
                 rebalance_period: int = 20,
                 max_strategies: int = 5,
                 min_weight: float = 0.1):
        """
        初始化策略轮动引擎

        Args:
            allocator: 资金分配器（默认等权）
            rebalance_period: 调仓周期（交易日）
            max_strategies: 最大同时持仓策略数
            min_weight: 策略最小权重（小于则剔除）
        """
        self.allocator = allocator or EqualWeightAllocator(max_strategies=max_strategies)
        self.rebalance_period = rebalance_period
        self.max_strategies = max_strategies
        self.min_weight = min_weight

        self.performance_tracker = StrategyPerformanceTracker()
        self._strategy_pool: Dict[str, Any] = {}
        self._current_allocation: Optional[AllocationResult] = None
        self._current_strategies: List[str] = []
        self._rotation_history: List[RotationDecision] = []
        self._last_rebalance_date: Optional[date] = None
        self._market_state_filter: Optional[Callable] = None
        self._market_adapter: Optional[Any] = None  # MarketStateStrategyAdapter
        self._last_market_state: Optional[Dict[str, Any]] = None

    def register_strategy(self, strategy_name: str, strategy: Any = None,
                         equity_curve: Optional[pd.Series] = None) -> None:
        """
        注册策略到候选池

        Args:
            strategy_name: 策略名称
            strategy: 策略对象（可选）
            equity_curve: 策略历史权益曲线（可选）
        """
        self._strategy_pool[strategy_name] = strategy
        if equity_curve is not None:
            self.performance_tracker.add_strategy(strategy_name, equity_curve)

    def set_market_state_filter(self, filter_func) -> None:
        """
        设置市场状态过滤器

        Args:
            filter_func: 过滤函数，接收市场状态和策略列表，返回筛选后的策略列表
        """
        self._market_state_filter = filter_func

    def set_market_state_adapter(self, adapter: Any) -> None:
        """
        设置市场状态策略适配器

        Args:
            adapter: MarketStateStrategyAdapter实例
        """
        self._market_adapter = adapter

    def update_market_state(self, market_data: pd.DataFrame) -> Dict[str, Any]:
        """
        更新市场状态

        Args:
            market_data: 市场数据（K线）

        Returns:
            市场状态分析结果
        """
        if self._market_adapter:
            self._last_market_state = self._market_adapter.analyze_market(market_data)
            return self._last_market_state
        return {}

    def get_last_market_state(self) -> Optional[Dict[str, Any]]:
        """获取最新的市场状态"""
        return self._last_market_state

    def update_strategy_equity(self, strategy_name: str, equity_curve: pd.Series) -> None:
        """
        更新策略权益曲线

        Args:
            strategy_name: 策略名称
            equity_curve: 权益曲线
        """
        self.performance_tracker.add_strategy(strategy_name, equity_curve)

    def check_rebalance_needed(self, current_date: Optional[date] = None,
                               force: bool = False) -> bool:
        """
        检查是否需要调仓

        Args:
            current_date: 当前日期
            force: 是否强制调仓

        Returns:
            是否需要调仓
        """
        if force:
            return True

        if self._last_rebalance_date is None:
            return True

        if current_date is None:
            current_date = date.today()

        days_since = (current_date - self._last_rebalance_date).days
        return days_since >= self.rebalance_period

    def rebalance(self,
                  market_state: Optional[Dict] = None,
                  force: bool = False) -> Optional[RotationDecision]:
        """
        执行调仓

        Args:
            market_state: 市场状态
            force: 是否强制调仓

        Returns:
            轮动决策对象
        """
        # 检查是否需要调仓
        if not self.check_rebalance_needed(force=force):
            return None

        # 获取候选策略
        candidate_strategies = list(self._strategy_pool.keys())
        if not candidate_strategies:
            return None

        # 应用市场状态（使用适配器或过滤器）
        if self._market_adapter and market_state:
            # 使用市场状态适配器
            candidate_strategies = self._market_adapter.filter_strategies_by_market(
                market_state, candidate_strategies
            )
        elif self._market_state_filter and market_state:
            # 使用传统过滤器
            candidate_strategies = self._market_state_filter(
                market_state, candidate_strategies
            )

        if not candidate_strategies:
            return None

        # 计算策略绩效
        performances = self.performance_tracker.get_all_performances()

        # 只保留候选策略的绩效
        filtered_perfs = {
            name: perf for name, perf in performances.items()
            if name in candidate_strategies
        }

        if not filtered_perfs:
            return None

        # 根据市场适配器或纯绩效排序
        if self._market_adapter and market_state:
            # 使用市场状态匹配度+绩效综合排序
            sorted_names = self._market_adapter.rank_strategies_by_fit(
                market_state, filtered_perfs
            )
        else:
            # 纯绩效排序
            sorted_names = self.performance_tracker.rank_strategies(
                by='sharpe_ratio', ascending=False
            )
            sorted_names = [n for n in sorted_names if n in candidate_strategies]

        # 选择前N个策略
        selected_strategies = sorted_names[:self.max_strategies]

        if not selected_strategies:
            return None

        # 只使用选中策略的绩效
        selected_perfs = {name: filtered_perfs[name] for name in selected_strategies}

        # 资金分配
        allocation = self.allocator.allocate(selected_perfs)

        # 清理权重太小的策略
        final_allocations = {}
        final_strategies = []
        for name, weight in allocation.allocations.items():
            if weight >= self.min_weight:
                final_allocations[name] = weight
                final_strategies.append(name)

        if not final_strategies:
            return None

        # 重新归一化
        total_weight = sum(final_allocations.values())
        if total_weight > 0:
            final_allocations = {
                name: w / total_weight
                for name, w in final_allocations.items()
            }

        # 更新分配结果
        final_allocation = AllocationResult(
            allocations=final_allocations,
            method=allocation.method
        )

        # 创建轮动决策
        previous_strategies = self._current_strategies.copy()
        decision = RotationDecision(
            timestamp=datetime.now(),
            active_strategies=final_strategies,
            previous_strategies=previous_strategies,
            allocation=final_allocation,
            reason="定期调仓/绩效优化",
            market_state=market_state
        )

        # 更新当前状态
        self._current_allocation = final_allocation
        self._current_strategies = final_strategies
        self._last_rebalance_date = date.today()

        # 记录历史
        self._rotation_history.append(decision)

        return decision

    def get_current_allocation(self) -> Optional[AllocationResult]:
        """获取当前资金分配"""
        return self._current_allocation

    def get_current_strategies(self) -> List[str]:
        """获取当前活跃策略"""
        return self._current_strategies.copy()

    def get_rotation_history(self, limit: int = 10) -> List[RotationDecision]:
        """获取轮动历史"""
        return self._rotation_history[-limit:]

    def get_all_strategies(self) -> List[str]:
        """获取所有候选策略"""
        return list(self._strategy_pool.keys())

    def get_performance_comparison(self) -> pd.DataFrame:
        """获取策略绩效比较"""
        return self.performance_tracker.get_performance_comparison()


def create_rotation_engine(
    allocation_method: str = 'equal_weight',
    rebalance_period: int = 20,
    max_strategies: int = 5,
    **allocator_kwargs
) -> StrategyRotationEngine:
    """
    工厂函数：创建策略轮动引擎

    Args:
        allocation_method: 分配方法
        rebalance_period: 调仓周期
        max_strategies: 最大策略数
        **allocator_kwargs: 分配器参数

    Returns:
        策略轮动引擎
    """
    allocator = create_allocator(allocation_method, **allocator_kwargs)
    return StrategyRotationEngine(
        allocator=allocator,
        rebalance_period=rebalance_period,
        max_strategies=max_strategies
    )
