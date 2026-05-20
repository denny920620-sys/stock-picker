from typing import List, Optional
from datetime import datetime

from backend.trading.models import Order, Position, Trade, StrategySignal
from backend.trading.config import TradingConfig
from backend.trading.storage import TradingStorage
from backend.trading.portfolio import PortfolioManager
from backend.trading.risk import RiskManager
from backend.trading.signals import SignalProcessor
from backend.trading.brokers.base import BrokerBase


class TradingEngine:
    def __init__(self, config: TradingConfig, storage: TradingStorage, broker: BrokerBase):
        self.config = config
        self.storage = storage
        self.broker = broker

        self.portfolio = PortfolioManager(storage, broker)
        self.risk_manager = RiskManager(config, self.portfolio, broker)
        self.signal_processor = SignalProcessor(config, self.portfolio, self.risk_manager)

        self._running = False

    def start(self):
        if not self.broker.connect():
            raise Exception("连接券商失败")
        self._running = True

    def stop(self):
        self.broker.disconnect()
        self._running = False

    def on_signal(self, signal: StrategySignal, price: float) -> Optional[Trade]:
        if not self._running:
            return None

        if signal.direction == 'BUY':
            order = self.signal_processor.process_buy_signal(signal, price)
        elif signal.direction == 'SELL':
            order = self.signal_processor.process_sell_signal(signal)
        else:
            return None

        if not order:
            return None

        order = self.send_order(order)

        if order and order.status == 'FILLED':
            trade = self.portfolio.update_position_from_order(order)
            return trade

        return None

    def send_order(self, order: Order) -> Optional[Order]:
        if not self._running:
            return None

        order = self.broker.send_order(order)
        self.storage.save_order(order)

        return order

    def cancel_order(self, order_id: str) -> bool:
        return self.broker.cancel_order(order_id)

    def check_risk(self) -> List[Order]:
        if not self._running:
            return []

        sell_orders = []
        positions = self.portfolio.get_all_positions()

        for pos in positions:
            reason = self.risk_manager.check_stop_loss_take_profit(pos)
            if reason:
                order = self.signal_processor.process_risk_sell(pos, reason)
                if order:
                    order = self.send_order(order)
                    if order:
                        sell_orders.append(order)

        return sell_orders

    def refresh(self):
        pass

    def get_account_info(self):
        return self.broker.get_account_info()

    def get_all_positions(self) -> List[Position]:
        return self.portfolio.get_all_positions()

    def get_all_trades(self) -> List[Trade]:
        return self.storage.get_all_trades()

    def update_price(self, stock_code: str, price: float):
        if hasattr(self.broker, 'update_market_price'):
            self.broker.update_market_price(stock_code, price)
