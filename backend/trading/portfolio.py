from typing import List, Optional, Dict
from datetime import datetime

from backend.trading.models import Position, Trade, Order
from backend.trading.storage import TradingStorage
from backend.trading.brokers.base import BrokerBase


class PortfolioManager:
    def __init__(self, storage: TradingStorage, broker: BrokerBase = None):
        self.storage = storage
        self.broker = broker
        self._positions_cache: Optional[Dict[str, Position]] = None

    def get_position(self, stock_code: str) -> Optional[Position]:
        if self.broker and self.broker.is_connected():
            return self.broker.get_position(stock_code)

        if self._positions_cache is None:
            self._load_cache()

        return self._positions_cache.get(stock_code)

    def get_all_positions(self) -> List[Position]:
        if self.broker and self.broker.is_connected():
            return self.broker.get_all_positions()

        if self._positions_cache is None:
            self._load_cache()

        return list(self._positions_cache.values())

    def update_position_from_order(self, order: Order) -> Optional[Trade]:
        if order.status != 'FILLED':
            return None

        trade = Trade(
            stock_code=order.stock_code,
            stock_name=order.stock_name,
            direction=order.direction,
            quantity=order.filled_qty,
            price=order.filled_price or 0.0,
            amount=(order.filled_price or 0.0) * order.filled_qty,
            trade_time=datetime.now(),
            order_id=order.order_id,
            strategy_name=order.strategy_name,
        )

        if order.direction == 'SELL':
            old_pos = self.storage.get_position(order.stock_code)
            if old_pos:
                trade.pnl = (order.filled_price - old_pos.cost_price) * order.filled_qty
                trade.pnl_ratio = (order.filled_price - old_pos.cost_price) / old_pos.cost_price
                hold_days = (datetime.now() - old_pos.entry_time).days
                trade.hold_days = max(1, hold_days)

        self.storage.save_trade(trade)
        self._invalidate_cache()

        return trade

    def _load_cache(self):
        positions = self.storage.get_all_positions()
        self._positions_cache = {p.stock_code: p for p in positions}

    def _invalidate_cache(self):
        self._positions_cache = None

    def sync_from_broker(self):
        if not self.broker or not self.broker.is_connected():
            return

        positions = self.broker.get_all_positions()
        self.storage.clear_all_positions()
        for pos in positions:
            self.storage.save_position(pos)

        self._invalidate_cache()
