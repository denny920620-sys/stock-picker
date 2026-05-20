from abc import ABC, abstractmethod
from typing import List, Optional
from datetime import datetime

from backend.trading.models import Order, Position, AccountInfo


class BrokerBase(ABC):
    name: str = "BASE"

    def __init__(self, config: dict = None):
        self.config = config or {}
        self.connected = False

    @abstractmethod
    def connect(self) -> bool:
        """连接券商"""
        pass

    @abstractmethod
    def disconnect(self) -> bool:
        """断开连接"""
        pass

    @abstractmethod
    def get_account_info(self) -> AccountInfo:
        """获取账户信息"""
        pass

    @abstractmethod
    def get_position(self, stock_code: str) -> Optional[Position]:
        """获取单只股票持仓"""
        pass

    @abstractmethod
    def get_all_positions(self) -> List[Position]:
        """获取全部持仓"""
        pass

    @abstractmethod
    def send_order(self, order: Order) -> Order:
        """发送订单"""
        pass

    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        """取消订单"""
        pass

    @abstractmethod
    def query_order(self, order_id: str) -> Optional[Order]:
        """查询订单"""
        pass

    def is_connected(self) -> bool:
        return self.connected

    def update_market_price(self, stock_code: str, price: float):
        """更新市场价格（模拟券商专用，其他券商可忽略）"""
        pass
