# -*- coding: utf-8 -*-
"""
战法识别核心模块
实现孕线擒牛战法和底量超顶量战法
"""

import pandas as pd
import numpy as np
# 导入配置
try:
    from config.settings import PREGNANCY_CONFIG, BOTTOM_VOLUME_CONFIG
except ImportError:
    # 默认配置
    PREGNANCY_CONFIG = {
        'mother_change_pct_min': 2.0,
        'child_change_pct_max': 1.5,
        'volume_ratio_max': 0.8,
        'low_position_days': 20,
    }
    BOTTOM_VOLUME_CONFIG = {
        'top_period_start': -20,
        'top_period_end': -10,
        'bottom_period_start': -10,
        'bottom_period_end': 0,
        'volume_ratio_min': 1.2,
        'price_position_max': 0.85,
    }


def detect_pregnancy_line(kline_data, cfg=None):
    """
    检测孕线擒牛战法

    Args:
        kline_data: K线数据DataFrame
        cfg: 配置字典，使用默认配置如果不提供

    Returns:
        dict: 检测结果，包含是否符合、出现日期、详细信息
    """
    if kline_data is None or len(kline_data) < 10:
        return None

    if cfg is None:
        cfg = PREGNANCY_CONFIG
    results = []

    # 从后往前遍历，检查最近的孕线形态
    for i in range(len(kline_data) - 1, 1, -1):
        result = check_pregnancy_at(kline_data, i, cfg)
        if result:
            results.append(result)
            # 只取最近的一个
            break

    return results[0] if results else None


def check_pregnancy_at(kline_data, idx, cfg):
    """
    检查指定位置是否符合孕线擒牛战法
    """
    # 确保有足够的数据
    if idx < 1:
        return None

    mother = kline_data.iloc[idx - 1]
    child = kline_data.iloc[idx]

    # 检查母K线涨跌幅
    mother_change = abs(mother['pctChg'])
    if mother_change < cfg['mother_change_pct_min']:
        return None

    # 检查子K线涨跌幅
    child_change = abs(child['pctChg'])
    if child_change > cfg['child_change_pct_max']:
        return None

    # 检查孕线形态：子K线完全包含在母K线内部
    # 检查高低点
    if child['high'] >= mother['high'] or child['low'] <= mother['low']:
        return None

    # 检查实体部分
    mother_open = mother['open']
    mother_close = mother['close']
    mother_top = max(mother_open, mother_close)
    mother_bottom = min(mother_open, mother_close)

    child_open = child['open']
    child_close = child['close']
    child_top = max(child_open, child_close)
    child_bottom = min(child_open, child_close)

    if child_top >= mother_top or child_bottom <= mother_bottom:
        return None

    # 检查成交量萎缩
    if mother['volume'] <= 0:
        return None

    volume_ratio = child['volume'] / mother['volume']
    if volume_ratio > cfg['volume_ratio_max']:
        return None

    # 检查相对低位
    # 取最近20日的最高价
    start_idx = max(0, idx - cfg['low_position_days'])
    period_data = kline_data.iloc[start_idx:idx + 1]
    period_high = period_data['high'].max()
    period_low = period_data['low'].min()

    # 计算当前位置
    if period_high == period_low:
        position = 0.5
    else:
        position = (child['close'] - period_low) / (period_high - period_low)

    # 相对低位判断：低于中间位置
    if position > 0.6:
        return None

    return {
        'strategy': '孕线擒牛战法',
        'date': child['date'],
        'mother_date': mother['date'],
        'child_date': child['date'],
        'mother_change': mother_change,
        'child_change': child_change,
        'volume_ratio': volume_ratio,
        'position': position,
        'mother_candle': {
            'open': mother['open'],
            'high': mother['high'],
            'low': mother['low'],
            'close': mother['close'],
            'volume': mother['volume'],
        },
        'child_candle': {
            'open': child['open'],
            'high': child['high'],
            'low': child['low'],
            'close': child['close'],
            'volume': child['volume'],
        },
    }


