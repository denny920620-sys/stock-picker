
"""
项目配置文件
"""
from pathlib import Path

# 项目根目录
BASE_DIR = Path(__file__).parent.parent

# 数据目录
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# 输出目录
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# 股票数据保存路径（兼容原有习惯）
STOCK_DATA_DIR = Path(r"D:\股票数据")
if not STOCK_DATA_DIR.exists():
    STOCK_DATA_DIR = DATA_DIR

# 数据库配置
DATABASE_PATH = DATA_DIR / "stock_data.db"

# 战法选股结果输出路径
SCREENER_OUTPUT_DIR = STOCK_DATA_DIR / "战法选股"
SCREENER_OUTPUT_DIR.mkdir(exist_ok=True, parents=True)

# 数据获取配置
DEFAULT_DAYS_TO_ANALYZE = 60  # 默认分析天数
DAYS_FOR_BOTTOM_VOLUME = 30  # 底量超顶量需要的数据天数

# 孕线擒牛战法配置
PREGNANCY_CONFIG = {
    'mother_change_pct_min': 2.0,  # 母K线最小涨跌幅(%)
    'child_change_pct_max': 1.5,   # 子K线最大涨跌幅(%)
    'volume_ratio_max': 0.8,       # 子K线成交量相对母K线最大比例
    'low_position_days': 20,       # 判断低位的周期天数
}

# 底量超顶量战法配置
BOTTOM_VOLUME_CONFIG = {
    'top_period_start': -20,  # 顶部区间开始位置（相对于当前）
    'top_period_end': -10,    # 顶部区间结束位置
    'bottom_period_start': -10,  # 底部区间开始位置
    'bottom_period_end': 0,      # 底部区间结束位置
    'volume_ratio_min': 1.2,     # 底量超顶量最小倍数
    'price_position_max': 0.85,  # 当前价格相对顶部最高价最大比例
}

# 股票池过滤配置
STOCK_POOL_CONFIG = {
    'exclude_st': True,           # 排除ST股票
    'exclude_chuangye': True,     # 排除创业板
    'exclude_kcb': True,          # 排除科创板
    'include_sh_mainboard': True, # 包含沪市主板
    'include_sz_mainboard': True, # 包含深市主板
}

# 监控配置
MONITOR_CONFIG = {
    'enabled': True,
    'scan_interval_minutes': 60,  # 扫描间隔（分钟）
    'scan_time_start': '09:30',  # 开始扫描时间
    'scan_time_end': '15:00',    # 结束扫描时间
    'notify_enabled': True,       # 启用通知
}

# =============================================================================
# 交易配置
# =============================================================================

TRADING_CONFIG = {
    'mode': 'SIMULATION',
    'initial_cash': 100000.0,
    'broker': 'SIM',
    'broker_config': {},
    'risk': {
        'max_single_position_ratio': 0.2,
        'max_total_position_ratio': 0.8,
        'stop_loss_ratio': 0.05,
        'take_profit_ratio': 0.15,
        'max_hold_days': 20,
    },
    'output_dir': r'D:\股票数据\交易报告',
    'sim_config': {
        'slippage': 0.001,
        'commission_rate': 0.0003,
        'min_commission': 5.0,
    },
}
