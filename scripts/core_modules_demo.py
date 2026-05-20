#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
核心模块功能演示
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
    Order, Position, Trade
)
from backend.trading.risk import RiskManager
from backend.trading.portfolio import PortfolioManager


def print_section(title):
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)


def demo_risk_module():
    """演示风控模块"""
    print_section("5. 风控模块 - 止盈止损、仓位控制")

    config = TradingConfig(TRADING_CONFIG)
    portfolio = PortfolioManager()
    risk_manager = RiskManager(config, portfolio)

    print("\n--- 风控配置 ---")
    print(f"单票最大仓位: {config.max_single_position_ratio:.0%}")
    print(f"总仓位最大: {config.max_total_position_ratio:.0%}")
    print(f"止损比例: {config.stop_loss_ratio:.0%}")
    print(f"止盈比例: {config.take_profit_ratio:.0%}")
    print(f"最大持有天数: {config.max_hold_days}天")

    # 创建测试持仓
    test_position = Position(
        position_id="test_001",
        stock_code="000001",
        stock_name="平安银行",
        quantity=1000,
        available_quantity=1000,
        cost_price=10.00,
        current_price=10.00,
        entry_time=datetime.now() - timedelta(days=10),
        strategy_name="TEST"
    )

    print("\n--- 测试持仓 ---")
    print(f"股票: {test_position.stock_code} {test_position.stock_name}")
    print(f"数量: {test_position.quantity}股")
    print(f"成本价: {test_position.cost_price:.2f}")

    # 测试1：止损止盈检查
    print("\n--- 止损/止盈测试 ---")

    # 止损测试
    test_position.current_price = 9.40  # 下跌6%
    result = risk_manager.check_stop_loss_take_profit(test_position)
    print(f"当前价格: {test_position.current_price:.2f} (跌幅: {(1 - 9.40/10.00):.1%})")
    print(f"触发信号: {result if result else '无'}")

    # 止盈测试
    test_position.current_price = 11.60  # 上涨16%
    result = risk_manager.check_stop_loss_take_profit(test_position)
    print(f"\n当前价格: {test_position.current_price:.2f} (涨幅: {(11.60/10.00 - 1):.1%})")
    print(f"触发信号: {result if result else '无'}")

    # 持有到期测试
    test_position.entry_time = datetime.now() - timedelta(days=25)  # 持仓25天
    test_position.current_price = 10.50
    result = risk_manager.check_stop_loss_take_profit(test_position)
    print(f"\n持仓天数: {(datetime.now() - test_position.entry_time).days}天")
    print(f"触发信号: {result if result else '无'}")

    # 计算止损/止盈价格
    print("\n--- 计算止损止盈价格 ---")
    stop_loss_price = risk_manager.calculate_stop_loss_price(10.00)
    take_profit_price = risk_manager.calculate_take_profit_price(10.00)
    print(f"成本价: 10.00")
    print(f"止损价: {stop_loss_price:.2f}" if stop_loss_price else "止损价: 未设置")
    print(f"止盈价: {take_profit_price:.2f}" if take_profit_price else "止盈价: 未设置")

    # 测试买入检查
    print("\n--- 买入风控检查 ---")
    buy_signal = StrategySignal(
        stock_code="600000",
        stock_name="浦发银行",
        direction="BUY",
        strategy_name="TEST",
        price=9.50
    )

    # 先添加持仓测试
    portfolio.add_position(test_position)

    can_buy, reason = risk_manager.can_buy(buy_signal, 9.50)
    print(f"尝试买入: 600000 @9.50")
    print(f"是否允许: {can_buy}")
    print(f"原因: {reason}")


def demo_signal_processor():
    """演示信号处理模块"""
    print_section("6. 信号处理 - 策略信号的接收和处理")

    print("\n--- 策略信号说明 ---")
    print("StrategySignal 包含以下字段:")
    print("  - stock_code: 股票代码")
    print("  - stock_name: 股票名称")
    print("  - direction: 方向 (BUY/SELL)")
    print("  - strategy_name: 策略名称")
    print("  - price: 价格")
    print("  - signal_time: 信号时间")
    print("  - confidence: 置信度 (可选)")

    print("\n--- 创建策略信号 ---")

    # 买入信号
    buy_signal = StrategySignal(
        stock_code="600000",
        stock_name="浦发银行",
        direction="BUY",
        strategy_name="DEMO_STRATEGY",
        price=9.50,
        signal_time=datetime.now()
    )

    print(f"买入信号: {buy_signal.stock_code} {buy_signal.stock_name}")
    print(f"方向: {buy_signal.direction}")
    print(f"策略: {buy_signal.strategy_name}")
    print(f"价格: {buy_signal.price:.2f}")
    print(f"时间: {buy_signal.signal_time.strftime('%Y-%m-%d %H:%M:%S')}")

    # 卖出信号
    sell_signal = StrategySignal(
        stock_code="600000",
        stock_name="浦发银行",
        direction="SELL",
        strategy_name="DEMO_STRATEGY",
        price=10.50,
        signal_time=datetime.now()
    )

    print(f"\n卖出信号: {sell_signal.stock_code} {sell_signal.stock_name}")
    print(f"方向: {sell_signal.direction}")
    print(f"策略: {sell_signal.strategy_name}")
    print(f"价格: {sell_signal.price:.2f}")

    print("\n--- 信号处理流程 ---")
    print("1. 策略生成信号")
    print("2. 信号处理器接收信号")
    print("3. 风控模块检查风险")
    print("4. 交易引擎执行交易")


