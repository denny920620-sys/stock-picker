#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
持仓股票回测演示脚本
对利欧股份(002131)和远东传动(002406)进行策略回测
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from backend.core.backtest import BacktestEngine, BacktestReport
from backend.core.strategies.example_strategy import MACDKDJStrategy, SimpleMovingAverageStrategy
from backend.core.chart_generator import StockChartGenerator, create_chart_generator
from backend.core.data.data_fetcher import get_kline_data, login, logout


def get_stock_data_with_cache(stock_code, stock_name, days=250):
    """
    获取股票数据，先尝试缓存，不行再实时获取

    Args:
        stock_code: 代码
        stock_name: 名称
        days: 天数

    Returns:
        DataFrame
    """
    print(f"正在获取 {stock_name}({stock_code}) 数据...")

    try:
        # 先尝试实时获取
        login()
        df = get_kline_data(stock_code, days)
        logout()

        if df is None or len(df) < 60:
            print("  数据不足，使用模拟数据...")
            return generate_mock_data(stock_name, days)

        # 重命名列以匹配系统
        df = df.rename(columns={
            'date': 'date',
            'open': '开盘价',
            'high': '最高价',
            'low': '最低价',
            'close': '收盘价',
            'volume': '成交量',
            'amount': '成交额'
        })

        # 设置日期索引
        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date')

        print(f"  获取成功: {len(df)} 条数据")
        print(f"  日期范围: {df.index[0].date()} 至 {df.index[-1].date()}")

        return df

    except Exception as e:
        print(f"  实时获取失败: {e}")
        print("  使用模拟数据...")
        return generate_mock_data(stock_name, days)


def generate_mock_data(stock_name, n_days=200, base_price=8.0):
    """
    生成模拟数据，包含趋势和波动

    Args:
        stock_name: 名称
        n_days: 天数
        base_price: 基准价格

    Returns:
        DataFrame
    """
    np.random.seed(hash(stock_name) % 4294967296)
    end_date = datetime.now()
    dates = [end_date - timedelta(days=i) for i in range(n_days, 0, -1)]

    # 生成带趋势的价格
    if '利欧' in stock_name:
        trend = np.linspace(0.2, -0.3, n_days)  # 先涨后跌，符合套牢状态
    elif '远东' in stock_name:
        trend = np.linspace(-0.1, 0.3, n_days)  # 先跌后涨，接近成本价
    else:
        trend = np.linspace(0, 0.2, n_days)

    # 叠加波动
    volatility = np.random.normal(0, 0.025, n_days)
    price_changes = 0.001 + trend * 0.002 + volatility
    prices = base_price * (1 + price_changes).cumprod()

    opens = prices * (1 + np.random.normal(0, 0.007, n_days))
    highs = np.maximum(opens, prices) * (1 + np.random.uniform(0, 0.012, n_days))
    lows = np.minimum(opens, prices) * (1 - np.random.uniform(0, 0.012, n_days))
    closes = prices
    volumes = np.random.randint(800000, 12000000, n_days)

    df = pd.DataFrame({
        '开盘价': opens,
        '最高价': highs,
        '最低价': lows,
        '收盘价': closes,
        '成交量': volumes
    }, index=dates)

    return df


def run_single_stock_backtest(stock_code, stock_name, data, strategy, strategy_name):
    """
    运行单只股票的回测

    Args:
        stock_code: 代码
        stock_name: 名称
        data: 数据
        strategy: 策略对象
        strategy_name: 策略名称

    Returns:
        (回测结果, 结果对象)
    """
    print(f"\n{'=' * 60}")
    print(f"回测股票: {stock_name}({stock_code})")
    print(f"回测策略: {strategy_name}")
    print(f"{'=' * 60}")

    engine = BacktestEngine(
        initial_cash=100000.0,
        commission_rate=0.0003,
        slippage=0.001
    )

    result = engine.run_single_stock(
        data=data,
        strategy=strategy,
        stock_code=stock_code,
        stock_name=stock_name
    )

    report = BacktestReport(result)
    text_report = report.generate_text_report()
    print(text_report)

    return result, report


