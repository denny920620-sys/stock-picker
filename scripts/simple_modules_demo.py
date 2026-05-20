#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
核心模块功能演示 - 简化版
展示：风控模块、信号处理、交易引擎、绩效分析
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import TRADING_CONFIG
from backend.storage.database import get_database
from backend.trading import (
    TradingConfig, TradingStorage, TradingEngine,
    SimulatedBroker, StrategySignal, PerformanceAnalyzer,
    Position, Trade
)


def print_section(title):
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)


def demo_5_risk_control():
    """演示5. 风控模块"""
    print_section("5. 风控模块 - 止盈止损、仓位控制")

    config = TradingConfig(TRADING_CONFIG)

    print("\n【风控配置】")
    print(f"  单票最大仓位: {config.max_single_position_ratio:.0%}")
    print(f"  总仓位最大: {config.max_total_position_ratio:.0%}")
    print(f"  止损比例: {config.stop_loss_ratio:.0%}")
    print(f"  止盈比例: {config.take_profit_ratio:.0%}")
    print(f"  最大持有天数: {config.max_hold_days}天")

    print("\n【风控功能说明】")
    print("  1. 止损检查: 当亏损超过止损比例时自动卖出")
    print("  2. 止盈检查: 当盈利超过止盈比例时自动卖出")
    print("  3. 持仓天数: 当持仓超过最大天数时自动卖出")
    print("  4. 仓位控制: 单票仓位不超过限制，总仓位不超过限制")
    print("  5. 资金检查: 确保有足够资金买入")

    # 计算示例
    print("\n【计算示例】")
    cost_price = 10.00
    stop_loss_price = cost_price * (1 - config.stop_loss_ratio)
    take_profit_price = cost_price * (1 + config.take_profit_ratio)
    print(f"  成本价: {cost_price:.2f}")
    print(f"  止损价: {stop_loss_price:.2f} (-{config.stop_loss_ratio:.0%})")
    print(f"  止盈价: {take_profit_price:.2f} (+{config.take_profit_ratio:.0%})")


def demo_6_signal_processing():
    """演示6. 信号处理"""
    print_section("6. 信号处理 - 策略信号的接收和处理")

    print("\n【StrategySignal 信号结构】")
    print("  - stock_code: 股票代码 (如: '000001')")
    print("  - stock_name: 股票名称 (如: '平安银行')")
    print("  - direction: 交易方向 ('BUY' 或 'SELL')")
    print("  - strategy_name: 策略名称 (如: 'MA_CROSS')")
    print("  - price: 信号价格")
    print("  - signal_time: 信号时间")
    print("  - confidence: 置信度 (可选, 0.0-1.0)")

    print("\n【信号处理流程】")
    print("  1. 选股策略扫描股票，产生买卖信号")
    print("  2. 信号传入交易引擎")
    print("  3. 风控模块检查风险")
    print("  4. 如果通过检查，生成订单")
    print("  5. 订单发送给券商执行")
    print("  6. 更新持仓和交易记录")

    print("\n【信号示例】")
    # 创建示例信号
    buy_signal = StrategySignal(
        stock_code="600000",
        stock_name="浦发银行",
        direction="BUY",
        strategy_name="DEMO_STRATEGY",
        price=9.50,
        signal_time=datetime.now()
    )
    print(f"  [买入信号] {buy_signal.stock_code} {buy_signal.stock_name}")
    print(f"    策略: {buy_signal.strategy_name}")
    print(f"    价格: {buy_signal.price:.2f}")
    print(f"    时间: {buy_signal.signal_time.strftime('%Y-%m-%d %H:%M:%S')}")

    sell_signal = StrategySignal(
        stock_code="600000",
        stock_name="浦发银行",
        direction="SELL",
        strategy_name="DEMO_STRATEGY",
        price=10.50,
        signal_time=datetime.now()
    )
    print(f"\n  [卖出信号] {sell_signal.stock_code} {sell_signal.stock_name}")
    print(f"    策略: {sell_signal.strategy_name}")
    print(f"    价格: {sell_signal.price:.2f}")


