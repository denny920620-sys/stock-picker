"""策略绩效跟踪器"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime, date
from collections import defaultdict

from .base import StrategyPerformance


class StrategyPerformanceTracker:
    """
    策略绩效跟踪器

    跟踪多个策略的历史表现，计算各项绩效指标
    """

    def __init__(self, risk_free_rate: float = 0.03, annual_days: int = 252):
        """
        初始化绩效跟踪器

        Args:
            risk_free_rate: 无风险利率
            annual_days: 年化天数
        """
        self.risk_free_rate = risk_free_rate
        self.annual_days = annual_days
        self._equity_curves: Dict[str, pd.Series] = {}
        self._trade_records: Dict[str, List[Dict]] = defaultdict(list)
        self._performances: Dict[str, StrategyPerformance] = {}

    def add_strategy(self, strategy_name: str, equity_curve: pd.Series) -> None:
        """
        添加策略的权益曲线

        Args:
            strategy_name: 策略名称
            equity_curve: 权益曲线（时间索引，值为权益）
        """
        self._equity_curves[strategy_name] = equity_curve.copy()
        # 清除旧的绩效缓存
        if strategy_name in self._performances:
            del self._performances[strategy_name]

    def add_trades(self, strategy_name: str, trades: List[Dict]) -> None:
        """
        添加交易记录

        Args:
            strategy_name: 策略名称
            trades: 交易记录列表
        """
        self._trade_records[strategy_name].extend(trades)

    def calculate_performance(self, strategy_name: str) -> Optional[StrategyPerformance]:
        """
        计算单个策略的绩效

        Args:
            strategy_name: 策略名称

        Returns:
            策略绩效对象
        """
        if strategy_name not in self._equity_curves:
            return None

        equity = self._equity_curves[strategy_name]
        if len(equity) < 2:
            return None

        # 计算收益率
        returns = equity.pct_change().dropna()

        # 总收益率
        total_return = (equity.iloc[-1] / equity.iloc[0]) - 1

        # 年化收益率
        days = (equity.index[-1] - equity.index[0]).days
        if days > 0:
            annual_return = (1 + total_return) ** (self.annual_days / days) - 1
        else:
            annual_return = 0

        # 波动率（年化）
        volatility = returns.std() * np.sqrt(self.annual_days)

        # 夏普比率
        if volatility > 0:
            sharpe_ratio = (annual_return - self.risk_free_rate) / volatility
        else:
            sharpe_ratio = 0

        # 最大回撤
        cumulative = (1 + returns).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min()

        # 计算交易相关指标
        trades = self._trade_records.get(strategy_name, [])
        total_trades = len(trades)

        win_rate = 0.0
        profit_factor = 0.0

        if total_trades > 0:
            profits = []
            for trade in trades:
                pnl = trade.get('pnl', 0)
                profits.append(pnl)

            if profits:
                profits_arr = np.array(profits)
                wins = profits_arr[profits_arr > 0]
                losses = profits_arr[profits_arr <= 0]

                win_rate = len(wins) / len(profits_arr) if len(profits_arr) > 0 else 0

                if len(losses) > 0:
                    profit_factor = abs(wins.sum() / losses.sum()) if losses.sum() != 0 else 0
                else:
                    profit_factor = float('inf')

        # 创建绩效对象
        performance = StrategyPerformance(
            strategy_name=strategy_name,
            total_return=total_return,
            annual_return=annual_return,
            volatility=volatility,
            sharpe_ratio=sharpe_ratio,
            max_drawdown=max_drawdown,
            win_rate=win_rate,
            profit_factor=profit_factor,
            total_trades=total_trades,
            start_date=equity.index[0].date() if hasattr(equity.index[0], 'date') else None,
            end_date=equity.index[-1].date() if hasattr(equity.index[-1], 'date') else None,
            equity_curve=equity
        )

        self._performances[strategy_name] = performance
        return performance

    def calculate_all_performances(self) -> Dict[str, StrategyPerformance]:
        """
        计算所有策略的绩效

        Returns:
            策略名称到绩效对象的映射
        """
        for strategy_name in self._equity_curves:
            self.calculate_performance(strategy_name)
        return self._performances.copy()

    def get_performance(self, strategy_name: str) -> Optional[StrategyPerformance]:
        """
        获取策略绩效

        Args:
            strategy_name: 策略名称

        Returns:
            策略绩效对象（可能已缓存）
        """
        if strategy_name not in self._performances:
            return self.calculate_performance(strategy_name)
        return self._performances.get(strategy_name)

    def get_all_performances(self) -> Dict[str, StrategyPerformance]:
        """
        获取所有策略绩效

        Returns:
            策略名称到绩效对象的映射
        """
        # 确保所有绩效都已计算
        for strategy_name in self._equity_curves:
            if strategy_name not in self._performances:
                self.calculate_performance(strategy_name)
        return self._performances.copy()

    def get_strategy_names(self) -> List[str]:
        """
        获取所有策略名称

        Returns:
            策略名称列表
        """
        return list(self._equity_curves.keys())

    def get_performance_comparison(self) -> pd.DataFrame:
        """
        获取策略绩效比较DataFrame

        Returns:
            绩效比较表格
        """
        performances = self.get_all_performances()

        data = []
        for perf in performances.values():
            data.append({
                '策略': perf.strategy_name,
                '总收益率': perf.total_return,
                '年化收益率': perf.annual_return,
                '波动率': perf.volatility,
                '夏普比率': perf.sharpe_ratio,
                '最大回撤': perf.max_drawdown,
                '胜率': perf.win_rate,
                '盈亏比': perf.profit_factor,
                '交易次数': perf.total_trades
            })

        return pd.DataFrame(data).set_index('策略')

    def rank_strategies(self, by: str = 'sharpe_ratio', ascending: bool = False) -> List[str]:
        """
        对策略进行排名

        Args:
            by: 排名依据
            ascending: 是否升序

        Returns:
            排名后的策略名称列表
        """
        performances = self.get_all_performances()

        def get_key(perf: StrategyPerformance) -> float:
            key_map = {
                'sharpe_ratio': perf.sharpe_ratio,
                'total_return': perf.total_return,
                'annual_return': perf.annual_return,
                'volatility': perf.volatility,
                'max_drawdown': -perf.max_drawdown,  # 回撤越小越好
                'win_rate': perf.win_rate,
                'profit_factor': perf.profit_factor
            }
            return key_map.get(by, perf.sharpe_ratio)

        sorted_strategies = sorted(
            performances.values(),
            key=get_key,
            ascending=ascending
        )

        return [perf.strategy_name for perf in sorted_strategies]
