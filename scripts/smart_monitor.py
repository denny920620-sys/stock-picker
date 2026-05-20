
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
智能交易日监控脚本
- 开盘前后检查一次
- 交易时间每30分钟检查一次
"""
import sys
from pathlib import Path
import time
from datetime import datetime, time as dt_time

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.portfolio_monitor import PortfolioMonitor


def is_trading_day():
    """判断是否为交易日（简化版：周一到周五）"""
    weekday = datetime.now().weekday()  # 0=周一, 6=周日
    return weekday < 5


def is_trading_hour():
    """判断是否为交易时间"""
    now = datetime.now().time()
    # A股交易时间：9:30-11:30, 13:00-15:00
    morning_start = dt_time(9, 30)
    morning_end = dt_time(11, 30)
    afternoon_start = dt_time(13, 0)
    afternoon_end = dt_time(15, 0)

    return (morning_start <= now <= morning_end) or (afternoon_start <= now <= afternoon_end)


def is_around_open():
    """判断是否为开盘前后（9:00-10:00）"""
    now = datetime.now().time()
    return dt_time(9, 0) <= now <= dt_time(10, 0)


def get_next_check_time():
    """计算下次检查的等待时间（秒）"""
    now = datetime.now()

    if not is_trading_day():
        print("  现在是非交易日，1小时后再检查...")
        return 3600

    if is_around_open():
        print("  开盘时段，15分钟后检查...")
        return 900

    if is_trading_hour():
        print("  交易时间，30分钟后检查...")
        return 1800

    print("  非交易时间，10分钟后再检查...")
    return 600


def smart_monitor():
    """智能监控主循环"""
    print("="*70)
    print("  智能交易日监控启动")
    print("="*70)
    print("  监控规则:")
    print("  - 交易日 9:00-10:00: 每15分钟检查一次")
    print("  - 交易日 9:30-11:30, 13:00-15:00: 每30分钟检查一次")
    print("  - 按 Ctrl+C 停止监控")
    print("="*70)

    monitor = PortfolioMonitor()

    last_check_date = None
    open_check_done = False

    try:
        while True:
            now = datetime.now()
            today_str = now.strftime('%Y-%m-%d')

            if last_check_date != today_str:
                open_check_done = False
                last_check_date = today_str

            print("\n" + "="*70)
            print(f"  {now.strftime('%Y-%m-%d %H:%M:%S')}")
            print("="*70)

            if not is_trading_day():
                print("  今天是非交易日，休息中...")
            else:
                if is_around_open() and not open_check_done:
                    print("  开盘时段，进行开盘检查...")
                    monitor.check_all()
                    open_check_done = True
                elif is_trading_hour():
                    print("  交易时间，进行常规检查...")
                    monitor.check_all()
                else:
                    print("  非交易时段，跳过")

            wait_seconds = get_next_check_time()
            print(f"\n  休眠 {wait_seconds/60:.1f} 分钟...")

            for _ in range(int(wait_seconds / 10)):
                time.sleep(10)

    except KeyboardInterrupt:
        print("\n\n" + "="*70)
        print("  监控已停止")
        print("="*70)
    except Exception as e:
        print(f"\n  监控出错: {e}")


def check_once():
    """仅检查一次"""
    print("="*70)
    print("  一次性检查")
    print("="*70)

    monitor = PortfolioMonitor()
    now = datetime.now()

    print(f"  时间: {now.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  交易日: {'是' if is_trading_day() else '否'}")
    print(f"  交易时间: {'是' if is_trading_hour() else '否'}")
    print(f"  开盘时段: {'是' if is_around_open() else '否'}")

    monitor.check_all()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='智能交易日监控')
    parser.add_argument('--once', action='store_true', help='仅检查一次')
    parser.add_argument('--daemon', action='store_true', help='持续监控模式')

    args = parser.parse_args()

    if args.once:
        check_once()
    else:
        smart_monitor()

