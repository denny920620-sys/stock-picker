#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
单只股票分析脚本
"""
import sys
import argparse
from pathlib import Path
import io

# 设置输出编码为utf-8
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.core.data import login, logout, get_kline_data
from backend.core.strategies import detect_all_strategies, generate_engulfing_signals
from backend.core.indicators import calculate_macd, calculate_volume_indicators, calculate_ma
from datetime import datetime


def analyze_stock(stock_code: str):
    """分析单只股票"""
    print("="*60)
    print(f"股票分析: {stock_code}")
    print(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    print()

    try:
        # 登录
        login()

        # 获取数据
        print("正在获取K线数据...")
        kline = get_kline_data(stock_code, days=60)

        if kline is None or len(kline) < 20:
            print("数据不足，无法分析")
            return

        print(f"获取到 {len(kline)} 条K线数据")
        print(f"日期范围: {kline.iloc[0]['date']} ~ {kline.iloc[-1]['date']}")
        print()

        # 战法检测
        print("正在检测战法信号...")
        signals = detect_all_strategies(kline)

        if signals:
            print(f"\n发现 {len(signals)} 个战法信号:")
            for sig in signals:
                print(f"  [信号] {sig['strategy']} (信号日期: {sig['date']})")
                if 'volume_ratio' in sig:
                    print(f"     量比: {sig['volume_ratio']:.2f}")
                if 'price_ratio' in sig:
                    print(f"     价比: {sig['price_ratio']:.2f}")
        else:
            print("  未发现战法信号")

        print()

        # 计算指标
        print("正在计算技术指标...")

        # 列名兼容 - 支持中英文
        col_mapping = {
            'date': '日期',
            'open': '开盘价',
            'high': '最高价',
            'low': '最低价',
            'close': '收盘价',
            'volume': '成交量',
            'turn': '换手率'
        }
        df_analysis = kline.rename(columns=col_mapping).copy()

        try:
            df_analysis = calculate_macd(df_analysis)
            df_analysis = calculate_volume_indicators(df_analysis)
            df_analysis = calculate_ma(df_analysis)
            print("  指标计算完成")
        except Exception as e:
            print(f"  指标计算跳过: {e}")

        # 显示最新行情
        print("\n最新行情:")
        latest = kline.iloc[-1]
        print(f"  日期: {latest['date']}")
        print(f"  收盘: {latest['close']:.2f}")
        print(f"  涨跌: {latest['pctChg']:.2f}%")
        print(f"  成交量: {latest['volume']:.0f}")
        if 'turn' in latest:
            print(f"  换手率: {latest['turn']:.2f}%")

        # 孕线策略分析
        print("\n孕线擒牛策略分析:")
        try:
            col_mapping_rev = {v: k for k, v in col_mapping.items()}
            df_for_strategy = df_analysis.rename(columns=col_mapping_rev).copy()
            signals_df = generate_engulfing_signals(df_analysis)

            if '买入信号' in signals_df.columns and signals_df['买入信号'].iloc[-1]:
                print("  [买入] 当前满足买入条件!")
            else:
                recent_buy = signals_df[signals_df['买入信号']].tail(3)
                if len(recent_buy) > 0:
                    print(f"  最近 {len(recent_buy)} 次买入信号:")
                    for _, row in recent_buy.iterrows():
                        date = row.get('日期', row.get('date', 'N/A'))
                        print(f"    - {date}")
                else:
                    print("  近期无买入信号")
        except Exception as e:
            print(f"  策略分析跳过: {e}")

    except Exception as e:
        print(f"分析失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            logout()
        except:
            pass

    print()
    print("="*60)
    print("分析完成")
    print("="*60)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='单只股票分析')
    parser.add_argument('--code', type=str, required=True,
                        help='股票代码，如 002278 或 sz.002278')

    args = parser.parse_args()

    analyze_stock(args.code)


if __name__ == "__main__":
    main()
