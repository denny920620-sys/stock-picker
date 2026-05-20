
"""
股票选股扫描脚本
"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.monitor.scanner import StockScanner
from datetime import datetime


def main():
    """主函数"""
    print("="*60)
    print("股票选股系统 - 战法扫描")
    print(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    print()

    # 创建扫描器
    scanner = StockScanner()

    # 执行扫描
    results = scanner.scan_all()

    # 打印摘要
    scanner.print_summary()

    # 输出详细结果
    if results:
        print("\n详细信号列表:")
        print("-"*60)
        for r in results:
            print(f"{r['stock_name']:10s}({r['stock_code']:10s}) - {r['strategy']:15s} - {r['signal_date']}")
        print("-"*60)

    print(f"\n完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()
