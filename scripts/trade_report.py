#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
交易报告生成脚本
"""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import TRADING_CONFIG
from backend.storage.database import get_database
from backend.trading import (
    TradingConfig, TradingStorage, PerformanceAnalyzer
)


def generate_report():
    print("=" * 60)
    print("生成交易报告")
    print("=" * 60)

    config = TradingConfig(TRADING_CONFIG)

    db = get_database()
    storage = TradingStorage(db)

    trades = storage.get_all_trades()
    print(f"获取到 {len(trades)} 条交易记录")

    analyzer = PerformanceAnalyzer(config.initial_cash)
    perf = analyzer.calculate(trades)

    report = analyzer.generate_text_report(perf, trades)
    print(report)

    output_dir = config.output_dir / f"交易报告（{datetime.now().strftime('%Y-%m-%d')}）"
    output_dir.mkdir(parents=True, exist_ok=True)
    report_file = output_dir / 'trade_report.txt'
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"报告已保存到: {report_file}")

    storage.save_performance(perf)


if __name__ == '__main__':
    generate_report()
