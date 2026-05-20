#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
回测演示脚本

演示如何使用回测模块进行策略回测
"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from backend.core.backtest import (
    BacktestEngine,
    BacktestReport,
    BacktestStats
)
from backend.core.strategies.example_strategy import (
    MACDKDJStrategy,
    SimpleMovingAverageStrategy
)
from backend.core.indicators import create_indicator_manager


def generate_sample_data(n_days: int = 250, base_price: float = 10.0) -> pd.DataFrame:
    """
    生成示例数据（随机漫步+趋势）

    Args:
        n_days: 天数
        base_price: 基准价格

    Returns:
        包含OHLCV数据的DataFrame
    """
    np.random.seed(42)  # 固定种子以便复现

    # 生成日期
    end_date = datetime.now()
    dates = [end_date - timedelta(days=i) for i in range(n_days, 0, -1)]

    # 生成价格（随机漫步+轻微上升趋势）
    returns = np.random.normal(0.001, 0.02, n_days)
    prices = base_price * (1 + returns).cumprod()

    # 生成OHLC
    opens = prices * (1 + np.random.normal(0, 0.005, n_days))
    highs = np.maximum(opens, prices) * (1 + np.random.uniform(0, 0.01, n_days))
    lows = np.minimum(opens, prices) * (1 - np.random.uniform(0, 0.01, n_days))
    closes = prices

    # 生成成交量
    volumes = np.random.randint(1000000, 10000000, n_days)

    # 创建DataFrame
    df = pd.DataFrame({
        '日期': dates,
        '开盘价': opens,
        '最高价': highs,
        '最低价': lows,
        '收盘价': closes,
        '成交量': volumes
    })
    df.set_index('日期', inplace=True)

    return df


def demo_backtest():
    """演示回测"""
    print("=" * 70)
    print("                股票选股系统 - 回测演示")
    print("=" * 70)
    print()

    # 1. 生成示例数据
    print("【1/5】生成示例数据...")
    data = generate_sample_data(n_days=250, base_price=10.0)
    print(f"数据范围: {data.index[0].date()} 至 {data.index[-1].date()}")
    print(f"数据条数: {len(data)}")
    print()

    # 2. 初始化策略
    print("【2/5】初始化策略...")

    # 策略1: MACD+KDJ策略
    strategy_macd_kdj = MACDKDJStrategy()
    print("策略A: MACD+KDJ 策略")

    # 策略2: 均线策略
    strategy_sma = SimpleMovingAverageStrategy(short_period=5, long_period=20)
    print("策略B: 均线策略 (5日/20日)")
    print()

    # 3. 回测 - 策略A
    print("【3/5】运行回测 - 策略A (MACD+KDJ)...")
    engine = BacktestEngine(
        initial_cash=100000.0,
        commission_rate=0.0003,
        slippage=0.001
    )

    result = engine.run_single_stock(
        data=data,
        strategy=strategy_macd_kdj,
        stock_code='DEMO',
        stock_name='演示股票'
    )

    print("回测完成！")
    print()

    # 4. 生成报告
    print("【4/5】生成回测报告...")
    report = BacktestReport(result)

    # 打印文本报告
    text_report = report.generate_text_report()
    print(text_report)
    print()

    # 5. 保存报告
    print("【5/5】保存报告...")
    output_dir = Path(__file__).parent.parent / 'output' / 'backtest_demo'
    report.save_full_report(str(output_dir), 'macd_kdj_backtest')
    print()

    # 对比策略B
    print("-" * 70)
    print("对比策略B (均线策略)...")
    print()

    engine.reset()
    result_sma = engine.run_single_stock(
        data=data,
        strategy=strategy_sma,
        stock_code='DEMO',
        stock_name='演示股票'
    )

    report_sma = BacktestReport(result_sma)
    print("策略B结果:")
    print(f"总收益率: {result_sma.total_return:.2%}")
    print(f"最大回撤: {result_sma.max_drawdown:.2%}")
    print(f"夏普比率: {result_sma.sharpe_ratio:.2f}")
    print(f"交易次数: {result_sma.total_trades}")
    print()

    print("=" * 70)
    print("演示完成！")
    print("=" * 70)


def demo_indicators():
    """演示指标管理器的使用"""
    print("\n" + "=" * 70)
    print("              股票选股系统 - 指标使用演示")
    print("=" * 70)
    print()

    # 创建指标管理器
    manager = create_indicator_manager()

    print(f"可用指标: {manager.get_available_indicators()}")
    print()

    # 生成示例数据
    data = generate_sample_data(n_days=100, base_price=10.0)

    # 计算所有指标
    print("计算所有指标...")
    result = manager.calculate_all(data)

    print(f"结果列数: {len(result.columns)}")
    print(f"部分指标列:")
    for col in sorted(result.columns):
        if any(keyword in col for keyword in ['K', 'D', 'J', 'RSI', 'MACD', 'DIF', 'DEA', 'BOLL', 'CCI', 'WR', 'OBV']):
            print(f"  - {col}")

    print()
    print("指标演示完成！")
    print()


if __name__ == '__main__':
    try:
        # 演示回测
        demo_backtest()

        # 演示指标
        demo_indicators()

        print("\n所有演示完成！")

    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

