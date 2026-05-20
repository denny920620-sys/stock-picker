from typing import List, Optional
from datetime import datetime

from backend.trading.brokers.base import BrokerBase
from backend.trading.models import Order, Position, AccountInfo


class UftBroker(BrokerBase):
    name: str = "UFT"

    def __init__(self, config: dict = None):
        super().__init__(config)
        raise NotImplementedError("UFT接口待实现")

    def connect(self) -> bool:
        raise NotImplementedError("UFT接口待实现")

    def disconnect(self) -> bool:
        raise NotImplementedError("UFT接口待实现")

    def get_account_info(self) -> AccountInfo:
        raise NotImplementedError("UFT接口待实现")

    def get_position(self, stock_code: str) -> Optional[Position]:
        raise NotImplementedError("UFT接口待实现")

    def get_all_positions(self) -> List[Position]:
        raise NotImplementedError("UFT接口待实现")

    def send_order(self, order: Order) -> Order:
        raise NotImplementedError("UFT接口待实现")

    def cancel_order(self, order_id: str) -> bool:
        raise NotImplementedError("UFT接口待实现")

    def query_order(self, order_id: str) -> Optional[Order]:
        raise NotImplementedError("UFT接口待实现")
