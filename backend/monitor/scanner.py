
"""
选股扫描器 - 定时扫描符合战法的股票
"""
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
import pandas as pd

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.core.data import get_stock_pool, get_kline_data, login, logout
from backend.core.strategies import detect_all_strategies


class StockScanner:
    """股票扫描器"""

    def __init__(self, strategies: Optional[List[str]] = None):
        """
        初始化扫描器

        Args:
            strategies: 要使用的策略列表，None表示使用所有策略
        """
        self.strategies = strategies
        self.results: List[Dict] = []

    def scan_all(self) -> List[Dict]:
        """
        扫描所有股票

        Returns:
            扫描结果列表
        """
        print(f"开始扫描，时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.results = []

        try:
            # 获取股票池
            print("获取股票池...")
            stock_pool = get_stock_pool()
            print(f"共 {len(stock_pool)} 只股票")

            # 遍历扫描
            count = 0
            for _, row in stock_pool.iterrows():
                count += 1
                code = row['code']
                name = row['code_name']

                if count % 50 == 0:
                    print(f"已扫描 {count}/{len(stock_pool)} 只股票...")

                try:
                    # 获取K线数据
                    kline = get_kline_data(code, days=60)
                    if kline is None or len(kline) < 20:
                        continue

                    # 检测战法
                    signals = detect_all_strategies(kline)

                    # 保存结果
                    for signal in signals:
                        result = {
                            'scan_date': datetime.now().strftime('%Y-%m-%d'),
                            'scan_time': datetime.now().strftime('%H:%M:%S'),
                            'stock_code': code,
                            'stock_name': name,
                            'strategy': signal.get('strategy'),
                            'signal_date': signal.get('date'),
                            'signal_data': signal
                        }
                        self.results.append(result)
                        print(f"  发现信号: {name}({code}) - {signal.get('strategy')}")

                except Exception as e:
                    print(f"扫描 {code} 失败: {e}")
                    continue

            print(f"扫描完成！共发现 {len(self.results)} 个信号")

        except Exception as e:
            print(f"扫描异常: {e}")
        finally:
            try:
                logout()
            except:
                pass

        return self.results

    def scan_single(self, stock_code: str) -> List[Dict]:
        """
        扫描单只股票

        Args:
            stock_code: 股票代码

        Returns:
            信号列表
        """
        results = []

        try:
            login()
            kline = get_kline_data(stock_code, days=60)

            if kline is not None and len(kline) >= 20:
                signals = detect_all_strategies(kline)
                for signal in signals:
                    results.append({
                        'stock_code': stock_code,
                        'strategy': signal.get('strategy'),
                        'signal_date': signal.get('date'),
                        'signal_data': signal
                    })
        finally:
            logout()

        return results

    def get_results(self) -> List[Dict]:
        """获取扫描结果"""
        return self.results

    def print_summary(self):
        """打印扫描摘要"""
        if not self.results:
            print("未发现任何信号")
            return

        print("\n" + "="*50)
        print("扫描摘要")
        print("="*50)

        # 按策略分组统计
        from collections import defaultdict
        strategy_count = defaultdict(int)
        for r in self.results:
            strategy_count[r['strategy']] += 1

        for strategy, count in sorted(strategy_count.items(), key=lambda x: -x[1]):
            print(f"  {strategy}: {count} 只")

        print(f"\n总计: {len(self.results)} 个信号")
        print("="*50 + "\n")


def main():
    """主函数"""
    scanner = StockScanner()
    results = scanner.scan_all()
    scanner.print_summary()

    if results:
        print("信号列表:")
        for r in results:
            print(f"  {r['stock_name']}({r['stock_code']}) - {r['strategy']}")


if __name__ == "__main__":
    main()
