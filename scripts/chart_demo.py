#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
图表生成功能演示脚本
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from backend.core.chart_generator import StockChartGenerator, create_chart_generator


def generate_sample_data(n_days: int = 120, base_price: float = 15.0) -> pd.DataFrame:
    """生成示例数据"""
    np.random.seed(42)
    end_date = datetime.now()
    dates = [end_date - timedelta(days=i) for i in range(n_days, 0, -1)]

    # 生成带趋势和波动的价格
    trend = np.linspace(0, 1.5, n_days)  # 上升趋势
    noise = np.random.normal(0, 0.03, n_days)
    price_changes = 0.002 + trend * 0.001 + noise
    prices = base_price * (1 + price_changes).cumprod()

    # 生成OHLC
    opens = prices * (1 + np.random.normal(0, 0.008, n_days))
    highs = np.maximum(opens, prices) * (1 + np.random.uniform(0, 0.015, n_days))
    lows = np.minimum(opens, prices) * (1 - np.random.uniform(0, 0.015, n_days))
    closes = prices

    volumes = np.random.randint(500000, 15000000, n_days)

    df = pd.DataFrame({
        '开盘价': opens,
        '最高价': highs,
        '最低价': lows,
        '收盘价': closes,
        '成交量': volumes
    }, index=dates)

    return df


def main():
    print("=" * 70)
    print("              股票选股系统 - 图表生成演示")
    print("=" * 70)
    print()

    # 创建图表生成器
    print("[1/4] 初始化图表生成器...")
    chart_gen = create_chart_generator()

    if not chart_gen.is_available():
        print("\n错误: matplotlib 未安装，请先安装:")
        print("  pip install matplotlib")
        return

    print("OK 图表功能可用")
    print()

    # 生成数据
    print("[2/4] 生成示例数据...")
    data = generate_sample_data(n_days=120, base_price=15.0)
    print(f"OK 数据范围: {data.index[0].date()} 至 {data.index[-1].date()}")
    print(f"OK 数据条数: {len(data)}")
    print()

    # 生成单个图表
    print("[3/4] 生成单个图表...")
    output_dir = Path(__file__).parent.parent / "output" / "chart_demo"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("\n  1. 价格走势图...")
    fig1 = chart_gen.plot_price_chart(
        data,
        title="演示股票 - 价格走势图",
        save_path=output_dir / "01_price_chart.png"
    )

    print("  2. K线图...")
    fig2 = chart_gen.plot_candlestick_chart(
        data,
        title="演示股票 - K线图",
        save_path=output_dir / "02_candlestick.png"
    )

    print("  3. MACD指标图...")
    fig3 = chart_gen.plot_macd_chart(
        data,
        title="演示股票 - MACD指标",
        save_path=output_dir / "03_macd.png"
    )

    print("  4. KDJ指标图...")
    fig4 = chart_gen.plot_kdj_chart(
        data,
        title="演示股票 - KDJ指标",
        save_path=output_dir / "04_kdj.png"
    )

    print("  5. RSI指标图...")
    fig5 = chart_gen.plot_rsi_chart(
        data,
        title="演示股票 - RSI指标",
        save_path=output_dir / "05_rsi.png"
    )

    print("  6. BOLL布林带图...")
    fig6 = chart_gen.plot_boll_chart(
        data,
        title="演示股票 - 布林带指标",
        save_path=output_dir / "06_boll.png"
    )

    print("\n  7. 综合分析图表...")
    fig7 = chart_gen.plot_comprehensive_chart(
        data,
        title="演示股票 - 综合分析",
        save_path=output_dir / "07_comprehensive.png"
    )

    # 或者一键生成所有图表
    print("\n[4/4] 一键生成所有图表...")
    all_paths = chart_gen.generate_all_charts(
        data,
        output_dir=str(output_dir / "all_charts"),
        prefix="demo_stock"
    )

    chart_gen.close_all()

    print("\n" + "=" * 70)
    print("图表生成完成！")
    print("=" * 70)
    print(f"\n输出目录: {output_dir.absolute()}")
    print(f"\n生成的图表:")
    print("  01_price_chart.png          - 价格走势图")
    print("  02_candlestick.png          - K线图")
    print("  03_macd.png                 - MACD指标")
    print("  04_kdj.png                  - KDJ指标")
    print("  05_rsi.png                  - RSI指标")
    print("  06_boll.png                 - 布林带")
    print("  07_comprehensive.png        - 综合分析图")
    print("\n  all_charts/目录下有全套图表")


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