def demo_7_trading_engine():
    """演示7. 交易引擎"""
    print_section("7. 交易引擎 - TradingEngine 核心类")

    config = TradingConfig(TRADING_CONFIG)
    db = get_database()
    storage = TradingStorage(db)

    # 创建模拟券商和交易引擎
    broker_config = config.sim_config
    broker_config['initial_cash'] = config.initial_cash
    broker = SimulatedBroker(broker_config)
    engine = TradingEngine(config, storage, broker)

    print("\n【TradingEngine 核心功能】")
    print("  - start(): 启动交易引擎")
    print("  - stop(): 停止交易引擎")
    print("  - on_signal(signal, price): 处理策略信号")
    print("  - update_price(stock_code, price): 更新股票价格")
    print("  - get_account_info(): 获取账户信息")
    print("  - get_all_positions(): 获取所有持仓")
    print("  - get_all_trades(): 获取所有交易记录")

    print("\n【引擎启动】")
    engine.start()
    print("  交易引擎已启动")

    account = engine.get_account_info()
    print(f"  初始资金: {account.total_asset:.2f}")
    print(f"  可用资金: {account.available_cash:.2f}")

    print("\n【执行交易】")

    # 交易1：买入000001
    print("\n  1) 买入 000001 平安银行")
    signal1 = StrategySignal(
        stock_code="000001",
        stock_name="平安银行",
        direction="BUY",
        strategy_name="ENGINE_DEMO",
        price=11.00
    )
    engine.update_price("000001", 11.00)
    trade1 = engine.on_signal(signal1, 11.00)
    if trade1:
        print(f"     成交: {trade1.quantity}股 @{trade1.price:.2f}")
        print(f"     金额: {trade1.amount:.2f}")

    # 交易2：买入000002
    print("\n  2) 买入 000002 万科A")
    signal2 = StrategySignal(
        stock_code="000002",
        stock_name="万科A",
        direction="BUY",
        strategy_name="ENGINE_DEMO",
        price=3.80
    )
    engine.update_price("000002", 3.80)
    trade2 = engine.on_signal(signal2, 3.80)
    if trade2:
        print(f"     成交: {trade2.quantity}股 @{trade2.price:.2f}")
        print(f"     金额: {trade2.amount:.2f}")

    # 更新价格
    print("\n【价格波动】")
    engine.update_price("000001", 11.55)  # +5%
    engine.update_price("000002", 3.95)   # +4%
    print("  000001: 11.00 -> 11.55 (+5.0%)")
    print("  000002:  3.80 ->  3.95 (+3.9%)")

    # 查看持仓
    print("\n【当前持仓】")
    positions = engine.get_all_positions()
    for pos in positions:
        sign = "+" if pos.pnl > 0 else ""
        print(f"  {pos.stock_code}: {pos.quantity}股, "
              f"成本:{pos.cost_price:.2f}, 当前:{pos.current_price:.2f}, "
              f"盈亏:{sign}{pos.pnl:.2f} ({pos.pnl_ratio:.2%})")

    # 交易3：卖出000001
    print("\n  3) 卖出 000001 平安银行")
    signal3 = StrategySignal(
        stock_code="000001",
        stock_name="平安银行",
        direction="SELL",
        strategy_name="ENGINE_DEMO",
        price=11.55
    )
    trade3 = engine.on_signal(signal3, 11.55)
    if trade3:
        print(f"     成交: {trade3.quantity}股 @{trade3.price:.2f}")
        if trade3.pnl:
            sign = "+" if trade3.pnl > 0 else ""
            print(f"     盈亏: {sign}{trade3.pnl:.2f} ({trade3.pnl_ratio:.2%})")

    # 最终账户
    account = engine.get_account_info()
    print("\n【账户状态】")
    print(f"  总资产: {account.total_asset:.2f}")
    print(f"  可用资金: {account.available_cash:.2f}")
    print(f"  持仓市值: {account.market_value:.2f}")
    sign = "+" if account.total_pnl > 0 else ""
    print(f"  总盈亏: {sign}{account.total_pnl:.2f} ({account.pnl_ratio:.2%})")

    print("\n【剩余持仓】")
    positions = engine.get_all_positions()
    if positions:
        for pos in positions:
            print(f"  {pos.stock_code}: {pos.quantity}股")
    else:
        print("  空仓")

    engine.stop()
    print("\n  交易引擎已停止")

    return engine.get_all_trades()


