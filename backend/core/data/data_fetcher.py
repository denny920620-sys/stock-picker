# -*- coding: utf-8 -*-
"""
数据获取模块 - 封装baostock API
"""

import baostock as bs
import pandas as pd
from datetime import datetime, timedelta
# 导入配置
try:
    from config.settings import (
        PREGNANCY_CONFIG,
        BOTTOM_VOLUME_CONFIG,
        STOCK_POOL_CONFIG
    )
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
    STOCK_POOL_CONFIG = {
        'exclude_st': True,
        'exclude_chuangye': True,
        'exclude_kcb': True,
        'include_sh_mainboard': True,
        'include_sz_mainboard': True,
    }


def login():
    """登录baostock"""
    lg = bs.login()
    if lg.error_code != '0':
        raise Exception(f'登录失败: {lg.error_msg}')
    return lg


def logout():
    """登出baostock"""
    bs.logout()


def get_stock_pool():
    """
    获取符合条件的股票池

    Returns:
        DataFrame: 包含code, code_name的股票列表
    """
    lg = login()

    # 直接获取股票基本信息
    rs = bs.query_stock_basic()
    basic_info = []
    while (rs.error_code == '0') & rs.next():
        basic_info.append(rs.get_row_data())

    df = pd.DataFrame(
        basic_info,
        columns=['code', 'code_name', 'ipoDate', 'outDate', 'type', 'status']
    )

    # 过滤股票
    df = filter_stock_pool(df)

    logout()
    return df


def filter_stock_pool(df, cfg=None):
    """
    根据配置过滤股票池
    """
    if cfg is None:
        cfg = STOCK_POOL_CONFIG

    # 只保留上市状态的股票
    df = df[df['status'] == '1']

    # 只保留股票(type=1)
    df = df[df['type'] == '1']

    filtered = []

    for _, row in df.iterrows():
        code = row['code']
        code_name = row['code_name']

        # 提取6位数字代码
        if '.' in code:
            num_code = code.split('.')[1]
        else:
            num_code = code

        # 检查股票类型
        is_valid = False

        # 沪市主板: 600, 601, 603, 605
        if cfg['include_sh_mainboard'] and num_code.startswith(('600', '601', '603', '605')):
            is_valid = True

        # 深市主板: 000, 001, 002, 003
        if cfg['include_sz_mainboard'] and num_code.startswith(('000', '001', '002', '003')):
            is_valid = True

        # 排除创业板: 300开头
        if cfg['exclude_chuangye'] and num_code.startswith('300'):
            is_valid = False

        # 排除科创板: 688开头
        if cfg['exclude_kcb'] and num_code.startswith('688'):
            is_valid = False

        # 排除ST
        if cfg['exclude_st'] and 'ST' in code_name:
            is_valid = False

        if is_valid:
            filtered.append(row)

    return pd.DataFrame(filtered)


def get_kline_data(stock_code, days=30):
    """
    获取单只股票最近N日K线数据

    Args:
        stock_code: 股票代码 (如 sh.600000)
        days: 获取天数

    Returns:
        DataFrame: K线数据
    """
    # 计算日期范围
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days * 2)  # 多取一些以防停牌

    start_str = start_date.strftime('%Y-%m-%d')
    end_str = end_date.strftime('%Y-%m-%d')

    # 转换股票代码格式
    if not stock_code.startswith(('sh.', 'sz.')):
        if stock_code.startswith(('600', '601', '603', '605', '688')):
            stock_code = f'sh.{stock_code}'
        else:
            stock_code = f'sz.{stock_code}'

    # 查询数据
    rs = bs.query_history_k_data_plus(
        stock_code,
        "date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,pctChg,isST",
        start_date=start_str,
        end_date=end_str,
        frequency="d",
        adjustflag="3",
    )

    data_list = []
    while (rs.error_code == '0') & rs.next():
        data_list.append(rs.get_row_data())

    if not data_list:
        return None

    # 转换为DataFrame
    df = pd.DataFrame(
        data_list,
        columns=['date', 'code', 'open', 'high', 'low', 'close', 'preclose',
                 'volume', 'amount', 'turn', 'tradestatus', 'pctChg', 'isST']
    )

    # 转换数值类型
    numeric_cols = ['open', 'high', 'low', 'close', 'preclose', 'volume',
                    'amount', 'turn', 'pctChg']
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    # 只保留交易日
    df = df[df['tradestatus'] == '1']

    # 取最近days天
    df = df.tail(days).reset_index(drop=True)

    return df


def get_kline_data_batch(stock_codes, days=30):
    """
    批量获取K线数据
    """
    login()

    results = {}
    for code in stock_codes:
        try:
            kline = get_kline_data(code, days)
            if kline is not None and len(kline) > 0:
                results[code] = kline
        except Exception as e:
            print(f'获取 {code} 数据失败: {e}')

    logout()
    return results
