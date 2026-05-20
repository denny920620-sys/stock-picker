from pathlib import Path
from typing import Dict, Any


class TradingConfig:
    MODE_SIMULATION = 'SIMULATION'
    MODE_MANUAL = 'MANUAL'
    MODE_AUTO = 'AUTO'

    BROKER_SIM = 'SIM'
    BROKER_QMT = 'QMT'
    BROKER_UFT = 'UFT'
    BROKER_TONGHUASHUN = 'TONGHUASHUN'

    def __init__(self, config_dict: Dict[str, Any] = None):
        config = config_dict or {}

        self.mode = config.get('mode', self.MODE_SIMULATION)
        self.initial_cash = config.get('initial_cash', 100000.0)
        self.broker_type = config.get('broker', self.BROKER_SIM)
        self.broker_config = config.get('broker_config', {})

        risk_config = config.get('risk', {})
        self.max_single_position_ratio = risk_config.get('max_single_position_ratio', 0.2)
        self.max_total_position_ratio = risk_config.get('max_total_position_ratio', 0.8)
        self.stop_loss_ratio = risk_config.get('stop_loss_ratio', 0.05)
        self.take_profit_ratio = risk_config.get('take_profit_ratio', 0.15)
        self.max_hold_days = risk_config.get('max_hold_days', 20)

        output_dir = config.get('output_dir', r'D:\股票数据\交易报告')
        self.output_dir = Path(output_dir)

        self.sim_config = config.get('sim_config', {
            'slippage': 0.001,
            'commission_rate': 0.0003,
            'min_commission': 5.0,
        })


DEFAULT_TRADING_CONFIG: Dict[str, Any] = {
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
