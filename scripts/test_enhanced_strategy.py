#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
增强版MACD+KDJ策略回测测试脚本
对比原策略与增强版策略的表现
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from backend.core.backtest import BacktestEngine, BacktestReport
from backend.core.strategies.example_strategy import MACDKDJStrategy
from backend.core.strategies.enhanced_strategy import (
    EnhancedMACDKDJStrategy,
    create_conservative_enhanced_strategy,
    create_aggressive_enhanced_strategy
)
from backend.core.data.data_fetcher import get_kline_data, login, logout


def get_stock_data_with_cache(stock_code, stock_name, days=250):
    """获取股票数据"""
    print(f"正在获取 {stock_name}({stock_code}) 数据...")

    try:
        login()
        df = get_kline_data(stock_code, days)
        logout()

        if df is None or len(df) < 60:
            print("  数据不足，使用模拟数据...")
            return generate_mock_data(stock_name, days)

        df = df.rename(columns={
            'date': 'date',
            'open': '开盘价',
            'high': '最高价',
            'low': '最低价',
            'close': '收盘价',
            'volume': '成交量',
            'amount': '成交额'
        })

        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date')

        print(f"  获取成功: {len(df)} 条数据")
        print(f"  日期范围: {df.index[0].date()} 至 {df.index[-1].date()}")

        return df

    except Exception as e:
        print(f"  实时获取失败: {e}")
        print("  使用模拟数据...")
        return generate_mock_data(stock_name, days)


def generate_mock_data(stock_name, n_days=250, base_price=8.0):
    """生成模拟数据"""
    np.random.seed(hash(stock_name) % 4294967296)
    end_date = datetime.now()
    dates = [end_date - timedelta(days=i) for i in range(n_days, 0, -1)]

    trend = np.linspace(-0.1, 0.25, n_days)
    volatility = np.random.normal(0, 0.022, n_days)
    price_changes = 0.001 + trend * 0.002 + volatility
    prices = base_price * (1 + price_changes).cumprod()

    opens = prices * (1 + np.random.normal(0, 0.007, n_days))
    highs = np.maximum(opens, prices) * (1 + np.random.uniform(0, 0.012, n_days))
    lows = np.minimum(opens, prices) * (1 - np.random.uniform(0, 0.012, n_days))
    closes = prices
    volumes = np.random.randint(800000, 15000000, n_days)

    df = pd.DataFrame({
        '开盘价': opens,
        '最高价': highs,
        '最低价': lows,
        '收盘价': closes,
        '成交量': volumes
    }, index=dates)

    return df


def run_single_stock_backtest(stock_code, stock_name, data, strategy, strategy_name):
    """运行单只股票的回测"""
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


def save_report_to_trade_dir(report, stock_name, stock_code, strategy_name, base_dir):
    """保存报告到交易报告目录"""
    date_str = datetime.now().strftime("%Y-%m-%d")
    report_dir = Path(base_dir) / f"交易报告（{date_str}）"
    report_dir.mkdir(parents=True, exist_ok=True)

    stock_key = f"{stock_name}_{stock_code.replace('.', '_')}"
    strat_key = strategy_name.replace(' ', '_').replace('/', '_').replace('+', '_')

    try:
        report.save_full_report(str(report_dir), f"{stock_key}_{strat_key}")
        print(f"报告已保存: {report_dir}")
    except Exception as e:
        print(f"保存报告失败: {e}")


