"""回测统计指标模块"""
import pandas as pd
import numpy as np
from typing import List, Optional
from datetime import datetime, date
import math


class BacktestStats:
    """回测统计指标计算"""

    @staticmethod
    def calculate_max_drawdown(equity_curve: pd.Series) -> float:
        """
        计算最大回撤

        Args:
            equity_curve: 资金曲线

        Returns:
            最大回撤（负数，如-0.2表示最大回撤20%）
        """
        if len(equity_curve) == 0:
            return 0.0

        rolling_max = equity_curve.cummax()
        drawdown = (equity_curve - rolling_max) / rolling_max
        return drawdown.min()

    @staticmethod
    def calculate_annual_return(equity_curve: pd.Series, periods_per_year: int = 252) -> float:
        """
        计算年化收益率

        Args:
            equity_curve: 资金曲线
            periods_per_year: 一年的交易周期数

        Returns:
            年化收益率
        """
        if len(equity_curve) < 2:
            return 0.0

        total_return = (equity_curve.iloc[-1] / equity_curve.iloc[0]) - 1
        n_periods = len(equity_curve)

        if n_periods == 0:
            return 0.0

        annual_return = (1 + total_return) ** (periods_per_year / n_periods) - 1
        return annual_return

    @staticmethod
    def calculate_volatility(returns: pd.Series, periods_per_year: int = 252) -> float:
        """
        计算年化波动率

        Args:
            returns: 收益率序列
            periods_per_year: 一年的交易周期数

        Returns:
            年化波动率
        """
        if len(returns) < 2:
            return 0.0

        return returns.std() * math.sqrt(periods_per_year)

    @staticmethod
    def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.03,
                               periods_per_year: int = 252) -> float:
        """
        计算夏普比率

        Args:
            returns: 收益率序列
            risk_free_rate: 无风险利率
            periods_per_year: 一年的交易周期数

        Returns:
            夏普比率
        """
        if len(returns) < 2:
            return 0.0

        excess_returns = returns - (risk_free_rate / periods_per_year)
        volatility = returns.std() * math.sqrt(periods_per_year)

        if volatility == 0:
            return 0.0

        sharpe = (excess_returns.mean() * periods_per_year) / volatility
        return sharpe

    @staticmethod
    def calculate_sortino_ratio(returns: pd.Series, risk_free_rate: float = 0.03,
                                periods_per_year: int = 252) -> float:
        """
        计算索提诺比率（只考虑下行风险）

        Args:
            returns: 收益率序列
            risk_free_rate: 无风险利率
            periods_per_year: 一年的交易周期数

        Returns:
            索提诺比率
        """
        if len(returns) < 2:
            return 0.0

        excess_returns = returns - (risk_free_rate / periods_per_year)
        downside_returns = returns.where(returns < 0, 0)
        downside_volatility = downside_returns.std() * math.sqrt(periods_per_year)

        if downside_volatility == 0:
            return 0.0

        sortino = (excess_returns.mean() * periods_per_year) / downside_volatility
        return sortino

    @staticmethod
    def calculate_calmar_ratio(equity_curve: pd.Series, periods_per_year: int = 252) -> float:
        """
        计算卡玛比率（年化收益率/最大回撤绝对值）

        Args:
            equity_curve: 资金曲线
            periods_per_year: 一年的交易周期数

        Returns:
            卡玛比率
        """
        if len(equity_curve) < 2:
            return 0.0

        annual_return = BacktestStats.calculate_annual_return(equity_curve, periods_per_year)
        max_drawdown = BacktestStats.calculate_max_drawdown(equity_curve)

        if max_drawdown == 0:
            return 0.0

        calmar = annual_return / abs(max_drawdown)
        return calmar

    @staticmethod
    def calculate_win_rate(trades: List) -> float:
        """
        计算胜率

        Args:
            trades: 交易列表，每个交易需要有pnl字段

        Returns:
            胜率（0-1之间）
        """
        if len(trades) == 0:
            return 0.0

        closed_trades = [t for t in trades if hasattr(t, 'pnl') and t.pnl is not None]
        if len(closed_trades) == 0:
            return 0.0

        win_trades = [t for t in closed_trades if t.pnl > 0]
        return len(win_trades) / len(closed_trades)

    @staticmethod
    def calculate_profit_factor(trades: List) -> float:
        """
        计算盈亏比

        Args:
            trades: 交易列表

        Returns:
            盈亏比（总盈利/总亏损绝对值）
        """
        if len(trades) == 0:
            return 0.0

        closed_trades = [t for t in trades if hasattr(t, 'pnl') and t.pnl is not None]
        if len(closed_trades) == 0:
            return 0.0

        total_profit = sum(t.pnl for t in closed_trades if t.pnl > 0)
        total_loss = abs(sum(t.pnl for t in closed_trades if t.pnl < 0))

        if total_loss == 0:
            return float('inf') if total_profit > 0 else 0.0

        return total_profit / total_loss

    @staticmethod
    def calculate_avg_win_loss(trades: List) -> tuple:
        """
        计算平均盈利和平均亏损

        Args:
            trades: 交易列表

        Returns:
            (平均盈利, 平均亏损)
        """
        if len(trades) == 0:
            return 0.0, 0.0

        closed_trades = [t for t in trades if hasattr(t, 'pnl') and t.pnl is not None]
        if len(closed_trades) == 0:
            return 0.0, 0.0

        win_trades = [t for t in closed_trades if t.pnl > 0]
        loss_trades = [t for t in closed_trades if t.pnl < 0]

        avg_win = sum(t.pnl for t in win_trades) / len(win_trades) if win_trades else 0.0
        avg_loss = sum(t.pnl for t in loss_trades) / len(loss_trades) if loss_trades else 0.0

        return avg_win, avg_loss

