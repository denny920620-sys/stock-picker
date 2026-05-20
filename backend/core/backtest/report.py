"""回测报告生成模块"""
import pandas as pd
import numpy as np
from typing import Dict, Optional, List
from pathlib import Path
from datetime import datetime

try:
    import matplotlib.pyplot as plt
    import matplotlib
    matplotlib.use('Agg')  # 非交互式后端
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

from .engine import BacktestResult


class BacktestReport:
    """回测报告生成器"""

    def __init__(self, result: BacktestResult):
        """
        初始化报告生成器

        Args:
            result: 回测结果
        """
        self.result = result

    def generate_text_report(self) -> str:
        """
        生成文本报告

        Returns:
            文本报告
        """
        lines = []
        lines.append("=" * 70)
        lines.append("                       回测报告")
        lines.append("=" * 70)
        lines.append("")

        # 基本信息
        lines.append("【基本信息】")
        lines.append(f"初始资金: {self.result.initial_cash:,.2f} 元")
        lines.append(f"最终权益: {self.result.final_equity:,.2f} 元")
        lines.append(f"最终现金: {self.result.final_cash:,.2f} 元")
        lines.append("")

        # 收益指标
        lines.append("【收益指标】")
        lines.append(f"总收益率: {self.result.total_return:+.2%}")
        lines.append(f"年化收益率: {self.result.annual_return:+.2%}")
        lines.append("")

        # 风险指标
        lines.append("【风险指标】")
        lines.append(f"最大回撤: {self.result.max_drawdown:.2%}")
        lines.append(f"夏普比率: {self.result.sharpe_ratio:.2f}")
        lines.append(f"索提诺比率: {self.result.sortino_ratio:.2f}")
        lines.append(f"卡玛比率: {self.result.calmar_ratio:.2f}")
        lines.append("")

        # 交易统计
        lines.append("【交易统计】")
        lines.append(f"总交易次数: {self.result.total_trades}")
        lines.append(f"胜率: {self.result.win_rate:.2%}")
        lines.append(f"盈亏比: {self.result.profit_factor:.2f}")
        lines.append(f"平均盈利: {self.result.avg_win:,.2f} 元")
        lines.append(f"平均亏损: {self.result.avg_loss:,.2f} 元")
        lines.append("")

        # 交易明细
        lines.append("【交易明细】")
        sell_trades = [t for t in self.result.trades if t.direction == 'SELL']
        for i, trade in enumerate(sell_trades[-20:], 1):  # 最近20笔
            line = f"{i}. {trade.trade_time} {trade.stock_code} "
            line += f"盈亏: {trade.pnl:,.2f} ({trade.pnl_ratio:+.2%})"
            lines.append(line)

        if len(sell_trades) > 20:
            lines.append(f"... (共 {len(sell_trades)} 笔)")

        lines.append("")
        lines.append("=" * 70)

        return "\n".join(lines)

    def generate_plots(self, save_dir: Optional[Path] = None) -> Dict[str, any]:
        """
        生成可视化图表

        Args:
            save_dir: 保存目录，如果为None则不保存

        Returns:
            图典 {name: figure}
        """
        plots = {}

        if not MATPLOTLIB_AVAILABLE:
            print("警告: matplotlib 未安装，跳过图表生成")
            return plots

        # 1. 资金曲线图
        fig1 = self._plot_equity_curve()
        plots['equity_curve'] = fig1

        # 2. 回撤图
        fig2 = self._plot_drawdown()
        plots['drawdown'] = fig2

        # 3. 盈亏分布图
        if self.result.total_trades > 0:
            fig3 = self._plot_pnl_distribution()
            plots['pnl_distribution'] = fig3

        # 保存图片
        if save_dir:
            save_dir.mkdir(parents=True, exist_ok=True)
            for name, fig in plots.items():
                fig.savefig(save_dir / f'{name}.png', dpi=150, bbox_inches='tight')
                plt.close(fig)

        return plots

    def _plot_equity_curve(self) -> plt.Figure:
        """绘制资金曲线图"""
        fig, ax = plt.subplots(figsize=(12, 6))

        # 绘制资金曲线
        ax.plot(self.result.equity_curve.index, self.result.equity_curve.values,
               label='资金曲线', linewidth=2, color='#1f77b4')

        # 绘制初始资金线
        ax.axhline(y=self.result.initial_cash, color='r', linestyle='--',
                   label='初始资金', alpha=0.7)

        ax.set_title('资金曲线图', fontsize=14, fontweight='bold')
        ax.set_xlabel('日期', fontsize=12)
        ax.set_ylabel('资金', fontsize=12)
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3)

        # 格式化y轴为金额
        ax.yaxis.set_major_formatter(
            plt.FuncFormatter(lambda x, p: f'{x:,.0f}')
        )

        plt.tight_layout()
        return fig

    def _plot_drawdown(self) -> plt.Figure:
        """绘制回撤图"""
        fig, ax = plt.subplots(figsize=(12, 4))

        # 绘制回撤曲线
        ax.fill_between(self.result.drawdown_curve.index,
                       self.result.drawdown_curve.values, 0,
                       color='#ff4444', alpha=0.4, label='回撤')
        ax.plot(self.result.drawdown_curve.index, self.result.drawdown_curve.values,
               color='#cc0000', linewidth=1)

        ax.set_title('回撤图', fontsize=14, fontweight='bold')
        ax.set_xlabel('日期', fontsize=12)
        ax.set_ylabel('回撤', fontsize=12)
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3)

        # 格式化y轴为百分比
        ax.yaxis.set_major_formatter(
            plt.FuncFormatter(lambda x, p: f'{x:.1%}')
        )

        plt.tight_layout()
        return fig

    def _plot_pnl_distribution(self) -> plt.Figure:
        """绘制盈亏分布图"""
        sell_trades = [t for t in self.result.trades if t.direction == 'SELL']

        if not sell_trades:
            fig, ax = plt.subplots(figsize=(10, 6))
            ax.text(0.5, 0.5, '无交易记录', ha='center', va='center', fontsize=14)
            return fig

        pnl_ratios = [t.pnl_ratio for t in sell_trades if t.pnl_ratio is not None]

        fig, ax = plt.subplots(figsize=(10, 6))

        # 绘制直方图
        colors = ['#ff4444' if r < 0 else '#44aa44' for r in pnl_ratios]
        ax.bar(range(len(pnl_ratios)), pnl_ratios, color=colors, alpha=0.7)

        ax.axhline(y=0, color='black', linewidth=0.8)
        ax.set_title('每笔交易盈亏分布', fontsize=14, fontweight='bold')
        ax.set_xlabel('交易序号', fontsize=12)
        ax.set_ylabel('盈亏比例', fontsize=12)
        ax.grid(True, alpha=0.3, axis='y')

        # 格式化y轴为百分比
        ax.yaxis.set_major_formatter(
            plt.FuncFormatter(lambda x, p: f'{x:.1%}')
        )

        plt.tight_layout()
        return fig

    def save_full_report(self, output_dir: str, report_name: str = 'backtest_report'):
        """
        保存完整报告（文本+图片）

        Args:
            output_dir: 输出目录
            report_name: 报告名称
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # 保存文本报告
        text_report = self.generate_text_report()
        with open(output_path / f'{report_name}.txt', 'w', encoding='utf-8') as f:
            f.write(text_report)

        # 保存图表
        if MATPLOTLIB_AVAILABLE:
            self.generate_plots(output_path / 'plots')
        else:
            print("提示: 未安装 matplotlib，仅保存文本报告")

        print(f"报告已保存至: {output_path}")

