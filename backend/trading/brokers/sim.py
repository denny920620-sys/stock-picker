from typing import List, Optional, Dict
from datetime import datetime

from backend.trading.brokers.base import BrokerBase
from backend.trading.models import Order, Position, AccountInfo


class SimulatedBroker(BrokerBase):
    name: str = "SIM"

    def __init__(self, config: dict = None):
        super().__init__(config)
        self.initial_cash = config.get('initial_cash', 100000.0) if config else 100000.0
        self.slippage = config.get('slippage', 0.001) if config else 0.001
        self.commission_rate = config.get('commission_rate', 0.0003) if config else 0.0003
        self.min_commission = config.get('min_commission', 5.0) if config else 5.0

        self.cash = self.initial_cash
        self.positions: Dict[str, Position] = {}
        self.orders: Dict[str, Order] = {}
        self.market_prices: Dict[str, float] = {}

    def connect(self) -> bool:
        self.connected = True
        return True

    def disconnect(self) -> bool:
        self.connected = False
        return True

    def get_account_info(self) -> AccountInfo:
        market_value = sum(
            pos.current_price * pos.quantity
            for pos in self.positions.values()
        )
        total_asset = self.cash + market_value
        total_pnl = total_asset - self.initial_cash
        pnl_ratio = total_pnl / self.initial_cash if self.initial_cash > 0 else 0

        return AccountInfo(
            total_asset=total_asset,
            available_cash=self.cash,
            market_value=market_value,
            total_pnl=total_pnl,
            pnl_ratio=pnl_ratio,
        )

    def get_position(self, stock_code: str) -> Optional[Position]:
        return self.positions.get(stock_code)

    def get_all_positions(self) -> List[Position]:
        return list(self.positions.values())

    def send_order(self, order: Order) -> Order:
        if not self.connected:
            order.status = 'ERROR'
            order.last_error = '未连接券商'
            return order

        stock_code = order.stock_code
        direction = order.direction

        current_price = self.market_prices.get(stock_code)
        if current_price is None and order.price is None:
            order.status = 'ERROR'
            order.last_error = '无市场价格'
            return order

        exec_price = order.price if order.order_type == 'LIMIT' and order.price else current_price

        slippage = exec_price * self.slippage
        if direction == 'BUY':
            exec_price += slippage
        else:
            exec_price -= slippage

        amount = exec_price * order.quantity

        commission = max(amount * self.commission_rate, self.min_commission)

        if direction == 'BUY':
            total_cost = amount + commission
            if self.cash < total_cost:
                order.status = 'ERROR'
                order.last_error = '资金不足'
                return order

            self.cash -= total_cost

            if stock_code in self.positions:
                pos = self.positions[stock_code]
                old_qty = pos.quantity
                old_cost = pos.cost_price * old_qty
                new_qty = old_qty + order.quantity
                new_cost = old_cost + amount
                pos.quantity = new_qty
                pos.available_qty += order.quantity
                pos.cost_price = new_cost / new_qty
            else:
                pos = Position(
                    stock_code=stock_code,
                    stock_name=order.stock_name,
                    quantity=order.quantity,
                    available_qty=order.quantity,
                    cost_price=exec_price,
                    current_price=exec_price,
                    entry_time=datetime.now(),
                    strategy_name=order.strategy_name,
                )
                self.positions[stock_code] = pos

            order.filled_qty = order.quantity
            order.filled_price = exec_price
            order.status = 'FILLED'

        else:
            if stock_code not in self.positions:
                order.status = 'ERROR'
                order.last_error = '无持仓'
                return order

            pos = self.positions[stock_code]
            if pos.available_qty < order.quantity:
                order.status = 'ERROR'
                order.last_error = '可用持仓不足'
                return order

            self.cash += (amount - commission)

            pos.quantity -= order.quantity
            pos.available_qty -= order.quantity

            if pos.quantity == 0:
                del self.positions[stock_code]

            order.filled_qty = order.quantity
            order.filled_price = exec_price
            order.status = 'FILLED'

        order.update_time = datetime.now()
        self.orders[order.order_id] = order
        return order

    def cancel_order(self, order_id: str) -> bool:
        if order_id in self.orders:
            order = self.orders[order_id]
            if order.status == 'PENDING':
                order.status = 'CANCELLED'
                order.update_time = datetime.now()
                return True
        return False

    def query_order(self, order_id: str) -> Optional[Order]:
        return self.orders.get(order_id)

    def update_market_price(self, stock_code: str, price: float):
        self.market_prices[stock_code] = price
        if stock_code in self.positions:
            self.positions[stock_code].current_price = price
