#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
图表生成模块

提供股票行情和技术指标的可视化功能
支持多种图表类型：K线图、成交量、MACD、KDJ、RSI、BOLL等
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
from datetime import datetime

# 尝试导入matplotlib
try:
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    from matplotlib import gridspec
    import matplotlib
    matplotlib.use('Agg')  # 非交互式后端
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    print("提示: matplotlib 未安装，图表功能不可用")


class StockChartGenerator:
    """股票图表生成器"""

    def __init__(self, style: str = 'seaborn-v0_8', dpi: int = 120):
        """
        初始化图表生成器

        Args:
            style: matplotlib 样式
            dpi: 分辨率
        """
        self.style = style
        self.dpi = dpi
        self.figures: Dict[str, plt.Figure] = {}

        if MATPLOTLIB_AVAILABLE:
            plt.style.use(style)

    def is_available(self) -> bool:
        """检查图表功能是否可用"""
        return MATPLOTLIB_AVAILABLE

    def plot_price_chart(self, data: pd.DataFrame, title: str = "股票走势图",
                        show_ma: bool = True, ma_periods: List[int] = None,
                        save_path: Optional[Path] = None) -> plt.Figure:
        """
        绘制价格走势图（简单折线图）

        Args:
            data: 包含'收盘价'的DataFrame
            title: 图表标题
            show_ma: 是否显示均线
            ma_periods: 均线周期列表
            save_path: 保存路径

        Returns:
            Figure对象
        """
        if not MATPLOTLIB_AVAILABLE:
            raise RuntimeError("matplotlib 未安装，无法绘制图表")

        if ma_periods is None:
            ma_periods = [5, 10, 20, 60]

        fig, ax = plt.subplots(figsize=(14, 6))

        # 绘制收盘价
        ax.plot(data.index, data['收盘价'], label='收盘价', linewidth=2, color='#1f77b4', zorder=10)

        # 绘制均线
        if show_ma:
            colors = ['#ff7f0e', '#2ca02c', '#d62728', '#9467bd']
            for i, period in enumerate(ma_periods):
                if len(data) >= period:
                    ma = data['收盘价'].rolling(window=period).mean()
                    color = colors[i % len(colors)]
                    ax.plot(data.index, ma, label=f'MA{period}', linewidth=1.2, color=color, alpha=0.85)

        # 美化图表
        ax.set_title(title, fontsize=14, fontweight='bold', pad=15)
        ax.set_xlabel('日期', fontsize=11)
        ax.set_ylabel('价格', fontsize=11)
        ax.legend(loc='best', fontsize=9)
        ax.grid(True, alpha=0.3)

        # 日期格式化
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
        fig.autofmt_xdate()

        # 保存
        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')

        self.figures['price'] = fig
        return fig

    def plot_candlestick_chart(self, data: pd.DataFrame, title: str = "K线图",
                              show_ma: bool = True, ma_periods: List[int] = None,
                              save_path: Optional[Path] = None) -> plt.Figure:
        """
        绘制K线图（OHLC）

        Args:
            data: 包含'开盘价','最高价','最低价','收盘价'的DataFrame
            title: 图表标题
            show_ma: 是否显示均线
            ma_periods: 均线周期
            save_path: 保存路径

        Returns:
            Figure对象
        """
        if not MATPLOTLIB_AVAILABLE:
            raise RuntimeError("matplotlib 未安装，无法绘制图表")

        if ma_periods is None:
            ma_periods = [5, 20]

        fig = plt.figure(figsize=(14, 8))
        gs = gridspec.GridSpec(3, 1, height_ratios=[2, 1, 0.1], hspace=0.3)

        # 主图：K线
        ax1 = fig.add_subplot(gs[0])

        # 绘制K线
        width = 0.6
        up_color = '#ff4757'  # 红涨
        down_color = '#2ed573'  # 绿跌

        for idx in range(len(data)):
            row = data.iloc[idx]
            date = data.index[idx]

            # 上影线下影线
            ax1.plot([date, date], [row['最低价'], row['最高价']], color='black', linewidth=0.8)

            # K线实体
            if row['收盘价'] >= row['开盘价']:
                color = up_color
                body_low = row['开盘价']
                body_high = row['收盘价']
            else:
                color = down_color
                body_low = row['收盘价']
                body_high = row['开盘价']

            ax1.bar(date, body_high - body_low, bottom=body_low, width=width, color=color, alpha=0.9)

        # 绘制均线
        if show_ma:
            colors = ['#ffa502', '#3742fa']
            for i, period in enumerate(ma_periods):
                if len(data) >= period:
                    ma = data['收盘价'].rolling(window=period).mean()
                    ax1.plot(data.index, ma, label=f'MA{period}', linewidth=1.5, color=colors[i % len(colors)])

        ax1.set_title(title, fontsize=14, fontweight='bold', pad=15)
        ax1.set_ylabel('价格', fontsize=11)
        ax1.legend(loc='best', fontsize=9)
        ax1.grid(True, alpha=0.3)

        # 子图：成交量
        ax2 = fig.add_subplot(gs[1], sharex=ax1)
        volume_colors = [up_color if data['收盘价'].iloc[i] >= data['开盘价'].iloc[i] else down_color
                        for i in range(len(data))]
        ax2.bar(data.index, data['成交量'], width=width, color=volume_colors, alpha=0.7)
        ax2.set_ylabel('成交量', fontsize=11)
        ax2.grid(True, alpha=0.3, axis='y')

        # 日期格式化
        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
        fig.autofmt_xdate()

        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')

        self.figures['candlestick'] = fig
        return fig

    def plot_macd_chart(self, data: pd.DataFrame, title: str = "MACD指标",
                        save_path: Optional[Path] = None) -> plt.Figure:
        """
        绘制MACD指标图

        Args:
            data: 包含MACD指标数据的DataFrame
            title: 图表标题
            save_path: 保存路径

        Returns:
            Figure对象
        """
        if not MATPLOTLIB_AVAILABLE:
            raise RuntimeError("matplotlib 未安装，无法绘制图表")

        # 确保有MACD数据
        required_cols = ['DIF', 'DEA', 'MACD柱']
        if not all(col in data.columns for col in required_cols):
            # 如果没有，计算一下
            from backend.core.indicators import MACDIndicator
            macd = MACDIndicator()
            data = macd.calculate(data)

        fig = plt.figure(figsize=(14, 8))
        gs = gridspec.GridSpec(2, 1, height_ratios=[2, 1.2], hspace=0.3)

        # 主图：价格
        ax1 = fig.add_subplot(gs[0])
        ax1.plot(data.index, data['收盘价'], label='收盘价', linewidth=2, color='#1f77b4')
        ax1.set_title(title, fontsize=14, fontweight='bold', pad=15)
        ax1.set_ylabel('价格', fontsize=11)
        ax1.legend(loc='best', fontsize=9)
        ax1.grid(True, alpha=0.3)

        # 子图：MACD
        ax2 = fig.add_subplot(gs[1], sharex=ax1)

        # 绘制DIF和DEA
        ax2.plot(data.index, data['DIF'], label='DIF', linewidth=1.5, color='#1f77b4')
        ax2.plot(data.index, data['DEA'], label='DEA', linewidth=1.5, color='#ff7f0e')

        # 绘制MACD柱状图
        colors = ['#ff4757' if x >= 0 else '#2ed573' for x in data['MACD柱']]
        ax2.bar(data.index, data['MACD柱'], width=0.6, color=colors, alpha=0.7, label='MACD柱')

        ax2.axhline(y=0, color='black', linewidth=0.8, linestyle='--')
        ax2.set_ylabel('MACD', fontsize=11)
        ax2.legend(loc='best', fontsize=9)
        ax2.grid(True, alpha=0.3, axis='y')

        # 日期格式化
        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
        fig.autofmt_xdate()

        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')

        self.figures['macd'] = fig
        return fig

    def plot_kdj_chart(self, data: pd.DataFrame, title: str = "KDJ指标",
                       save_path: Optional[Path] = None) -> plt.Figure:
        """
        绘制KDJ指标图

        Args:
            data: KDJ数据
            title: 标题
            save_path: 保存路径

        Returns:
            Figure
        """
        if not MATPLOTLIB_AVAILABLE:
            raise RuntimeError("matplotlib 未安装，无法绘制图表")

        # 计算KDJ
        required_cols = ['K', 'D', 'J']
        if not all(col in data.columns for col in required_cols):
            from backend.core.indicators import KDJIndicator
            kdj = KDJIndicator()
            data = kdj.calculate(data)

        fig = plt.figure(figsize=(14, 8))
        gs = gridspec.GridSpec(2, 1, height_ratios=[2, 1.2], hspace=0.3)

        # 主图
        ax1 = fig.add_subplot(gs[0])
        ax1.plot(data.index, data['收盘价'], label='收盘价', linewidth=2, color='#1f77b4')
        ax1.set_title(title, fontsize=14, fontweight='bold', pad=15)
        ax1.set_ylabel('价格', fontsize=11)
        ax1.legend(loc='best', fontsize=9)
        ax1.grid(True, alpha=0.3)

        # KDJ
        ax2 = fig.add_subplot(gs[1], sharex=ax1)
        ax2.plot(data.index, data['K'], label='K', linewidth=1.5, color='#1f77b4')
        ax2.plot(data.index, data['D'], label='D', linewidth=1.5, color='#ff7f0e')
        ax2.plot(data.index, data['J'], label='J', linewidth=1.2, color='#2ca02c', alpha=0.8)

        # 超买超卖线
        ax2.axhline(y=80, color='#ff4757', linewidth=0.8, linestyle='--', label='超买线(80)')
        ax2.axhline(y=20, color='#2ed573', linewidth=0.8, linestyle='--', label='超卖线(20)')
        ax2.axhline(y=50, color='gray', linewidth=0.6, linestyle=':', alpha=0.6)

        ax2.set_ylim(-10, 110)
        ax2.set_ylabel('KDJ', fontsize=11)
        ax2.legend(loc='best', fontsize=9)
        ax2.grid(True, alpha=0.3, axis='y')

        # 日期格式化
        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
        fig.autofmt_xdate()

        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')

        self.figures['kdj'] = fig
        return fig

    def plot_rsi_chart(self, data: pd.DataFrame, title: str = "RSI指标",
                       save_path: Optional[Path] = None) -> plt.Figure:
        """绘制RSI"""
        if not MATPLOTLIB_AVAILABLE:
            raise RuntimeError("matplotlib 未安装，无法绘制图表")

        if 'RSI' not in data.columns:
            from backend.core.indicators import RSIIndicator
            rsi = RSIIndicator()
            data = rsi.calculate(data)

        fig = plt.figure(figsize=(14, 8))
        gs = gridspec.GridSpec(2, 1, height_ratios=[2, 1.2], hspace=0.3)

        ax1 = fig.add_subplot(gs[0])
        ax1.plot(data.index, data['收盘价'], label='收盘价', linewidth=2, color='#1f77b4')
        ax1.set_title(title, fontsize=14, fontweight='bold', pad=15)
        ax1.set_ylabel('价格', fontsize=11)
        ax1.legend(loc='best', fontsize=9)
        ax1.grid(True, alpha=0.3)

        ax2 = fig.add_subplot(gs[1], sharex=ax1)
        ax2.plot(data.index, data['RSI'], label='RSI(14)', linewidth=1.5, color='#9b59b6')
        ax2.axhline(y=70, color='#ff4757', linewidth=0.8, linestyle='--', label='超买线(70)')
        ax2.axhline(y=30, color='#2ed573', linewidth=0.8, linestyle='--', label='超卖线(30)')
        ax2.axhline(y=50, color='gray', linewidth=0.6, linestyle=':', alpha=0.6)
        ax2.set_ylim(0, 100)
        ax2.set_ylabel('RSI', fontsize=11)
        ax2.legend(loc='best', fontsize=9)
        ax2.grid(True, alpha=0.3, axis='y')

        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
        fig.autofmt_xdate()

        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')

        self.figures['rsi'] = fig
        return fig

    def plot_boll_chart(self, data: pd.DataFrame, title: str = "布林带指标",
                        save_path: Optional[Path] = None) -> plt.Figure:
        """绘制BOLL"""
        if not MATPLOTLIB_AVAILABLE:
            raise RuntimeError("matplotlib 未安装，无法绘制图表")

        required = ['BOLL中轨', 'BOLL上轨', 'BOLL下轨']
        if not all(col in data.columns for col in required):
            from backend.core.indicators import BollingerBandsIndicator
            boll = BollingerBandsIndicator()
            data = boll.calculate(data)

        fig, ax = plt.subplots(figsize=(14, 7))

        ax.plot(data.index, data['收盘价'], label='收盘价', linewidth=2, color='#1f77b4', zorder=10)
        ax.plot(data.index, data['BOLL中轨'], label='BOLL中轨', linewidth=1.5, color='#ffa502', linestyle='--')
        ax.plot(data.index, data['BOLL上轨'], label='BOLL上轨', linewidth=1.2, color='#ff4757', alpha=0.8)
        ax.plot(data.index, data['BOLL下轨'], label='BOLL下轨', linewidth=1.2, color='#2ed573', alpha=0.8)

        ax.fill_between(data.index, data['BOLL下轨'], data['BOLL上轨'], color='gray', alpha=0.1)

        ax.set_title(title, fontsize=14, fontweight='bold', pad=15)
        ax.set_xlabel('日期', fontsize=11)
        ax.set_ylabel('价格', fontsize=11)
        ax.legend(loc='best', fontsize=9)
        ax.grid(True, alpha=0.3)

        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
        fig.autofmt_xdate()

        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')

        self.figures['boll'] = fig
        return fig

    def plot_comprehensive_chart(self, data: pd.DataFrame, title: str = "综合分析图表",
                                 save_path: Optional[Path] = None) -> plt.Figure:
        """
        绘制综合图表：价格+成交量+MACD+KDJ

        Args:
            data: 数据
            title: 标题
            save_path: 保存

        Returns:
            Figure
        """
        if not MATPLOTLIB_AVAILABLE:
            raise RuntimeError("matplotlib 未安装，无法绘制图表")

        # 先计算所有需要的指标
        from backend.core.indicators import MACDIndicator, KDJIndicator
        data = MACDIndicator().calculate(data)
        data = KDJIndicator().calculate(data)

        fig = plt.figure(figsize=(16, 12))
        gs = gridspec.GridSpec(4, 1, height_ratios=[2.5, 1, 1.2, 1.2], hspace=0.35)

        # 1. 价格图
        ax1 = fig.add_subplot(gs[0])
        ax1.plot(data.index, data['收盘价'], label='收盘价', linewidth=2, color='#1f77b4')
        ma5 = data['收盘价'].rolling(5).mean()
        ma20 = data['收盘价'].rolling(20).mean()
        ax1.plot(data.index, ma5, label='MA5', linewidth=1.2, color='#ff7f0e', alpha=0.85)
        ax1.plot(data.index, ma20, label='MA20', linewidth=1.2, color='#2ca02c', alpha=0.85)
        ax1.set_title(title, fontsize=15, fontweight='bold', pad=15)
        ax1.set_ylabel('价格', fontsize=11)
        ax1.legend(loc='best', fontsize=9)
        ax1.grid(True, alpha=0.3)

        # 2. 成交量
        ax2 = fig.add_subplot(gs[1], sharex=ax1)
        colors = ['#ff4757' if data['收盘价'].iloc[i] >= data['开盘价'].iloc[i] else '#2ed573'
                 for i in range(len(data))]
        ax2.bar(data.index, data['成交量'], width=0.6, color=colors, alpha=0.7)
        ax2.set_ylabel('成交量', fontsize=11)
        ax2.grid(True, alpha=0.3, axis='y')

        # 3. MACD
        ax3 = fig.add_subplot(gs[2], sharex=ax1)
        ax3.plot(data.index, data['DIF'], label='DIF', linewidth=1.2, color='#1f77b4')
        ax3.plot(data.index, data['DEA'], label='DEA', linewidth=1.2, color='#ff7f0e')
        macd_colors = ['#ff4757' if x >= 0 else '#2ed573' for x in data['MACD柱']]
        ax3.bar(data.index, data['MACD柱'], width=0.6, color=macd_colors, alpha=0.6)
        ax3.axhline(y=0, color='black', linewidth=0.6, linestyle='--')
        ax3.set_ylabel('MACD', fontsize=11)
        ax3.legend(loc='best', fontsize=8)
        ax3.grid(True, alpha=0.3, axis='y')

        # 4. KDJ
        ax4 = fig.add_subplot(gs[3], sharex=ax1)
        ax4.plot(data.index, data['K'], label='K', linewidth=1.2, color='#1f77b4')
        ax4.plot(data.index, data['D'], label='D', linewidth=1.2, color='#ff7f0e')
        ax4.plot(data.index, data['J'], label='J', linewidth=1, color='#2ca02c', alpha=0.7)
        ax4.axhline(y=80, color='#ff4757', linewidth=0.6, linestyle='--')
        ax4.axhline(y=20, color='#2ed573', linewidth=0.6, linestyle='--')
        ax4.set_ylim(-10, 110)
        ax4.set_ylabel('KDJ', fontsize=11)
        ax4.legend(loc='best', fontsize=8)
        ax4.grid(True, alpha=0.3, axis='y')

        # 日期格式化
        ax4.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
        fig.autofmt_xdate()

        if save_path:
            fig.savefig(save_path, dpi=self.dpi, bbox_inches='tight')

        self.figures['comprehensive'] = fig
        return fig

    def generate_all_charts(self, data: pd.DataFrame, output_dir: str, prefix: str = 'stock') -> Dict[str, Path]:
        """
        生成所有图表并保存

        Args:
            data: 数据
            output_dir: 输出目录
            prefix: 文件名前缀

        Returns:
            保存的文件路径字典
        """
        if not MATPLOTLIB_AVAILABLE:
            print("警告: matplotlib 未安装，无法生成图表")
            return {}

        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        saved = {}

        try:
            print("  生成价格走势图...")
            fig_price = self.plot_price_chart(data, title=f"{prefix} - 价格走势")
            price_path = out_path / f"{prefix}_price.png"
            fig_price.savefig(price_path, dpi=self.dpi, bbox_inches='tight')
            saved['price'] = price_path
            plt.close(fig_price)

            print("  生成K线图...")
            fig_candle = self.plot_candlestick_chart(data, title=f"{prefix} - K线图")
            candle_path = out_path / f"{prefix}_candlestick.png"
            fig_candle.savefig(candle_path, dpi=self.dpi, bbox_inches='tight')
            saved['candlestick'] = candle_path
            plt.close(fig_candle)

            print("  生成MACD图...")
            fig_macd = self.plot_macd_chart(data, title=f"{prefix} - MACD指标")
            macd_path = out_path / f"{prefix}_macd.png"
            fig_macd.savefig(macd_path, dpi=self.dpi, bbox_inches='tight')
            saved['macd'] = macd_path
            plt.close(fig_macd)

            print("  生成KDJ图...")
            fig_kdj = self.plot_kdj_chart(data, title=f"{prefix} - KDJ指标")
            kdj_path = out_path / f"{prefix}_kdj.png"
            fig_kdj.savefig(kdj_path, dpi=self.dpi, bbox_inches='tight')
            saved['kdj'] = kdj_path
            plt.close(fig_kdj)

            print("  生成RSI图...")
            fig_rsi = self.plot_rsi_chart(data, title=f"{prefix} - RSI指标")
            rsi_path = out_path / f"{prefix}_rsi.png"
            fig_rsi.savefig(rsi_path, dpi=self.dpi, bbox_inches='tight')
            saved['rsi'] = rsi_path
            plt.close(fig_rsi)

            print("  生成BOLL图...")
            fig_boll = self.plot_boll_chart(data, title=f"{prefix} - 布林带指标")
            boll_path = out_path / f"{prefix}_boll.png"
            fig_boll.savefig(boll_path, dpi=self.dpi, bbox_inches='tight')
            saved['boll'] = boll_path
            plt.close(fig_boll)

            print("  生成综合图表...")
            fig_comp = self.plot_comprehensive_chart(data, title=f"{prefix} - 综合分析")
            comp_path = out_path / f"{prefix}_comprehensive.png"
            fig_comp.savefig(comp_path, dpi=self.dpi, bbox_inches='tight')
            saved['comprehensive'] = comp_path
            plt.close(fig_comp)

            print(f"\n所有图表已保存至: {out_path.absolute()}")

        except Exception as e:
            print(f"生成图表时出错: {e}")
            import traceback
            traceback.print_exc()

        return saved

    def close_all(self):
        """关闭所有图表，释放内存"""
        for fig in self.figures.values():
            plt.close(fig)
        self.figures.clear()


def create_chart_generator() -> StockChartGenerator:
    """便捷函数：创建图表生成器"""
    return StockChartGenerator()

