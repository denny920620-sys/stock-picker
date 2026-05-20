"""市场状态与策略轮动适配器"""
import pandas as pd
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum

from ..market_state import (
    MarketStateDetector,
    MarketRegime,
    MarketTrend,
    VolatilityRegime
)
from .base import StrategyPerformance


class StrategyCategory(Enum):
    """策略分类"""
    TREND = "trend"  # 趋势策略
    MEAN_REVERSION = "mean_reversion"  # 均值回归
    MOMENTUM = "momentum"  # 动量策略
    LOW_VOLATILITY = "low_vol"  # 低波策略
    SMALL_CAP = "small_cap"  # 小盘策略
    DEFENSIVE = "defensive"  # 防御策略


@dataclass
class StrategyMetadata:
    """策略元数据"""
    strategy_name: str
    category: StrategyCategory
    suitable_regimes: List[MarketRegime]
    suitable_trends: List[MarketTrend]
    suitable_volatility: List[VolatilityRegime]
    description: str = ""


class MarketStateStrategyAdapter:
    """
    市场状态策略适配器

    根据市场状态智能推荐和筛选策略
    """

    def __init__(self):
        self._strategies: Dict[str, StrategyMetadata] = {}
        self._detector = MarketStateDetector()

        # 默认策略-市场状态映射
        self._setup_default_mappings()

    def _setup_default_mappings(self):
        """设置默认的策略分类和市场状态适配"""
        defaults = [
            # 趋势策略 - 适合趋势市场
            StrategyMetadata(
                strategy_name="趋势策略",
                category=StrategyCategory.TREND,
                suitable_regimes=[MarketRegime.BULL, MarketRegime.BEAR],
                suitable_trends=[MarketTrend.STRONG_UP, MarketTrend.STRONG_DOWN, MarketTrend.UP_TREND, MarketTrend.DOWN_TREND],
                suitable_volatility=[VolatilityRegime.MEDIUM_VOLATILITY, VolatilityRegime.HIGH_VOLATILITY],
                description="适合明显趋势行情"
            ),
            # 均值回归 - 适合震荡市场
            StrategyMetadata(
                strategy_name="均值回归",
                category=StrategyCategory.MEAN_REVERSION,
                suitable_regimes=[MarketRegime.NEUTRAL, MarketRegime.BULL],
                suitable_trends=[MarketTrend.SIDEWAYS],
                suitable_volatility=[VolatilityRegime.LOW_VOLATILITY, VolatilityRegime.MEDIUM_VOLATILITY],
                description="适合震荡平衡行情"
            ),
            # 动量策略 - 适合牛市和强趋势
            StrategyMetadata(
                strategy_name="动量策略",
                category=StrategyCategory.MOMENTUM,
                suitable_regimes=[MarketRegime.BULL],
                suitable_trends=[MarketTrend.STRONG_UP, MarketTrend.UP_TREND],
                suitable_volatility=[VolatilityRegime.MEDIUM_VOLATILITY, VolatilityRegime.HIGH_VOLATILITY],
                description="适合上涨趋势行情"
            ),
            # 低波策略 - 适合高波动和熊市
            StrategyMetadata(
                strategy_name="低波策略",
                category=StrategyCategory.LOW_VOLATILITY,
                suitable_regimes=[MarketRegime.BEAR, MarketRegime.NEUTRAL],
                suitable_trends=[MarketTrend.STRONG_DOWN, MarketTrend.DOWN_TREND, MarketTrend.SIDEWAYS],
                suitable_volatility=[VolatilityRegime.HIGH_VOLATILITY, VolatilityRegime.MEDIUM_VOLATILITY],
                description="适合高波动和下跌防御"
            ),
            # 小盘策略 - 适合偏强市场
            StrategyMetadata(
                strategy_name="小盘策略",
                category=StrategyCategory.SMALL_CAP,
                suitable_regimes=[MarketRegime.BULL],
                suitable_trends=[MarketTrend.STRONG_UP, MarketTrend.UP_TREND],
                suitable_volatility=[VolatilityRegime.MEDIUM_VOLATILITY, VolatilityRegime.HIGH_VOLATILITY],
                description="适合风险偏好较强的市场"
            ),
        ]

        for meta in defaults:
            self._strategies[meta.strategy_name] = meta

    def register_strategy(self, metadata: StrategyMetadata):
        """注册策略元数据"""
        self._strategies[metadata.strategy_name] = metadata

    def analyze_market(self, df: pd.DataFrame) -> Dict[str, Any]:
        """分析市场状态"""
        return self._detector.get_full_summary(df)

    def filter_strategies_by_market(
        self,
        market_summary: Dict[str, Any],
        strategy_names: List[str]
    ) -> List[str]:
        """
        根据市场状态筛选适合的策略

        Args:
            market_summary: 市场状态分析结果
            strategy_names: 待筛选的策略名称列表

        Returns:
            筛选后的策略名称列表
        """
        if '当前状态' not in market_summary:
            return strategy_names

        state = market_summary['当前状态']
        regime_str = state.get('regime')
        trend_str = state.get('trend')
        volatility_str = state.get('volatility')

        # 解析为枚举
        regime = self._parse_enum(MarketRegime, regime_str)
        trend = self._parse_enum(MarketTrend, trend_str)
        volatility = self._parse_enum(VolatilityRegime, volatility_str)

        suitable = []
        for name in strategy_names:
            if name not in self._strategies:
                # 未注册的策略默认保留
                suitable.append(name)
                continue

            meta = self._strategies[name]

            # 检查是否适合当前市场状态
            regime_ok = not meta.suitable_regimes or regime in meta.suitable_regimes
            trend_ok = not meta.suitable_trends or trend in meta.suitable_trends
            vol_ok = not meta.suitable_volatility or volatility in meta.suitable_volatility

            if regime_ok and trend_ok and vol_ok:
                suitable.append(name)

        # 如果没有筛选出策略，返回原始列表
        return suitable if suitable else strategy_names

    def rank_strategies_by_fit(
        self,
        market_summary: Dict[str, Any],
        performances: Dict[str, StrategyPerformance]
    ) -> List[str]:
        """
        根据市场状态匹配度和绩效综合排名策略

        Args:
            market_summary: 市场状态分析结果
            performances: 策略绩效字典

        Returns:
            排名后的策略名称列表
        """
        state = market_summary.get('当前状态', {})
        regime_str = state.get('regime')
        trend_str = state.get('trend')
        volatility_str = state.get('volatility')

        regime = self._parse_enum(MarketRegime, regime_str)
        trend = self._parse_enum(MarketTrend, trend_str)
        volatility = self._parse_enum(VolatilityRegime, volatility_str)

        scores = {}
        for name, perf in performances.items():
            score = 0.0

            # 夏普比率占60%权重
            if hasattr(perf, 'sharpe_ratio'):
                score += perf.sharpe_ratio * 0.6

            # 市场状态匹配度占40%
            if name in self._strategies:
                meta = self._strategies[name]
                fit_score = 0.0

                if regime in meta.suitable_regimes:
                    fit_score += 0.15
                if trend in meta.suitable_trends:
                    fit_score += 0.15
                if volatility in meta.suitable_volatility:
                    fit_score += 0.10

                score += fit_score

            scores[name] = score

        # 按分数排序
        return sorted(scores.keys(), key=lambda x: scores[x], reverse=True)

    def get_strategy_advice(self, market_summary: Dict[str, Any]) -> Dict[str, Any]:
        """获取策略建议"""
        if '策略建议' in market_summary:
            return market_summary['策略建议']

        return {
            '适合的策略': ['趋势策略', '均值回归'],
            '风险提示': [],
            '仓位建议': '中等仓位'
        }

    def _parse_enum(self, enum_class, value_str: Optional[str]):
        """解析字符串为枚举"""
        if not value_str:
            return None

        for member in enum_class:
            if member.value == value_str:
                return member

        return None

    @property
    def available_strategies(self) -> List[str]:
        """获取所有已注册的策略"""
        return list(self._strategies.keys())

    def get_strategy_metadata(self, strategy_name: str) -> Optional[StrategyMetadata]:
        """获取策略元数据"""
        return self._strategies.get(strategy_name)
