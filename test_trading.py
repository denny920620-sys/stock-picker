#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试交易模块
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

print("测试导入交易模块...")

from backend.trading import (
    Order, Position, Trade, Performance,
    TradingConfig, DEFAULT_TRADING_CONFIG,
    TradingStorage, TradingEngine,
    SimulatedBroker, PerformanceAnalyzer
)
print("所有模块导入成功！")

print("\n创建配置测试...")
config = TradingConfig(DEFAULT_TRADING_CONFIG)
print(f"配置创建成功: 初始资金={config.initial_cash}")

print("\n创建模拟券商测试...")
broker_config = config.sim_config
broker_config['initial_cash'] = config.initial_cash
broker = SimulatedBroker(broker_config)
print("模拟券商创建成功")

print("\n连接测试...")
broker.connect()
print(f"连接成功: {broker.is_connected()}")

account = broker.get_account_info()
print(f"账户信息: 总资产={account.total_asset}")

print("\n基本功能测试通过！")
