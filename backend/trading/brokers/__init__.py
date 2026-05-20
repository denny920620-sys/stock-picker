"""
券商接口插件模块 - 支持模拟、QMT、UFT、同花顺等
"""
from .base import BrokerBase
from .sim import SimulatedBroker

__all__ = ['BrokerBase', 'SimulatedBroker']


def get_broker(broker_type: str, config: dict = None):
    """获取券商实例"""
    from .sim import SimulatedBroker

    brokers = {
        'SIM': SimulatedBroker,
        'QMT': None,
        'UFT': None,
        'TONGHUASHUN': None,
    }

    broker_class = brokers.get(broker_type)
    if broker_class is None:
        raise ValueError(f"不支持的券商类型: {broker_type}")

    return broker_class(config)