def main():
    print("=" * 70)
    print("        股票选股系统 - 持仓股票回测演示")
    print("=" * 70)
    print()

    # 持仓股票
    portfolio = [
        {'code': '002131', 'name': '利欧股份', 'cost_price': 7.7},
        {'code': '002406', 'name': '远东传动', 'cost_price': 8.5},
    ]

    # 策略配置
    strategies = [
        {
            'name': 'MACD+KDJ策略',
            'obj': MACDKDJStrategy(),
            'desc': '结合MACD和KDJ的金叉死叉信号'
        },
        {
            'name': '均线策略(MA5/MA20)',
            'obj': SimpleMovingAverageStrategy(short_period=5, long_period=20),
            'desc': '金叉买入，死叉卖出'
        },
    ]

    # 输出目录
    output_dir = Path(__file__).parent.parent / "output" / "portfolio_backtest"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 创建图表生成器
    chart_gen = None
    try:
        chart_gen = create_chart_generator()
        if chart_gen.is_available():
            print(f"图表功能: 已启用")
        else:
            print(f"图表功能: 不可用")
    except Exception as e:
        print(f"图表功能初始化失败: {e}")

    print()

    # 对每只股票进行回测
    all_results = {}
    for stock in portfolio:
        code = stock['code']
        name = stock['name']

        print(f"\n{'#' * 70}")
        print(f"# 处理股票: {name}({code})")
        print(f"# 成本价: {stock['cost_price']}")
        print(f"{'#' * 70}")

        # 获取数据
        data = get_stock_data_with_cache(code, name, days=250)

        stock_key = f"{name}_{code}"
        all_results[stock_key] = {}

        # 保存图表
        if chart_gen and chart_gen.is_available():
            print(f"\n生成股票分析图表...")
            try:
                chart_output = output_dir / stock_key
                chart_paths = chart_gen.generate_all_charts(
                    data,
                    output_dir=str(chart_output),
                    prefix=stock_key
                )
                all_results[stock_key]['charts'] = chart_paths
            except Exception as e:
                print(f"图表生成失败: {e}")

        # 对每个策略回测
        for strat_config in strategies:
            strat_name = strat_config['name']
            strat_obj = strat_config['obj']

            result, report = run_single_stock_backtest(
                code, name, data, strat_obj, strat_name
            )

            # 保存回测报告
            strat_key = strat_name.replace(' ', '_').replace('/', '_')
            report_dir = output_dir / stock_key / strat_key
            try:
                report.save_full_report(str(report_dir), f"{stock_key}_{strat_key}")
            except Exception as e:
                print(f"保存报告失败: {e}")

            all_results[stock_key][strat_name] = result

    # 总结
    print(f"\n{'=' * 70}")
    print("        回测总结")
    print(f"{'=' * 70}")
    print()

    for stock_key, stock_result in all_results.items():
        print(f"\n【{stock_key}】")
        print(f"{'策略':<25} {'总收益':<12} {'最大回撤':<12} {'夏普比率':<12} {'交易次数':<10}")
        print(f"{'-' * 80}")

        for strat_name in strategies:
            sn = strat_name['name']
            if sn in stock_result:
                r = stock_result[sn]
                ret_str = f"{r.total_return:+.2%}"
                dd_str = f"{r.max_drawdown:.2%}"
                sharpe_str = f"{r.sharpe_ratio:.2f}"
                trades_str = f"{r.total_trades}"
                print(f"{sn:<25} {ret_str:<12} {dd_str:<12} {sharpe_str:<12} {trades_str:<10}")

    print(f"\n{'=' * 70}")
    print(f"所有报告已保存至: {output_dir.absolute()}")
    print(f"{'=' * 70}")


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

