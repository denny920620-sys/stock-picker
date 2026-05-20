# -*- coding: utf-8 -*-
"""
报告生成模块
"""

import os
from datetime import datetime
import config


def generate_detailed_report(stock_code, stock_name, strategy_results, kline_data):
    """
    生成单只股票的详细分析报告

    Returns:
        str: Markdown格式的报告
    """
    lines = []
    lines.append(f'## 📊 {stock_name}（{stock_code}）\n')

    # 战法识别部分
    strategy_names = [r['strategy'] for r in strategy_results]
    if len(strategy_names) > 1:
        lines.append(f'### 战法识别\n- 符合战法：**双战法共振**（{"、".join(strategy_names)}）\n')
    else:
        lines.append(f'### 战法识别\n- 符合战法：**{strategy_names[0]}**\n')

    for result in strategy_results:
        if result['strategy'] == '孕线擒牛战法':
            lines.append(generate_pregnancy_report(result))
        elif result['strategy'] == '底量超顶量战法':
            lines.append(generate_bottom_volume_report(result))

    # K线形态说明
    lines.append(generate_kline_summary(kline_data, strategy_results))

    # 量能分析
    lines.append(generate_volume_analysis(kline_data, strategy_results))

    # 技术面简评
    lines.append(generate_technical_analysis(kline_data))

    # 操作建议
    lines.append(generate_operation_suggestion(strategy_results, kline_data))

    lines.append('\n---\n')

    return '\n'.join(lines)


def generate_pregnancy_report(result):
    """生成孕线战法的详细说明"""
    lines = []
    lines.append(f'- 出现日期：{result["date"]}\n')
    lines.append(f'\n### 孕线形态说明\n')
    lines.append(f'- **母K线**（{result["mother_date"]}）：\n')
    lines.append(f'  - 涨跌幅：{result["mother_change"]:.2f}%\n')
    lines.append(f'  - 成交量：{result["mother_candle"]["volume"]:.0f}\n')
    lines.append(f'  - 高低点：{result["mother_candle"]["high"]:.2f} / {result["mother_candle"]["low"]:.2f}\n')
    lines.append(f'- **子K线**（{result["child_date"]}）：\n')
    lines.append(f'  - 涨跌幅：{result["child_change"]:.2f}%\n')
    lines.append(f'  - 成交量：{result["child_candle"]["volume"]:.0f}\n')
    lines.append(f'  - 高低点：{result["child_candle"]["high"]:.2f} / {result["child_candle"]["low"]:.2f}\n')
    lines.append(f'- **量能萎缩比**：{result["volume_ratio"]:.2%}\n')
    lines.append(f'- **相对位置**：{result["position"]:.2%}（越低越好）\n')
    return '\n'.join(lines)


def generate_bottom_volume_report(result):
    """生成底量超顶量战法的详细说明"""
    lines = []
    lines.append(f'- 确认日期：{result["date"]}\n')
    lines.append(f'\n### 底量超顶量形态说明\n')
    lines.append(f'- **顶部区间**：{result["top_period_dates"][0]} 至 {result["top_period_dates"][1]}\n')
    lines.append(f'  - 平均成交量：{result["top_avg_volume"]:.0f}\n')
    lines.append(f'  - 区间最高价：{result["top_high"]:.2f}\n')
    lines.append(f'- **底部区间**：{result["bottom_period_dates"][0]} 至 {result["bottom_period_dates"][1]}\n')
    lines.append(f'  - 平均成交量：{result["bottom_avg_volume"]:.0f}\n')
    lines.append(f'- **量能比**：{result["volume_ratio"]:.2f}倍\n')
    lines.append(f'- **当前价格**：{result["current_close"]:.2f}\n')
    lines.append(f'- **价格相对位置**：{result["price_ratio"]:.2%}\n')
    lines.append(f'- **价量配合评分**：{result["price_volume_score"]:.2%}\n')
    return '\n'.join(lines)


def generate_kline_summary(kline_data, strategy_results):
    """生成K线形态总结"""
    if kline_data is None or len(kline_data) < 5:
        return ''

    recent = kline_data.tail(5)
    curr = recent.iloc[-1]

    lines = []
    lines.append('\n### K线形态说明\n')
    lines.append(f'- 最新交易日：{curr["date"]}\n')
    lines.append(f'- 收盘价：{curr["close"]:.2f}\n')
    lines.append(f'- 涨跌幅：{curr["pctChg"]:.2f}%\n')
    lines.append(f'- 成交量：{curr["volume"]:.0f}\n')

    # 最近5日走势
    trend = '震荡'
    if curr['close'] > recent.iloc[0]['close'] * 1.05:
        trend = '上涨'
    elif curr['close'] < recent.iloc[0]['close'] * 0.95:
        trend = '下跌'
    lines.append(f'- 最近5日走势：{trend}\n')

    return '\n'.join(lines)


def generate_volume_analysis(kline_data, strategy_results):
    """生成量能分析"""
    if kline_data is None or len(kline_data) < 10:
        return ''

    recent = kline_data.tail(10)
    avg_vol = recent['volume'].mean()
    curr_vol = recent.iloc[-1]['volume']

    lines = []
    lines.append('\n### 量能分析\n')
    lines.append(f'- 10日均量：{avg_vol:.0f}\n')
    lines.append(f'- 最新成交量：{curr_vol:.0f}\n')

    vol_ratio = curr_vol / avg_vol if avg_vol > 0 else 1.0
    if vol_ratio > 1.5:
        lines.append(f'- 量能状态：**放量**（{vol_ratio:.2f}倍）\n')
    elif vol_ratio < 0.7:
        lines.append(f'- 量能状态：**缩量**（{vol_ratio:.2f}倍）\n')
    else:
        lines.append(f'- 量能状态：正常\n')

    return '\n'.join(lines)


