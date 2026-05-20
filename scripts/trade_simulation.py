#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
模拟交易脚本
"""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import TRADING_CONFIG
from backend.storage.database import get_database
from backend.trading import (
    TradingConfig, TradingStorage, TradingEngine,
    SimulatedBroker, StrategySignal, PerformanceAnalyzer
)
from backend.core.data import login, logout, get_kline_data


def run_simulation():
    print("=" * 60)
    print("模拟交易")
    print("=" * 60)

    config = TradingConfig(TRADING_CONFIG)

    db = get_database()
    storage = TradingStorage(db)

    broker_config = config.sim_config
    broker_config['initial_cash'] = config.initial_cash
    broker = SimulatedBroker(broker_config)

    engine = TradingEngine(config, storage, broker)

    try:
        engine.start()
        print("交易引擎启动成功")
        print(f"初始资金: {config.initial_cash:.2f}")
        print()

        login()
        print("登录数据源成功")
        print()

        print("请输入股票代码进行测试（输入 'q' 退出）：")
        while True:
            try:
                user_input = input("> ").strip()
                if user_input.lower() == 'q':
                    break

                if not user_input:
                    continue

                stock_code = user_input

                kline = get_kline_data(stock_code, days=5)
                if kline is None or len(kline) < 1:
                    print("获取数据失败")
                    continue

                latest = kline.iloc[-1]
                current_price = latest['close']
                stock_name = latest.get('name', stock_code)

                print(f"{stock_code} {stock_name} 当前价格: {current_price:.2f}")

                engine.update_price(stock_code, current_price)

                action = input("买入(b)/卖出(s)/跳过(n)? ").strip().lower()
                if action == 'b':
                    signal = StrategySignal(
                        stock_code=stock_code,
                        stock_name=stock_name,
                        direction='BUY',
                        strategy_name='MANUAL',
                        price=current_price,
                    )
                    trade = engine.on_signal(signal, current_price)
                    if trade:
                        print(f"买入成交: {trade.quantity}股 @{trade.price:.2f}")
                    else:
                        print("买入失败或未执行")

                elif action == 's':
                    signal = StrategySignal(
                        stock_code=stock_code,
                        stock_name=stock_name,
                        direction='SELL',
                        strategy_name='MANUAL',
                        price=current_price,
                    )
                    trade = engine.on_signal(signal, current_price)
                    if trade:
                        print(f"卖出成交: {trade.quantity}股 @{trade.price:.2f}")
                        if trade.pnl is not None:
                            print(f"盈亏: {trade.pnl:.2f} ({trade.pnl_ratio:.2%})")
                    else:
                        print("卖出失败或未执行")

                account_info = engine.get_account_info()
                print(f"当前资产: {account_info.total_asset:.2f}, "
                      f"现金: {account_info.available_cash:.2f}, "
                      f"市值: {account_info.market_value:.2f}, "
                      f"盈亏: {account_info.total_pnl:.2f}({account_info.pnl_ratio:.2%})")

                positions = engine.get_all_positions()
                if positions:
                    print("当前持仓:")
                    for pos in positions:
                        print(f"  {pos.stock_code} {pos.quantity}股 "
                              f"成本:{pos.cost_price:.2f} 当前:{pos.current_price:.2f} "
                              f"盈亏:{pos.pnl:.2f}({pos.pnl_ratio:.2%})")

                print()

            except KeyboardInterrupt:
                print("\n退出")
                break
            except Exception as e:
                print(f"错误: {e}")
                import traceback
                traceback.print_exc()

        print()
        print("=" * 60)
        print("绩效统计")
        print("=" * 60)

        trades = engine.get_all_trades()
        analyzer = PerformanceAnalyzer(config.initial_cash)
        perf = analyzer.calculate(trades)
        report = analyzer.generate_text_report(perf, trades)
        print(report)

        output_dir = config.output_dir / f"交易报告（{datetime.now().strftime('%Y-%m-%d')}）"
        output_dir.mkdir(parents=True, exist_ok=True)
        report_file = output_dir / 'simulation_report.txt'
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"报告已保存到: {report_file}")

        storage.save_performance(perf)

    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        engine.stop()
        try:
            logout()
        except:
            pass


if __name__ == '__main__':
    run_simulation()
