from typing import List
from datetime import datetime, date
import math
import pandas as pd

from backend.trading.models import Trade, Performance


class PerformanceAnalyzer:
    def __init__(self, initial_cash: float = 100000.0):
        self.initial_cash = initial_cash

    def calculate(self, trades: List[Trade]) -> Performance:
        if not trades:
            return Performance(snapshot_date=date.today().strftime('%Y-%m-%d'))

        sell_trades = [t for t in trades if t.direction == 'SELL' and t.pnl is not None]

        total_trades = len(sell_trades)
        win_trades = [t for t in sell_trades if t.pnl and t.pnl > 0]
        loss_trades = [t for t in sell_trades if t.pnl and t.pnl <= 0]

        win_count = len(win_trades)
        loss_count = len(loss_trades)

        win_rate = win_count / total_trades if total_trades > 0 else 0

        total_pnl = sum(t.pnl for t in sell_trades if t.pnl)
        total_pnl_ratio = total_pnl / self.initial_cash if self.initial_cash > 0 else 0

        avg_win = sum(t.pnl for t in win_trades) / win_count if win_count > 0 else 0
        avg_loss = sum(t.pnl for t in loss_trades) / loss_count if loss_count > 0 else 0

        total_win = sum(t.pnl for t in win_trades)
        total_loss = abs(sum(t.pnl for t in loss_trades)) if loss_trades else 0
        profit_factor = total_win / total_loss if total_loss > 0 else 0

        max_drawdown = self._calculate_max_drawdown(trades)
        sharpe_ratio = self._calculate_sharpe_ratio(sell_trades)

        return Performance(
            snapshot_date=date.today().strftime('%Y-%m-%d'),
            total_trades=total_trades,
            win_count=win_count,
            loss_count=loss_count,
            win_rate=win_rate,
            total_pnl=total_pnl,
            total_pnl_ratio=total_pnl_ratio,
            avg_win=avg_win,
            avg_loss=avg_loss,
            profit_factor=profit_factor,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe_ratio,
        )

    def _calculate_max_drawdown(self, trades: List[Trade]) -> float:
        """
        计算最大回撤（基于交易记录模拟资金曲线）

        Args:
            trades: 交易列表

        Returns:
            最大回撤
        """
        if len(trades) == 0:
            return 0.0

        # 按时间排序
        sorted_trades = sorted(trades, key=lambda t: t.trade_time)

        # 模拟资金曲线
        equity = [self.initial_cash]

        for trade in sorted_trades:
            if trade.direction == 'SELL' and trade.pnl is not None:
                new_equity = equity[-1] + trade.pnl
                equity.append(new_equity)

        if len(equity) < 2:
            return 0.0

        # 计算最大回撤
        equity_series = pd.Series(equity)
        rolling_max = equity_series.cummax()
        drawdown = (equity_series - rolling_max) / rolling_max

        return drawdown.min()

    def _calculate_sharpe_ratio(self, sell_trades: List[Trade], risk_free_rate: float = 0.03) -> float:
        if not sell_trades:
            return 0.0

        returns = [t.pnl_ratio for t in sell_trades if t.pnl_ratio]
        if not returns:
            return 0.0

        avg_return = sum(returns) / len(returns)
        if len(returns) < 2:
            return 0.0

        variance = sum((r - avg_return) ** 2 for r in returns) / (len(returns) - 1)
        std_dev = math.sqrt(variance) if variance > 0 else 0

        if std_dev == 0:
            return 0.0

        return (avg_return - risk_free_rate / 252) / std_dev * math.sqrt(252)

    def generate_text_report(self, perf: Performance, trades: List[Trade]) -> str:
        lines = []
        lines.append("=" * 60)
        lines.append("交易绩效报告")
        lines.append("=" * 60)
        lines.append(f"统计日期: {perf.snapshot_date}")
        lines.append("")
        lines.append("--- 交易统计 ---")
        lines.append(f"总交易次数: {perf.total_trades}")
        lines.append(f"盈利次数: {perf.win_count}")
        lines.append(f"亏损次数: {perf.loss_count}")
        lines.append(f"胜率: {perf.win_rate:.2%}")
        lines.append("")
        lines.append("--- 盈亏统计 ---")
        lines.append(f"总盈亏: {perf.total_pnl:.2f}")
        lines.append(f"总收益率: {perf.total_pnl_ratio:.2%}")
        lines.append(f"平均盈利: {perf.avg_win:.2f}")
        lines.append(f"平均亏损: {perf.avg_loss:.2f}")
        lines.append(f"盈亏比: {perf.profit_factor:.2f}")
        lines.append("")
        lines.append("--- 风险指标 ---")
        lines.append(f"最大回撤: {perf.max_drawdown:.2%}")
        lines.append(f"夏普比率: {perf.sharpe_ratio:.2f}")
        lines.append("")
        lines.append("--- 最近交易 ---")

        recent_trades = trades[:10]
        for i, trade in enumerate(recent_trades):
            line = f"{i+1}. {trade.trade_time.strftime('%Y-%m-%d')} {trade.stock_code} {trade.direction} "
            line += f"{trade.quantity}股 @{trade.price:.2f}"
            if trade.pnl is not None:
                line += f" 盈亏: {trade.pnl:.2f}({trade.pnl_ratio:.2%})"
            lines.append(line)

        lines.append("")
        lines.append("=" * 60)

        return "\n".join(lines)