def generate_technical_analysis(kline_data):
    """生成技术面简评"""
    if kline_data is None or len(kline_data) < 10:
        return ''

    recent = kline_data.tail(20)
    curr = recent.iloc[-1]

    # 计算支撑压力位
    high_20 = recent['high'].max()
    low_20 = recent['low'].min()

    lines = []
    lines.append('\n### 技术面简评\n')
    lines.append(f'- 20日最高价：{high_20:.2f}\n')
    lines.append(f'- 20日最低价：{low_20:.2f}\n')

    # 简单的支撑压力判断
    if curr['close'] > (high_20 + low_20) / 2:
        lines.append(f'- 位置：偏强势区间\n')
        lines.append(f'- 压力位：{high_20:.2f}\n')
        lines.append(f'- 支撑位：{(high_20 + low_20) / 2:.2f}\n')
    else:
        lines.append(f'- 位置：偏弱势区间\n')
        lines.append(f'- 压力位：{(high_20 + low_20) / 2:.2f}\n')
        lines.append(f'- 支撑位：{low_20:.2f}\n')

    return '\n'.join(lines)


def generate_operation_suggestion(strategy_results, kline_data):
    """生成操作建议"""
    lines = []
    lines.append('\n### 操作建议\n')

    # 根据战法类型给出建议
    has_pregnancy = any(r['strategy'] == '孕线擒牛战法' for r in strategy_results)
    has_bottom = any(r['strategy'] == '底量超顶量战法' for r in strategy_results)

    if has_pregnancy and has_bottom:
        lines.append('- **建议仓位**：30-50%\n')
        lines.append('- **介入位置**：可考虑在当前价位附近分批介入\n')
        lines.append('- **心态**：双战法共振，成功率相对较高，但仍需严格风控\n')
    elif has_pregnancy:
        lines.append('- **建议仓位**：20-30%\n')
        lines.append('- **介入位置**：等待确认信号，如放量上涨可跟进\n')
        lines.append('- **心态**：孕线是反转信号，需确认后续走势\n')
    else:
        lines.append('- **建议仓位**：20-40%\n')
        lines.append('- **介入位置**：可考虑在回调时分批介入\n')
        lines.append('- **心态**：底量超顶量表明有资金关注，耐心持有\n')

    # 止损位建议
    if kline_data is not None and len(kline_data) > 5:
        recent_low = kline_data.tail(10)['low'].min()
        curr_close = kline_data.iloc[-1]['close']
        lines.append(f'- **止损位**：可设在 {recent_low * 0.97:.2f} 附近（近期低点下方3%）\n')
        lines.append(f'- **第一目标位**：{curr_close * 1.10:.2f}（10%空间）\n')

    lines.append('\n⚠️ **免责声明**：以上建议仅供参考，不构成投资建议。股市有风险，投资需谨慎！\n')

    return '\n'.join(lines)


def generate_final_report(all_results, output_filename):
    """
    生成最终的完整报告并保存

    Args:
        all_results: 所有符合条件的股票结果列表
        output_filename: 输出文件名
    """
    lines = []

    # 标题
    lines.append('# 🎯 A股战法选股结果\n')
    lines.append(f'> 生成时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n')
    lines.append(f'> 分析周期：最近{config.DAYS_TO_ANALYZE}个交易日\n')
    lines.append('\n---\n')

    # 摘要
    lines.append(f'## 📈 筛选结果摘要\n')
    lines.append(f'- 共筛选出 **{len(all_results)}** 只符合条件的股票\n')

    # 分类统计
    pregnancy_count = sum(1 for r in all_results if any(s['strategy'] == '孕线擒牛战法' for s in r['strategies']))
    bottom_count = sum(1 for r in all_results if any(s['strategy'] == '底量超顶量战法' for s in r['strategies']))
    both_count = sum(1 for r in all_results if len(r['strategies']) > 1)

    lines.append(f'- 孕线擒牛战法：{pregnancy_count} 只\n')
    lines.append(f'- 底量超顶量战法：{bottom_count} 只\n')
    lines.append(f'- 双战法共振：{both_count} 只\n')
    lines.append('\n---\n')

    # 股票列表快速预览
    if all_results:
        lines.append('## 📋 股票列表\n')
        lines.append('| 代码 | 名称 | 符合战法 |\n')
        lines.append('|------|------|----------|\n')
        for r in all_results:
            code = r['stock_code']
            # 去掉sh.或sz.前缀
            if '.' in code:
                code = code.split('.')[1]
            name = r['stock_name']
            strategies = '、'.join([s['strategy'] for s in r['strategies']])
            lines.append(f'| {code} | {name} | {strategies} |\n')
        lines.append('\n---\n')

    # 详细分析
    lines.append('## 🔍 详细分析\n')
    for r in all_results:
        report = generate_detailed_report(
            r['stock_code'],
            r['stock_name'],
            r['strategies'],
            r['kline_data'],
        )
        lines.append(report)

    # 保存文件
    with open(output_filename, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    return len(all_results)
