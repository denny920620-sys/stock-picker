from typing import List, Optional

from backend.storage.database import StockDatabase
from backend.trading.models import Order, Position, Trade, Performance


class TradingStorage:
    def __init__(self, db: StockDatabase):
        self.db = db

    def save_order(self, order: Order):
        self.db.save_order(order)

    def get_order(self, order_id: str) -> Optional[Order]:
        return self.db.get_order(order_id)

    def get_all_orders(self) -> List[Order]:
        return self.db.get_all_orders()

    def save_position(self, position: Position):
        self.db.save_position(position)

    def get_position(self, stock_code: str) -> Optional[Position]:
        return self.db.get_position(stock_code)

    def get_all_positions(self) -> List[Position]:
        return self.db.get_all_positions()

    def delete_position(self, stock_code: str):
        self.db.delete_position(stock_code)

    def save_trade(self, trade: Trade):
        self.db.save_trade(trade)

    def get_all_trades(self) -> List[Trade]:
        return self.db.get_all_trades()

    def save_performance(self, perf: Performance):
        self.db.save_performance(perf)

    def clear_all_positions(self):
        """清除所有持仓记录（用于从券商同步时）"""
        positions = self.get_all_positions()
        for pos in positions:
            self.delete_position(pos.stock_code)
