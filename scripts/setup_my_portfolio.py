
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
快速设置用户持仓
"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.portfolio_monitor import PortfolioMonitor


def setup():
    """设置用户持仓"""
    print("="*70)
    print("📋 设置你的持仓监控")
    print("="*70)

    monitor = PortfolioMonitor()

    # 清空现有持仓（如果有）
    monitor.portfolio['stocks'] = []

    # 添加利欧股份
    print("\n1. 添加利欧股份(002131)...")
    monitor.add_stock(
        code='002131',
        name='利欧股份',
        cost_price=7.70,
        target_price_1=7.24,   # +10% 从当前价算
        target_price_2=7.90,   # +20%
        stop_loss=6.17,
        notes='套牢中，等待反弹'
    )

    # 添加远东传动
    print("\n2. 添加远东传动(002406)...")
    monitor.add_stock(
        code='002406',
        name='远东传动',
        cost_price=8.50,
        target_price_1=9.27,   # +10%
        target_price_2=10.12,  # +20%
        stop_loss=7.71,
        notes='接近成本价，关注突破'
    )

    print("\n" + "="*70)
    print("✅ 持仓设置完成！")
    print("="*70)

    # 显示持仓
    monitor.print_portfolio()

    # 立即检查一次
    print("\n" + "="*70)
    print("🔍 立即检查一次...")
    print("="*70)
    monitor.check_all()

    print("\n" + "="*70)
    print("💡 使用提示:")
    print("="*70)
    print("  查看持仓:   python scripts/portfolio_monitor.py --list")
    print("  手动检查:   python scripts/portfolio_monitor.py --check")
    print("  持续监控:   python scripts/portfolio_monitor.py --watch")
    print("  重置提醒:   python scripts/portfolio_monitor.py --reset")
    print("="*70)


if __name__ == "__main__":
    setup()

