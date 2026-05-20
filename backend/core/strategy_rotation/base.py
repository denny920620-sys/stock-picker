"""策略组合轮动基类和数据结构"""
import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime, date
from enum import Enum


class AllocationMethod(Enum):
    """资金分配方式"""
    EQUAL_WEIGHT = "equal_weight"
    SHARPE_OPTIMIZE = "sharpe_optimize"
    KELLY_CRITERION = "kelly_criterion"
    RISK_PARITY = "risk_parity"


class RotationTrigger(Enum):
    """轮动触发条件"""
    PERIODIC = "periodic"
    MARKET_STATE_CHANGE = "market_state_change"
    PERFORMANCE_THRESHOLD = "performance_threshold"


@dataclass
class StrategyPerformance:
    """策略绩效数据"""
    strategy_name: str
    total_return: float = 0.0
    annual_return: float = 0.0
    volatility: float = 0.0
    sharpe_ratio: float = 0.0
    max_drawdown: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    total_trades: int = 0
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    equity_curve: Optional[pd.Series] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'strategy_name': self.strategy_name,
            'total_return': self.total_return,
            'annual_return': self.annual_return,
            'volatility': self.volatility,
            'sharpe_ratio': self.sharpe_ratio,
            'max_drawdown': self.max_drawdown,
            'win_rate': self.win_rate,
            'profit_factor': self.profit_factor,
            'total_trades': self.total_trades,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None
        }


@dataclass
class AllocationResult:
    """资金分配结果"""
    allocations: Dict[str, float]  # strategy_name -> weight
    method: AllocationMethod
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def total_weight(self) -> float:
        return sum(self.allocations.values())

    def validate(self) -> bool:
        """验证分配结果"""
        return abs(self.total_weight - 1.0) < 0.001


@dataclass
class RotationDecision:
    """策略轮动决策"""
    timestamp: datetime
    active_strategies: List[str]
    previous_strategies: List[str]
    allocation: AllocationResult
    reason: str
    market_state: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def added_strategies(self) -> List[str]:
        return [s for s in self.active_strategies if s not in self.previous_strategies]

    @property
    def removed_strategies(self) -> List[str]:
        return [s for s in self.previous_strategies if s not in self.active_strategies]