def detect_bottom_volume(kline_data, cfg=None):
    """
    检测底量超顶量战法

    Args:
        kline_data: K线数据DataFrame
        cfg: 配置字典，使用默认配置如果不提供

    Returns:
        dict: 检测结果
    """
    if kline_data is None or len(kline_data) < 20:
        return None

    if cfg is None:
        cfg = BOTTOM_VOLUME_CONFIG

    # 确定区间
    total_len = len(kline_data)

    # 顶部区间：10-20日前
    top_start = max(0, total_len + cfg['top_period_start'])
    top_end = max(0, total_len + cfg['top_period_end'])

    # 底部区间：最近10日
    bottom_start = max(0, total_len + cfg['bottom_period_start'])
    bottom_end = total_len

    if top_end <= top_start or bottom_end <= bottom_start:
        return None

    top_period = kline_data.iloc[top_start:top_end]
    bottom_period = kline_data.iloc[bottom_start:bottom_end]

    if len(top_period) < 5 or len(bottom_period) < 5:
        return None

    # 计算成交量
    top_avg_volume = top_period['volume'].mean()
    bottom_avg_volume = bottom_period['volume'].mean()

    if top_avg_volume <= 0:
        return None

    volume_ratio = bottom_avg_volume / top_avg_volume

    # 检查成交量是否超过
    if volume_ratio < cfg['volume_ratio_min']:
        return None

    # 检查价格位置
    top_high = top_period['high'].max()
    current_close = kline_data.iloc[-1]['close']
    price_ratio = current_close / top_high

    if price_ratio > cfg['price_position_max']:
        return None

    # 检查价量配合：底部上涨放量，下跌缩量
    price_volume_score = check_price_volume_coordination(bottom_period)

    return {
        'strategy': '底量超顶量战法',
        'date': kline_data.iloc[-1]['date'],
        'top_avg_volume': top_avg_volume,
        'bottom_avg_volume': bottom_avg_volume,
        'volume_ratio': volume_ratio,
        'top_high': top_high,
        'current_close': current_close,
        'price_ratio': price_ratio,
        'price_volume_score': price_volume_score,
        'top_period_dates': (top_period.iloc[0]['date'], top_period.iloc[-1]['date']),
        'bottom_period_dates': (bottom_period.iloc[0]['date'], bottom_period.iloc[-1]['date']),
    }


def check_price_volume_coordination(period_data):
    """
    检查价量配合情况

    Returns:
        float: 评分 0-1，越高越好
    """
    if len(period_data) < 3:
        return 0.5

    score = 0.0
    count = 0

    for i in range(1, len(period_data)):
        prev = period_data.iloc[i - 1]
        curr = period_data.iloc[i]

        price_change = curr['close'] - prev['close']
        volume_change = curr['volume'] - prev['volume']

        # 上涨放量
        if price_change > 0 and volume_change > 0:
            score += 1.0
        # 下跌缩量
        elif price_change < 0 and volume_change < 0:
            score += 1.0
        # 上涨缩量或下跌放量，不太好
        else:
            score += 0.3

        count += 1

    return score / count if count > 0 else 0.0


def detect_all_strategies(kline_data, pregnancy_cfg=None, bottom_volume_cfg=None):
    """
    检测所有战法

    Args:
        kline_data: K线数据DataFrame
        pregnancy_cfg: 孕线战法配置
        bottom_volume_cfg: 底量超顶量战法配置

    Returns:
        list: 符合条件的战法结果列表
    """
    results = []

    # 检测孕线擒牛
    pregnancy = detect_pregnancy_line(kline_data, pregnancy_cfg)
    if pregnancy:
        results.append(pregnancy)

    # 检测底量超顶量
    bottom_volume = detect_bottom_volume(kline_data, bottom_volume_cfg)
    if bottom_volume:
        results.append(bottom_volume)

    return results
