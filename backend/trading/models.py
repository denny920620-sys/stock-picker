from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any
import uuid


def generate_id() -> str:
    return str(uuid.uuid4())[:8]


@dataclass
class Order:
    order_id: str = field(default_factory=generate_id)
    stock_code: str = ""
    stock_name: str = ""
    direction: str = ""
    order_type: str = "MARKET"
    price: Optional[float] = None
    quantity: int = 0
    status: str = "PENDING"
    filled_qty: int = 0
    filled_price: Optional[float] = None
    create_time: datetime = field(default_factory=datetime.now)
    update_time: datetime = field(default_factory=datetime.now)
    strategy_name: str = ""
    signal_id: str = ""
    retry_count: int = 0
    last_error: str = ""
    is_retryable: bool = True
    broker_order_id: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            'order_id': self.order_id,
            'stock_code': self.stock_code,
            'stock_name': self.stock_name,
            'direction': self.direction,
            'order_type': self.order_type,
            'price': self.price,
            'quantity': self.quantity,
            'status': self.status,
            'filled_qty': self.filled_qty,
            'filled_price': self.filled_price,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S'),
            'update_time': self.update_time.strftime('%Y-%m-%d %H:%M:%S'),
            'strategy_name': self.strategy_name,
            'signal_id': self.signal_id,
            'retry_count': self.retry_count,
            'last_error': self.last_error,
            'is_retryable': self.is_retryable,
            'broker_order_id': self.broker_order_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Order':
        order = cls()
        order.order_id = data.get('order_id', generate_id())
        order.stock_code = data.get('stock_code', '')
        order.stock_name = data.get('stock_name', '')
        order.direction = data.get('direction', '')
        order.order_type = data.get('order_type', 'MARKET')
        order.price = data.get('price')
        order.quantity = data.get('quantity', 0)
        order.status = data.get('status', 'PENDING')
        order.filled_qty = data.get('filled_qty', 0)
        order.filled_price = data.get('filled_price')
        create_time_str = data.get('create_time')
        if create_time_str:
            order.create_time = datetime.strptime(create_time_str, '%Y-%m-%d %H:%M:%S')
        update_time_str = data.get('update_time')
        if update_time_str:
            order.update_time = datetime.strptime(update_time_str, '%Y-%m-%d %H:%M:%S')
        order.strategy_name = data.get('strategy_name', '')
        order.signal_id = data.get('signal_id', '')
        order.retry_count = data.get('retry_count', 0)
        order.last_error = data.get('last_error', '')
        order.is_retryable = data.get('is_retryable', True)
        order.broker_order_id = data.get('broker_order_id', '')
        return order


