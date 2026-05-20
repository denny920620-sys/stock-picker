#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
自动化模拟交易演示脚本
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import TRADING_CONFIG
from backend.storage.database import get_database
from backend.trading import (
    TradingConfig, TradingStorage, TradingEngine,
    SimulatedBroker, StrategySignal, PerformanceAnalyzer
)
from backend.core.data import login, logout, get_kline_data


def auto_trade_demo():
    """自动化模拟交易演示"""
    print("=" * 60)
    print("自动化模拟交易演示")
    print("=" * 60)

    # 初始化
    config = TradingConfig(TRADING_CONFIG)
    db = get_database()
    storage = TradingStorage(db)

    # 清理历史数据（可选）- 跳过，直接使用新的运行

    # 创建模拟券商和交易引擎
    broker_config = config.sim_config
    broker_config['initial_cash'] = config.initial_cash
    broker = SimulatedBroker(broker_config)
    engine = TradingEngine(config, storage, broker)

    try:
        engine.start()
        print("交易引擎启动成功")
        print(f"初始资金: {config.initial_cash:.2f}")
        print()

        # 登录数据源
        login()
        print("登录数据源成功")
        print()

        # 演示用的股票池
        stock_pool = ['000001', '000002', '600000', '600036']
        print(f"股票池: {stock_pool}")
        print()

        # 模拟1: 买入一些股票
        print("-" * 60)
        print("阶段1: 分批买入建仓")
        print("-" * 60)

        for i, stock_code in enumerate(stock_pool[:2]):
            kline = get_kline_data(stock_code, days=5)
            if kline is None or len(kline) < 1:
                print(f"{stock_code} 获取数据失败，跳过")
                continue

            latest = kline.iloc[-1]
            current_price = latest['close']
            stock_name = latest.get('name', stock_code)

            print(f"\n{i+1}. {stock_code} {stock_name} 当前价格: {current_price:.2f}")

            # 更新价格
            engine.update_price(stock_code, current_price)

            # 生成买入信号
            signal = StrategySignal(
                stock_code=stock_code,
                stock_name=stock_name,
                direction='BUY',
                strategy_name='DEMO',
                price=current_price,
            )
            trade = engine.on_signal(signal, current_price)
            if trade:
                print(f"   [OK] 买入成交: {trade.quantity}股 @{trade.price:.2f}, 金额: {trade.amount:.2f}")
            else:
                print(f"   [FAIL] 买入失败或未执行")

            # 显示当前状态
            account = engine.get_account_info()
            print(f"   当前资产: {account.total_asset:.2f}, 现金: {account.available_cash:.2f}, 市值: {account.market_value:.2f}")

        # 模拟2: 再买入一些，同时更新价格
        print("\n" + "-" * 60)
        print("阶段2: 继续加仓，价格波动")
        print("-" * 60)

        for i, stock_code in enumerate(stock_pool[2:]):
            kline = get_kline_data(stock_code, days=5)
            if kline is None or len(kline) < 1:
                print(f"{stock_code} 获取数据失败，跳过")
                continue

            latest = kline.iloc[-1]
            # 模拟价格上涨2%
            current_price = latest['close'] * 1.02
            stock_name = latest.get('name', stock_code)

            print(f"\n{i+1}. {stock_code} {stock_name} 当前价格: {current_price:.2f} (涨2%)")

            # 更新已有持仓价格
            for pos in engine.get_all_positions():
                engine.update_price(pos.stock_code, pos.current_price * 1.01)

            engine.update_price(stock_code, current_price)

            # 买入
            signal = StrategySignal(
                stock_code=stock_code,
                stock_name=stock_name,
                direction='BUY',
                strategy_name='DEMO',
                price=current_price,
            )
            trade = engine.on_signal(signal, current_price)
            if trade:
                print(f"   [OK] 买入成交: {trade.quantity}股 @{trade.price:.2f}")

            # 显示持仓和盈亏
            account = engine.get_account_info()
            print(f"   当前资产: {account.total_asset:.2f}, 总盈亏: {account.total_pnl:.2f} ({account.pnl_ratio:.2%})")

            positions = engine.get_all_positions()
            if positions:
                print("   当前持仓:")
                for pos in positions:
                    print(f"     {pos.stock_code}: {pos.quantity}股, 成本: {pos.cost_price:.2f}, 当前: {pos.current_price:.2f}, "
                          f"盈亏: {pos.pnl:.2f} ({pos.pnl_ratio:.2%})")

        # 模拟3: 卖出一些股票
        print("\n" + "-" * 60)
        print("阶段3: 卖出止盈")
        print("-" * 60)

        positions = engine.get_all_positions()
        for i, pos in enumerate(positions[:1]):
            # 模拟价格再上涨5%
            sell_price = pos.current_price * 1.05
            print(f"\n{i+1}. 卖出 {pos.stock_code} {pos.stock_name} @{sell_price:.2f} (再涨5%)")

            engine.update_price(pos.stock_code, sell_price)

            signal = StrategySignal(
                stock_code=pos.stock_code,
                stock_name=pos.stock_name,
                direction='SELL',
                strategy_name='DEMO',
                price=sell_price,
            )
            trade = engine.on_signal(signal, sell_price)
            if trade:
                print(f"   [OK] 卖出成交: {trade.quantity}股 @{trade.price:.2f}")
                if trade.pnl is not None:
                    print(f"   [PNL] 本次交易盈亏: {trade.pnl:.2f} ({trade.pnl_ratio:.2%})")

            # 显示状态
            account = engine.get_account_info()
            print(f"   当前资产: {account.total_asset:.2f}, 总盈亏: {account.total_pnl:.2f} ({account.pnl_ratio:.2%})")

        # 最终绩效分析
        print("\n" + "=" * 60)
        print("绩效统计")
        print("=" * 60)

        trades = engine.get_all_trades()
        analyzer = PerformanceAnalyzer(config.initial_cash)
        perf = analyzer.calculate(trades)
        report = analyzer.generate_text_report(perf, trades)
        print(report)

        # 保存报告
        output_dir = config.output_dir / f"交易报告（{datetime.now().strftime('%Y-%m-%d')}）"
        output_dir.mkdir(parents=True, exist_ok=True)
        report_file = output_dir / 'auto_demo_report.txt'
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"\n[OK] 报告已保存到: {report_file}")

        # 保存绩效到数据库
        storage.save_performance(perf)
        print("[OK] 绩效已保存到数据库")

        print("\n" + "=" * 60)
        print("自动化演示完成！")
        print("=" * 60)

    except Exception as e:
        print(f"\n[FAIL] 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        engine.stop()
        try:
            logout()
        except:
            pass


if __name__ == '__main__':
    auto_trade_demo()