def main():
    print("=" * 70)
    print("        增强版MACD+KDJ策略 - 回测对比测试")
    print("=" * 70)
    print()

    # 四川路桥
    stock = {
        'code': 'sh.600039',
        'name': '四川路桥',
        'base_price': 7.96
    }

    # 策略配置
    strategies = [
        {
            'name': '原MACD+KDJ策略',
            'obj': MACDKDJStrategy(),
            'desc': '原始版本，仅MACD+KDJ金叉'
        },
        {
            'name': '增强版MACD+KDJ策略',
            'obj': EnhancedMACDKDJStrategy(),
            'desc': '综合评分≥70分'
        },
        {
            'name': '保守增强版策略',
            'obj': create_conservative_enhanced_strategy(),
            'desc': '综合评分≥80分，成交量≥2.0倍'
        },
        {
            'name': '激进增强版策略',
            'obj': create_aggressive_enhanced_strategy(),
            'desc': '综合评分≥60分，成交量≥1.2倍'
        }
    ]

    # 交易报告输出目录
    trade_report_base = r"D:\股票数据\交易报告"

    # 获取数据
    data = get_stock_data_with_cache(stock['code'], stock['name'], days=250)

    stock_key = f"{stock['name']}_{stock['code'].replace('.', '_')}"
    all_results = {}

    all_results['strategies'] = {}

    # 对每个策略回测
    for strat_config in strategies:
        strat_name = strat_config['name']
        strat_obj = strat_config['obj']

        result, report = run_single_stock_backtest(
            stock['code'], stock['name'], data, strat_obj, strat_name
        )

        # 保存回测报告到交易报告目录
        save_report_to_trade_dir(
            report, stock['name'], stock['code'], strat_name, trade_report_base
        )

        all_results['strategies'][strat_name] = result

    # 生成对比汇总报告
    print(f"\n{'=' * 70}")
    print("        策略对比汇总")
    print(f"{'=' * 70}")
    print()

    print(f"【{stock['name']}({stock['code']})】")
    print(f"{'策略':<25} {'总收益':<12} {'最大回撤':<12} {'夏普比率':<12} {'交易次数':<10} {'胜率':<10} {'盈亏比':<10}")
    print(f"{'-' * 100}")

    best_strategy = None
    best_return = -float('inf')

    for strat_config in strategies:
        sn = strat_config['name']
        if sn in all_results['strategies']:
            r = all_results['strategies'][sn]
            ret_str = f"{r.total_return:+.2%}"
            dd_str = f"{r.max_drawdown:.2%}"
            sharpe_str = f"{r.sharpe_ratio:.2f}"
            trades_str = f"{r.total_trades}"
            win_rate_str = f"{r.win_rate:.2%}" if r.total_trades > 0 else "-"
            profit_loss_ratio_str = f"{r.profit_loss_ratio:.2f}" if hasattr(r, 'profit_loss_ratio') and r.profit_loss_ratio else "-"

            print(f"{sn:<25} {ret_str:<12} {dd_str:<12} {sharpe_str:<12} {trades_str:<10} {win_rate_str:<10} {profit_loss_ratio_str:<10}")

            if r.total_return > best_return:
                best_return = r.total_return
                best_strategy = sn

    print(f"\n{'=' * 70}")
    print(f"最佳策略: {best_strategy} (收益率: {best_return:+.2%})")
    print(f"{'=' * 70}")

    # 保存汇总报告
    date_str = datetime.now().strftime("%Y-%m-%d")
    summary_path = Path(trade_report_base) / f"交易报告（{date_str}）" / f"{stock_key}_回测汇总.txt"

    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write(f"{stock['name']}({stock['code']})量化回测汇总\n")
        f.write("=" * 60 + "\n")
        f.write(f"统计日期: {date_str}\n")
        f.write(f"回测期间: {data.index[0].date()} 至 {data.index[-1].date()}\n")
        f.write("初始资金: 100,000.00 元\n")
        f.write("\n--- 策略对比 ---\n\n")

        for strat_config in strategies:
            sn = strat_config['name']
            if sn in all_results['strategies']:
                r = all_results['strategies'][sn]
                f.write(f"策略名称: {sn}\n")
                f.write(f"总收益率: {r.total_return:+.2%}\n")
                f.write(f"最大回撤: {r.max_drawdown:.2%}\n")
                f.write(f"夏普比率: {r.sharpe_ratio:.2f}\n")
                f.write(f"交易次数: {r.total_trades}\n")
                if r.total_trades > 0:
                    f.write(f"胜率: {r.win_rate:.2%}\n")
                f.write(f"最终权益: {r.final_value:,.2f} 元\n")

                if sn == best_strategy:
                    f.write("评价: ⭐⭐⭐ 表现最佳\n")
                elif r.total_return > 0:
                    f.write("评价: ⭐⭐ 正收益\n")
                else:
                    f.write("评价: ⭐ 亏损\n")
                f.write("\n")

        f.write("--- 综合建议 ---\n")
        f.write(f"1. 推荐策略: {best_strategy}\n")
        f.write(f"2. 增强版说明: 整合了成交量、均线、RSI、突破等多维度条件\n")
        f.write(f"3. 评分机制: 各条件加权评分，达到阈值才发出买入信号\n")
        f.write("\n")
        f.write("=" * 60 + "\n")

    print(f"\n汇总报告已保存至: {summary_path}")
    print(f"{'=' * 70}")


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

