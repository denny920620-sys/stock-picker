from typing import List, Optional
from datetime import datetime

from backend.trading.brokers.base import BrokerBase
from backend.trading.models import Order, Position, AccountInfo


class TonghuashunBroker(BrokerBase):
    name: str = "TONGHUASHUN"

    def __init__(self, config: dict = None):
        super().__init__(config)
        raise NotImplementedError("同花顺接口待实现")

    def connect(self) -> bool:
        raise NotImplementedError("同花顺接口待实现")

    def disconnect(self) -> bool:
        raise NotImplementedError("同花顺接口待实现")

    def get_account_info(self) -> AccountInfo:
        raise NotImplementedError("同花顺接口待实现")

    def get_position(self, stock_code: str) -> Optional[Position]:
        raise NotImplementedError("同花顺接口待实现")

    def get_all_positions(self) -> List[Position]:
        raise NotImplementedError("同花顺接口待实现")

    def send_order(self, order: Order) -> Order:
        raise NotImplementedError("同花顺接口待实现")

    def cancel_order(self, order_id: str) -> bool:
        raise NotImplementedError("同花顺接口待实现")

    def query_order(self, order_id: str) -> Optional[Order]:
        raise NotImplementedError("同花顺接口待实现")
