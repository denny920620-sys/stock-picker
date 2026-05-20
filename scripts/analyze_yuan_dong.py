
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
远东传动深度分析脚本 - 针对持仓成本8.5元
"""
import sys
from pathlib import Path
import io

# 设置输出编码为utf-8
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.core.data import login, logout, get_kline_data
from backend.core.indicators import calculate_macd, calculate_volume_indicators, calculate_ma
from backend.core.strategies import generate_engulfing_signals
from datetime import datetime
import pandas as pd
import numpy as np


def analyze_yuan_dong(stock_code='002406', cost_price=8.5):
    """深度分析远东传动"""
    print("="*70)
    print("远东传动（002406）深度分析报告")
    print(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"持仓成本: {cost_price:.2f}元")
    print("="*70)
    print()

    try:
        # 登录
        login()

        # 获取更长周期的数据
        print("正在获取K线数据...")
        kline_60 = get_kline_data(stock_code, days=60)
        kline_120 = get_kline_data(stock_code, days=120)

        if kline_60 is None or len(kline_60) < 20:
            print("数据不足，无法分析")
            return

        print(f"获取到 {len(kline_60)} 条K线数据")
        print(f"日期范围: {kline_60.iloc[0]['date']} ~ {kline_60.iloc[-1]['date']}")
        print()

        # 最新行情
        latest = kline_60.iloc[-1]
        current_price = latest['close']
        pct_chg = latest['pctChg']

        print("-"*70)
        print("📊 最新行情")
        print("-"*70)
        print(f"日期:    {latest['date']}")
        print(f"收盘:    {current_price:.2f}元")
        print(f"涨跌:    {pct_chg:+.2f}%")
        print(f"成交量:  {latest['volume']:,.0f}")
        print(f"换手率:  {latest['turn']:.2f}%")
        print()

        # 持仓盈亏分析
        print("-"*70)
        print("💰 持仓盈亏分析")
        print("-"*70)
        profit_loss_pct = (current_price - cost_price) / cost_price * 100
        profit_loss_abs = current_price - cost_price
        print(f"当前价格:  {current_price:.2f}元")
        print(f"持仓成本:  {cost_price:.2f}元")
        print(f"盈亏金额:  {profit_loss_abs:+.2f}元")
        print(f"盈亏比例:  {profit_loss_pct:+.2f}%")

        if profit_loss_pct < -5:
            print("状态:    ⚠️  套牢中，注意风险")
        elif profit_loss_pct < 0:
            print("状态:    📉 小幅亏损，观望中")
        elif profit_loss_pct < 5:
            print("状态:    ✅ 小幅盈利")
        else:
            print("状态:    🚀 盈利可观")
        print()

        # 技术指标分析
        print("-"*70)
        print("📈 技术指标分析")
        print("-"*70)

        # 列名兼容
        col_mapping = {
            'date': '日期',
            'open': '开盘价',
            'high': '最高价',
            'low': '最低价',
            'close': '收盘价',
            'volume': '成交量',
            'turn': '换手率'
        }
        df_analysis = kline_60.rename(columns=col_mapping).copy()

        # 计算指标
        df_analysis = calculate_macd(df_analysis)
        df_analysis = calculate_volume_indicators(df_analysis)
        df_analysis = calculate_ma(df_analysis)

        # MACD分析
        latest_macd = df_analysis.iloc[-1]
        dif = latest_macd['DIF']
        dea = latest_macd['DEA']
        macd_bar = latest_macd['MACD柱']

        print("\n【MACD指标】")
        print(f"  DIF:    {dif:.4f}")
        print(f"  DEA:    {dea:.4f}")
        print(f"  MACD柱: {macd_bar:.4f}")
        if dif > dea:
            print(f"  状态:   🟢 DIF在DEA上方，多头市场")
        else:
            print(f"  状态:   🔴 DIF在DEA下方，空头市场")
        if macd_bar > 0:
            print(f"  动能:   🟢 正动能柱")
        else:
            print(f"  动能:   🔴 负动能柱")

        # 均线分析
        print("\n【均线系统】")
        ma5 = latest_macd.get('SMA5', None)
        ma10 = latest_macd.get('SMA10', None)
        ma20 = latest_macd.get('SMA20', None)

        if ma5 is not None:
            status = "🟢 价格在均线上方" if current_price > ma5 else "🔴 价格在均线下方"
            print(f"  SMA5:   {ma5:.2f}  {status}")
        if ma10 is not None:
            status = "🟢 价格在均线上方" if current_price > ma10 else "🔴 价格在均线下方"
            print(f"  SMA10:  {ma10:.2f}  {status}")
        if ma20 is not None:
            status = "🟢 价格在均线上方" if current_price > ma20 else "🔴 价格在均线下方"
            print(f"  SMA20:  {ma20:.2f}  {status}")

        # 成交量分析
        print("\n【成交量分析】")
        avg_vol_5 = df_analysis['5日均量'].iloc[-1]
        vol_ratio = latest['volume'] / avg_vol_5 if avg_vol_5 > 0 else 1
        print(f"  5日均量:  {avg_vol_5:,.0f}")
        print(f"  量比:     {vol_ratio:.2f}")
        if vol_ratio > 1.5:
            print("  状态:     🟢 放量")
        elif vol_ratio < 0.7:
            print("  状态:     🔴 缩量")
        else:
            print("  状态:     ⚪ 正常")

        # 支撑压力位
        print("\n【支撑压力位】")
        if len(kline_60) >= 20:
            recent_20 = kline_60.tail(20)
            high_20 = recent_20['high'].max()
            low_20 = recent_20['low'].min()
            mid_20 = (high_20 + low_20) / 2
            print(f"  20日高点:  {high_20:.2f} (压力位)")
            print(f"  20日低点:  {low_20:.2f} (支撑位)")
            print(f"  中轴线:   {mid_20:.2f}")

            if current_price > mid_20:
                print("  位置:     🟢 偏强势区间")
            else:
                print("  位置:     🔴 偏弱势区间")

        # 历史走势回顾
        print()
        print("-"*70)
        print("📅 历史走势回顾（近60日）")
        print("-"*70)
        max_price = kline_60['high'].max()
        min_price = kline_60['low'].min()
        max_date = kline_60.loc[kline_60['high'].idxmax(), 'date']
        min_date = kline_60.loc[kline_60['low'].idxmin(), 'date']

        print(f"60日最高价: {max_price:.2f} ({max_date})")
        print(f"60日最低价: {min_price:.2f} ({min_date})")
        print(f"当前相对位置: {(current_price - min_price) / (max_price - min_price) * 100:.1f}%")

        # 战法信号回顾
        print()
        print("-"*70)
        print("🎯 战法信号回顾")
        print("-"*70)
        try:
            col_mapping_rev = {v: k for k, v in col_mapping.items()}
            df_for_strategy = df_analysis.rename(columns=col_mapping_rev).copy()
            signals_df = generate_engulfing_signals(df_analysis)

            if '买入信号' in signals_df.columns:
                buy_signals = signals_df[signals_df['买入信号']]
                if len(buy_signals) > 0:
                    print(f"近60日共出现 {len(buy_signals)} 次买入信号:")
                    for _, row in buy_signals.tail(3).iterrows():
                        date = row.get('日期', row.get('date', 'N/A'))
                        close = row.get('收盘价', row.get('close', 0))
                        print(f"  - {date}: 收盘价{close:.2f}")
                else:
                    print("近60日无买入信号")

            # 最近一次孕线形态
            if '看涨孕线' in signals_df.columns:
                engulfing_signals = signals_df[signals_df['看涨孕线']]
                if len(engulfing_signals) > 0:
                    last_engulfing = engulfing_signals.iloc[-1]
                    date = last_engulfing.get('日期', last_engulfing.get('date', 'N/A'))
                    close = last_engulfing.get('收盘价', last_engulfing.get('close', 0))
                    print(f"\n最近一次看涨孕线: {date}, 收盘价{close:.2f}")

        except Exception as e:
            print(f"策略分析跳过: {e}")

        # 操作建议
        print()
        print("-"*70)
        print("💡 操作建议")
        print("-"*70)

        # 根据当前状况给出建议
        suggestions = []

        # 盈亏状况
        if profit_loss_pct < -10:
            suggestions.append("📌 套牢较深，不建议盲目割肉，可考虑在低位适当补仓降低成本")
        elif profit_loss_pct < -5:
            suggestions.append("📌 中度套牢，等待反弹机会，可在重要支撑位补仓")
        elif profit_loss_pct < 0:
            suggestions.append("📌 轻度套牢，可继续持有观望，关注支撑位表现")
        elif profit_loss_pct < 5:
            suggestions.append("📌 小幅盈利，可设止盈保护利润，同时关注上方压力")
        else:
            suggestions.append("📌 盈利可观，建议分批止盈，保护胜利果实")

        # 技术面建议
        if dif > dea and ma20 is not None and current_price > ma20:
            suggestions.append("📌 技术面偏强，可继续持有，观察能否突破压力位")
        elif dif < dea and ma20 is not None and current_price < ma20:
            suggestions.append("📌 技术面偏弱，注意风险，可考虑在反弹时减仓")

        # 止损止盈建议
        if len(kline_60) >= 10:
            recent_low = kline_60.tail(10)['low'].min()
            stop_loss = recent_low * 0.97
            target_1 = current_price * 1.10
            target_2 = current_price * 1.20

            suggestions.append(f"📌 止损位建议: {stop_loss:.2f} (近期低点下方3%)")
            if current_price < cost_price:
                suggestions.append(f"📌 解套目标: {cost_price:.2f} (成本价)")
            suggestions.append(f"📌 第一目标: {target_1:.2f} (+10%)")
            suggestions.append(f"📌 第二目标: {target_2:.2f} (+20%)")

            # 卖出提醒条件
            print()
            print("🔔 预设卖出提醒条件")
            print("-"*70)
            print(f"  - 到达成本价: {cost_price:.2f}元")
            print(f"  - 到达第一目标: {target_1:.2f}元 (+10%)")
            print(f"  - 到达第二目标: {target_2:.2f}元 (+20%)")
            print(f"  - MACD死叉信号")
            print(f"  - 跌破止损位: {stop_loss:.2f}元")

        for s in suggestions:
            print(s)

        print()
        print("-"*70)
        print("📊 总结")
        print("-"*70)
        print(f"远东传动当前价格 {current_price:.2f} 元，你的成本 {cost_price:.2f} 元，")
        print(f"目前 {profit_loss_pct:+.2f}%。")
        print()
        print("建议结合大盘走势、板块轮动以及公司基本面综合判断。")
        print("投资有风险，决策需谨慎！")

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
    print("="*70)
    print("分析完成")
    print("="*70)
    return current_price


if __name__ == "__main__":
    analyze_yuan_dong('002406', 8.5)