def demo_8_performance_analysis(saved_trades):
    """演示8. 绩效分析"""
    print_section("8. 绩效分析 - 胜率、盈亏比、夏普比率等完整指标")

    config = TradingConfig(TRADING_CONFIG)

    # 如果没有传入交易记录，创建模拟记录
    if not saved_trades or len(saved_trades) < 3:
        print("\n【创建模拟交易记录】")
        trades = [
            Trade(
                trade_id="t001",
                stock_code="000001",
                stock_name="平安银行",
                direction="SELL",
                quantity=1000,
                price=11.50,
                amount=11500.00,
                trade_time=datetime.now() - timedelta(days=5),
                order_id="o001",
                strategy_name="DEMO",
                pnl=1500.00,
                pnl_ratio=0.15,
                hold_days=10
            ),
            Trade(
                trade_id="t002",
                stock_code="000002",
                stock_name="万科A",
                direction="SELL",
                quantity=2000,
                price=8.50,
                amount=17000.00,
                trade_time=datetime.now() - timedelta(days=4),
                order_id="o002",
                strategy_name="DEMO",
                pnl=-1000.00,
                pnl_ratio=-0.055,
                hold_days=5
            ),
            Trade(
                trade_id="t003",
                stock_code="600000",
                stock_name="浦发银行",
                direction="SELL",
                quantity=1500,
                price=10.20,
                amount=15300.00,
                trade_time=datetime.now() - timedelta(days=3),
                order_id="o003",
                strategy_name="DEMO",
                pnl=1200.00,
                pnl_ratio=0.085,
                hold_days=8
            ),
            Trade(
                trade_id="t004",
                stock_code="600036",
                stock_name="招商银行",
                direction="SELL",
                quantity=500,
                price=36.00,
                amount=18000.00,
                trade_time=datetime.now() - timedelta(days=2),
                order_id="o004",
                strategy_name="DEMO",
                pnl=-600.00,
                pnl_ratio=-0.032,
                hold_days=3
            ),
            Trade(
                trade_id="t005",
                stock_code="000001",
                stock_name="平安银行",
                direction="SELL",
                quantity=800,
                price=12.00,
                amount=9600.00,
                trade_time=datetime.now() - timedelta(days=1),
                order_id="o005",
                strategy_name="DEMO",
                pnl=1600.00,
                pnl_ratio=0.20,
                hold_days=12
            ),
        ]
    else:
        trades = saved_trades

    print("\n【交易记录】")
    for i, trade in enumerate(trades, 1):
        if trade.pnl is not None:
            sign = "+" if trade.pnl > 0 else ""
            pnl_str = f", 盈亏:{sign}{trade.pnl:.2f} ({trade.pnl_ratio:.2%})"
        else:
            pnl_str = ""
        print(f"  {i}. {trade.stock_code} {trade.direction} {trade.quantity}股 @{trade.price:.2f}{pnl_str}")

    # 计算绩效
    print("\n【Performance 绩效指标】")
    analyzer = PerformanceAnalyzer(config.initial_cash)
    perf = analyzer.calculate(trades)

    print("\n【交易统计】")
    print(f"  总交易次数: {perf.total_trades}")
    print(f"  盈利次数: {perf.win_count}")
    print(f"  亏损次数: {perf.loss_count}")
    print(f"  胜率: {perf.win_rate:.2%}")

    print("\n【盈亏统计】")
    sign = "+" if perf.total_pnl > 0 else ""
    print(f"  总盈亏: {sign}{perf.total_pnl:.2f}")
    print(f"  总收益率: {sign}{perf.total_pnl_ratio:.2%}")
    print(f"  平均盈利: {perf.avg_win:.2f}")
    print(f"  平均亏损: {perf.avg_loss:.2f}")
    print(f"  盈亏比: {perf.profit_factor:.2f}")

    print("\n【风险指标】")
    print(f"  最大回撤: {perf.max_drawdown:.2%}")
    print(f"  夏普比率: {perf.sharpe_ratio:.2f}")

    print("\n【绩效指标说明】")
    print("  胜率: 盈利交易占总交易的比例")
    print("  盈亏比: 平均盈利 / 平均亏损")
    print("  最大回撤: 从峰值到谷底的最大跌幅")
    print("  夏普比率: 风险调整后收益，越高越好")

    # 生成完整报告
    print("\n【完整绩效报告】")
    report = analyzer.generate_text_report(perf, trades)
    print(report)


def main():
    print("\n" + "="*60)
    print("  股票选股系统 - 核心模块功能演示")
    print("="*60)

    saved_trades = []
    try:
        # 5. 风控模块
        demo_5_risk_control()

        # 6. 信号处理
        demo_6_signal_processing()

        # 7. 交易引擎
        saved_trades = demo_7_trading_engine()

        # 8. 绩效分析
        demo_8_performance_analysis(saved_trades)

        print("\n" + "="*60)
        print("  所有模块演示完成！")
        print("="*60)

    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
