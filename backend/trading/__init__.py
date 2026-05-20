"""
自动交易模块 - 包含交易引擎、持仓管理、风控、券商接口
"""
from .models import (
    Order, Position, Trade, Performance,
    AccountInfo, StrategySignal
)
from .brokers import BrokerBase, SimulatedBroker, get_broker
from .config import TradingConfig, DEFAULT_TRADING_CONFIG
from .storage import TradingStorage
from .portfolio import PortfolioManager
from .risk import RiskManager
from .signals import SignalProcessor
from .engine import TradingEngine
from .analytics import PerformanceAnalyzer

__all__ = [
    'Order', 'Position', 'Trade', 'Performance',
    'AccountInfo', 'StrategySignal',
    'BrokerBase', 'SimulatedBroker', 'get_broker',
    'TradingConfig', 'DEFAULT_TRADING_CONFIG',
    'TradingStorage', 'PortfolioManager', 'RiskManager',
    'SignalProcessor', 'TradingEngine', 'PerformanceAnalyzer',
]
