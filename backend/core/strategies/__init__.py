"""策略层模块 - 负责信号生成和策略逻辑"""

from .base import BaseStrategy, SignalType, SignalCombiner
from .engulfing_strategy import (
    EngulfingStrategy,
    generate_engulfing_signals,
    find_buy_signals,
    get_strategy_summary
)
from .config import (
    load_config,
    get_default_config,
    save_config,
    validate_config,
    config_to_str
)
from .strategy_detector import (
    detect_pregnancy_line,
    detect_bottom_volume,
    detect_all_strategies
)
from .enhanced_strategy import EnhancedMACDKDJStrategy

__all__ = [
    'BaseStrategy',
    'SignalType',
    'SignalCombiner',
    'EngulfingStrategy',
    'generate_engulfing_signals',
    'find_buy_signals',
    'get_strategy_summary',
    'load_config',
    'get_default_config',
    'save_config',
    'validate_config',
    'config_to_str',
    'detect_pregnancy_line',
    'detect_bottom_volume',
    'detect_all_strategies',
    'EnhancedMACDKDJStrategy'
]
