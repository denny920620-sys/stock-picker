"""
测试路由导入
"""
from pathlib import Path
import sys

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

print("=" * 60)
print("测试模块导入")
print("=" * 60)

modules_to_test = [
    ("Flask", "from flask import render_template, jsonify, request"),
    ("DataFetcher", "from backend.core.data.data_fetcher import get_kline_data"),
    ("Indicators", "from backend.core.indicators.macd import calculate_macd"),
    ("Strategies", "from backend.core.strategies import detect_all_strategies"),
    ("Cache", "from backend.web.cache import get_cache"),
    ("Trading", "from backend.trading.storage import TradingStorage"),
    ("Backtest", "from backend.core.backtest.engine import BacktestEngine"),
    ("EnhancedStrategy", "from backend.core.strategies.enhanced_strategy import EnhancedMACDKDJStrategy"),
]

all_ok = True
for name, import_stmt in modules_to_test:
    try:
        exec(import_stmt)
        print(f"✓ {name} - 导入成功")
    except Exception as e:
        print(f"✗ {name} - 导入失败: {e}")
        all_ok = False

print("\n" + "=" * 60)
if all_ok:
    print("所有模块导入成功！")
else:
    print("有模块导入失败，请检查！")
print("=" * 60)