@dataclass
class Position:
    position_id: str = field(default_factory=generate_id)
    stock_code: str = ""
    stock_name: str = ""
    quantity: int = 0
    available_qty: int = 0
    cost_price: float = 0.0
    current_price: float = 0.0
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    entry_time: datetime = field(default_factory=datetime.now)
    strategy_name: str = ""

    @property
    def pnl(self) -> float:
        if self.quantity == 0 or self.cost_price == 0:
            return 0.0
        return (self.current_price - self.cost_price) * self.quantity

    @property
    def pnl_ratio(self) -> float:
        if self.cost_price == 0:
            return 0.0
        return (self.current_price - self.cost_price) / self.cost_price

    def to_dict(self) -> Dict[str, Any]:
        return {
            'position_id': self.position_id,
            'stock_code': self.stock_code,
            'stock_name': self.stock_name,
            'quantity': self.quantity,
            'available_qty': self.available_qty,
            'cost_price': self.cost_price,
            'current_price': self.current_price,
            'stop_loss': self.stop_loss,
            'take_profit': self.take_profit,
            'entry_time': self.entry_time.strftime('%Y-%m-%d %H:%M:%S'),
            'strategy_name': self.strategy_name,
            'pnl': self.pnl,
            'pnl_ratio': self.pnl_ratio,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Position':
        pos = cls()
        pos.position_id = data.get('position_id', generate_id())
        pos.stock_code = data.get('stock_code', '')
        pos.stock_name = data.get('stock_name', '')
        pos.quantity = data.get('quantity', 0)
        pos.available_qty = data.get('available_qty', 0)
        pos.cost_price = data.get('cost_price', 0.0)
        pos.current_price = data.get('current_price', 0.0)
        pos.stop_loss = data.get('stop_loss')
        pos.take_profit = data.get('take_profit')
        entry_time_str = data.get('entry_time')
        if entry_time_str:
            pos.entry_time = datetime.strptime(entry_time_str, '%Y-%m-%d %H:%M:%S')
        pos.strategy_name = data.get('strategy_name', '')
        return pos


@dataclass
class Trade:
    trade_id: str = field(default_factory=generate_id)
    stock_code: str = ""
    stock_name: str = ""
    direction: str = ""
    quantity: int = 0
    price: float = 0.0
    amount: float = 0.0
    trade_time: datetime = field(default_factory=datetime.now)
    order_id: str = ""
    strategy_name: str = ""
    pnl: Optional[float] = None
    pnl_ratio: Optional[float] = None
    hold_days: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'trade_id': self.trade_id,
            'stock_code': self.stock_code,
            'stock_name': self.stock_name,
            'direction': self.direction,
            'quantity': self.quantity,
            'price': self.price,
            'amount': self.amount,
            'trade_time': self.trade_time.strftime('%Y-%m-%d %H:%M:%S'),
            'order_id': self.order_id,
            'strategy_name': self.strategy_name,
            'pnl': self.pnl,
            'pnl_ratio': self.pnl_ratio,
            'hold_days': self.hold_days,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Trade':
        trade = cls()
        trade.trade_id = data.get('trade_id', generate_id())
        trade.stock_code = data.get('stock_code', '')
        trade.stock_name = data.get('stock_name', '')
        trade.direction = data.get('direction', '')
        trade.quantity = data.get('quantity', 0)
        trade.price = data.get('price', 0.0)
        trade.amount = data.get('amount', 0.0)
        trade_time_str = data.get('trade_time')
        if trade_time_str:
            trade.trade_time = datetime.strptime(trade_time_str, '%Y-%m-%d %H:%M:%S')
        trade.order_id = data.get('order_id', '')
        trade.strategy_name = data.get('strategy_name', '')
        trade.pnl = data.get('pnl')
        trade.pnl_ratio = data.get('pnl_ratio')
        trade.hold_days = data.get('hold_days')
        return trade


@dataclass
class Performance:
    snapshot_date: str = ""
    total_trades: int = 0
    win_count: int = 0
    loss_count: int = 0
    win_rate: float = 0.0
    total_pnl: float = 0.0
    total_pnl_ratio: float = 0.0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    profit_factor: float = 0.0
    max_drawdown: float = 0.0
    sharpe_ratio: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'snapshot_date': self.snapshot_date,
            'total_trades': self.total_trades,
            'win_count': self.win_count,
            'loss_count': self.loss_count,
            'win_rate': self.win_rate,
            'total_pnl': self.total_pnl,
            'total_pnl_ratio': self.total_pnl_ratio,
            'avg_win': self.avg_win,
            'avg_loss': self.avg_loss,
            'profit_factor': self.profit_factor,
            'max_drawdown': self.max_drawdown,
            'sharpe_ratio': self.sharpe_ratio,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }


@dataclass
class AccountInfo:
    total_asset: float = 0.0
    available_cash: float = 0.0
    market_value: float = 0.0
    total_pnl: float = 0.0
    pnl_ratio: float = 0.0


@dataclass
class StrategySignal:
    signal_id: str = field(default_factory=generate_id)
    stock_code: str = ""
    stock_name: str = ""
    direction: str = ""
    strategy_name: str = ""
    signal_time: datetime = field(default_factory=datetime.now)
    price: Optional[float] = None
    extra: Dict[str, Any] = field(default_factory=dict)