def demo_trading_engine():
    """演示交易引擎"""
    print_section("7. 交易引擎 - TradingEngine 核心类")

    config = TradingConfig(TRADING_CONFIG)
    db = get_database()
    storage = TradingStorage(db)

    # 创建模拟券商
    broker_config = config.sim_config
    broker_config['initial_cash'] = config.initial_cash
    broker = SimulatedBroker(broker_config)

    # 创建交易引擎
    engine = TradingEngine(config, storage, broker)

    print("\n--- 引擎初始化 ---")
    engine.start()
    print("交易引擎已启动")

    # 获取账户信息
    account = engine.get_account_info()
    print(f"初始资金: {account.total_asset:.2f}")
    print(f"可用资金: {account.available_cash:.2f}")

    # 模拟交易1
    print("\n--- 交易1: 买入 000001 ---")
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
        print(f"买入成交: {trade1.quantity}股 @{trade1.price:.2f}")
        print(f"成交金额: {trade1.amount:.2f}")

    # 模拟交易2
    print("\n--- 交易2: 买入 000002 ---")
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
        print(f"买入成交: {trade2.quantity}股 @{trade2.price:.2f}")
        print(f"成交金额: {trade2.amount:.2f}")

    # 更新价格
    print("\n--- 价格更新 ---")
    engine.update_price("000001", 11.50)  # 上涨4.5%
    engine.update_price("000002", 3.95)  # 上涨3.9%
    print(f"000001 当前价格: 11.50 (+4.5%)")
    print(f"000002 当前价格: 3.95 (+3.9%)")

    # 查看持仓
    print("\n--- 当前持仓 ---")
    positions = engine.get_all_positions()
    for pos in positions:
        print(f"{pos.stock_code}: {pos.quantity}股, 成本: {pos.cost_price:.2f}, "
              f"当前: {pos.current_price:.2f}, 盈亏: {pos.pnl:.2f} ({pos.pnl_ratio:.2%})")

    # 模拟卖出
    print("\n--- 交易3: 卖出 000001 ---")
    signal3 = StrategySignal(
        stock_code="000001",
        stock_name="平安银行",
        direction="SELL",
        strategy_name="ENGINE_DEMO",
        price=11.50
    )

    trade3 = engine.on_signal(signal3, 11.50)

    if trade3:
        print(f"卖出成交: {trade3.quantity}股 @{trade3.price:.2f}")
        if trade3.pnl:
            sign = "+" if trade3.pnl > 0 else ""
            print(f"本次盈亏: {sign}{trade3.pnl:.2f} ({trade3.pnl_ratio:.2%})")

    # 查看账户
    account = engine.get_account_info()
    print(f"\n当前账户: 总资产={account.total_asset:.2f}, "
          f"市值={account.market_value:.2f}, "
          f"盈亏={account.total_pnl:.2f} ({account.pnl_ratio:.2%})")

    # 查看剩余持仓
    print("\n--- 剩余持仓 ---")
    positions = engine.get_all_positions()
    if positions:
        for pos in positions:
            print(f"{pos.stock_code}: {pos.quantity}股")
    else:
        print("空仓")

    engine.stop()
    print("\n交易引擎已停止")


def demo_performance_analyzer():
    """演示绩效分析模块"""
    print_section("8. 绩效分析 - 胜率、盈亏比、夏普比率等完整指标")

    config = TradingConfig(TRADING_CONFIG)
    analyzer = PerformanceAnalyzer(config.initial_cash)

    # 创建模拟交易记录
    print("\n--- 创建模拟交易记录 ---")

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

    for trade in trades:
        sign = "+" if trade.pnl > 0 else ""
        print(f"{trade.stock_code}: {trade.direction} {trade.quantity}股 "
              f"@{trade.price:.2f}, 盈亏: {sign}{trade.pnl:.2f} ({trade.pnl_ratio:.2%})")

    # 计算绩效
    print("\n--- 计算绩效指标 ---")
    perf = analyzer.calculate(trades)

    print("\n--- 绩效报告 ---")
    print(f"总交易次数: {perf.total_trades}")
    print(f"盈利次数: {perf.win_count}")
    print(f"亏损次数: {perf.loss_count}")
    print(f"胜率: {perf.win_rate:.2%}")

    print(f"\n总盈亏: {perf.total_pnl:.2f}")
    print(f"总收益率: {perf.total_pnl_ratio:.2%}")
    print(f"平均盈利: {perf.avg_win:.2f}")
    print(f"平均亏损: {perf.avg_loss:.2f}")
    print(f"盈亏比: {perf.profit_factor:.2f}")

    print(f"\n最大回撤: {perf.max_drawdown:.2%}")
    print(f"夏普比率: {perf.sharpe_ratio:.2f}")

    # 生成文本报告
    print("\n--- 完整文本报告 ---")
    report = analyzer.generate_text_report(perf, trades)
    print(report)


def main():
    print("\n" + "="*60)
    print("  股票选股系统 - 核心模块功能演示")
    print("="*60)

    try:
        # 5. 风控模块
        demo_risk_module()

        # 6. 信号处理
        demo_signal_processor()

        # 7. 交易引擎
        demo_trading_engine()

        # 8. 绩效分析
        demo_performance_analyzer()

        print("\n" + "="*60)
        print("  所有模块演示完成！")
        print("="*60)

    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
