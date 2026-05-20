# -*- coding: utf-8 -*-
"""
战法选股系统配置
"""

import os
from datetime import datetime

# 数据获取配置
DAYS_TO_ANALYZE = 10  # 分析最近多少个交易日
DAYS_FOR_BOTTOM_VOLUME = 20  # 底量超顶量需要的数据天数

# 战法参数配置
PREGNANCY_CONFIG = {
    'mother_change_pct_min': 2.0,  # 母K线最小涨跌幅(%)
    'child_change_pct_max': 1.5,   # 子K线最大涨跌幅(%)
    'volume_ratio_max': 0.8,       # 子K线成交量相对母K线最大比例
    'low_position_days': 20,       # 判断低位的周期天数
}

BOTTOM_VOLUME_CONFIG = {
    'top_period_start': -20,  # 顶部区间开始位置（相对于当前）
    'top_period_end': -10,    # 顶部区间结束位置
    'bottom_period_start': -10,  # 底部区间开始位置
    'bottom_period_end': 0,      # 底部区间结束位置
    'volume_ratio_min': 1.2,     # 底量超顶量最小倍数
    'price_position_max': 0.85,  # 当前价格相对顶部最高价最大比例
}

# 输出配置
OUTPUT_DIR = r'D:\股票数据\战法选股'
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

def get_output_filename():
    """生成输出文件名"""
    today = datetime.now().strftime('%Y%m%d')
    return os.path.join(OUTPUT_DIR, f'战法选股结果_{today}.md')

# 股票池过滤配置
STOCK_POOL_CONFIG = {
    'exclude_st': True,           # 排除ST股票
    'exclude_chuangye': True,     # 排除创业板
    'exclude_kcb': True,          # 排除科创板
    'include_sh_mainboard': True, # 包含沪市主板
    'include_sz_mainboard': True, # 包含深市主板
}
