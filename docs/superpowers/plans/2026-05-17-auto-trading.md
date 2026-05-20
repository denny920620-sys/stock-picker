# 自动交易功能 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在现有股票选股系统基础上新增自动交易功能，支持模拟交易、基础风控、完整绩效分析。

**Architecture:** 新增独立的 `backend/trading/` 模块，包含交易引擎、持仓管理、风控、券商接口插件，与现有系统解耦。

**Tech Stack:** Python 3.8+, SQLite (复用现有数据库), pandas (复用现有)

---

## File Structure Map

| File Path | Responsibility | Type |
|-----------|----------------|------|
| `backend/trading/__init__.py` | 模块导出 | New |
| `backend/trading/models.py` | 数据模型（Order/Position/Trade/Performance） | New |
| `backend/trading/config.py` | 交易配置 | New |
| `backend/trading/brokers/__init__.py` | 券商模块导出 | New |
| `backend/trading/brokers/base.py` | 券商基类抽象 | New |
| `backend/trading/brokers/sim.py` | 模拟券商实现 | New |
| `backend/trading/brokers/qmt.py` | 迅投QMT接口（预留） | New |
| `backend/trading/brokers/uft.py` | 恒生UFT接口（预留） | New |
| `backend/trading/brokers/tonghuashun.py` | 同花顺接口（预留） | New |
| `backend/trading/storage.py` | 交易数据存储（数据库操作） | New |
| `backend/trading/portfolio.py` | 持仓管理 | New |
| `backend/trading/risk.py` | 风控模块 | New |
| `backend/trading/signals.py` | 信号处理器 | New |
| `backend/trading/engine.py` | 交易引擎 | New |
| `backend/trading/analytics.py` | 绩效分析 | New |
| `config/settings.py` | 新增TRADING_CONFIG配置 | Modify |
| `backend/storage/database.py` | 扩展数据库表 | Modify |
| `scripts/trade_simulation.py` | 模拟交易脚本 | New |
| `scripts/trade_report.py` | 报告生成脚本 | New |
| `docs/券商接入指南.md` | 券商接入文档 | New |

---

## Task 1: 创建数据模型

**Files:**
- Create: `backend/trading/models.py`
- Create: `backend/trading/__init__.py`

- [ ] **Step 1: 创建数据模型文件**

```python
# backend/trading/models.py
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
    direction: str = ""  # 'BUY' / 'SELL'
    order_type: str = "MARKET"  # 'MARKET' / 'LIMIT'
    price: Optional[float] = None
    quantity: int = 0
    status: str = "PENDING"  # 'PENDING' / 'FILLED' / 'PARTIAL' / 'CANCELLED' / 'ERROR'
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
        order.create_time = datetime.strptime(data['create_time'], '%Y-%m-%d %H:%M:%S') if data.get('create_time') else datetime.now()
        order.update_time = datetime.strptime(data['update_time'], '%Y-%m-%d %H:%M:%S') if data.get('update_time') else datetime.now()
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
        pos.entry_time = datetime.strptime(data['entry_time'], '%Y-%m-%d %H:%M:%S') if data.get('entry_time') else datetime.now()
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
        trade.trade_time = datetime.strptime(data['trade_time'], '%Y-%m-%d %H:%M:%S') if data.get('trade_time') else datetime.now()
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
    direction: str = ""  # 'BUY' / 'SELL'
    strategy_name: str = ""
    signal_time: datetime = field(default_factory=datetime.now)
    price: Optional[float] = None
    extra: Dict[str, Any] = field(default_factory=dict)
```

- [ ] **Step 2: 创建模块导出文件**

```python
# backend/trading/__init__.py
"""
自动交易模块 - 包含交易引擎、持仓管理、风控、券商接口
"""
from .models import (
    Order, Position, Trade, Performance,
    AccountInfo, StrategySignal
)

__all__ = [
    'Order', 'Position', 'Trade', 'Performance',
    'AccountInfo', 'StrategySignal',
]
```

- [ ] **Step 3: 验证文件创建成功**

检查文件是否存在于 `D:\股票选股系统\backend\trading\` 目录下

---

## Task 2: 创建交易配置

**Files:**
- Create: `backend/trading/config.py`
- Modify: `config/settings.py`

- [ ] **Step 1: 创建交易配置文件**

```python
# backend/trading/config.py
from pathlib import Path
from typing import Dict, Any


class TradingConfig:
    # 交易模式
    MODE_SIMULATION = 'SIMULATION'
    MODE_MANUAL = 'MANUAL'
    MODE_AUTO = 'AUTO'
    
    # 券商类型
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
        
        # 券商特定配置
        self.sim_config = config.get('sim_config', {
            'slippage': 0.001,  # 滑点0.1%
            'commission_rate': 0.0003,  # 佣金万3
            'min_commission': 5.0,  # 最低佣金5元
        })


# 默认配置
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
```

- [ ] **Step 2: 读取现有settings.py文件**

- [ ] **Step 3: 在settings.py末尾添加TRADING_CONFIG**

```python
# 在 config/settings.py 末尾添加

# =============================================================================
# 交易配置
# =============================================================================

TRADING_CONFIG = {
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
```

- [ ] **Step 4: 验证配置文件**

---

## Task 3: 创建券商基类和模拟券商

**Files:**
- Create: `backend/trading/brokers/__init__.py`
- Create: `backend/trading/brokers/base.py`
- Create: `backend/trading/brokers/sim.py`
- Create: `backend/trading/brokers/qmt.py`
- Create: `backend/trading/brokers/uft.py`
- Create: `backend/trading/brokers/tonghuashun.py`

- [ ] **Step 1: 创建brokers模块导出**

```python
# backend/trading/brokers/__init__.py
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
        'QMT': None,  # 预留
        'UFT': None,  # 预留
        'TONGHUASHUN': None,  # 预留
    }
    
    broker_class = brokers.get(broker_type)
    if broker_class is None:
        raise ValueError(f"不支持的券商类型: {broker_type}")
    
    return broker_class(config)
```

- [ ] **Step 2: 创建券商基类**

```python
# backend/trading/brokers/base.py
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
```

- [ ] **Step 3: 创建模拟券商实现**

```python
# backend/trading/brokers/sim.py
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
            else:
                pass
            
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
```

- [ ] **Step 4: 创建QMT预留接口**

```python
# backend/trading/brokers/qmt.py
from typing import List, Optional
from datetime import datetime

from backend.trading.brokers.base import BrokerBase
from backend.trading.models import Order, Position, AccountInfo


class QmtBroker(BrokerBase):
    name: str = "QMT"
    
    def __init__(self, config: dict = None):
        super().__init__(config)
        raise NotImplementedError("QMT接口待实现")
    
    def connect(self) -> bool:
        raise NotImplementedError("QMT接口待实现")
    
    def disconnect(self) -> bool:
        raise NotImplementedError("QMT接口待实现")
    
    def get_account_info(self) -> AccountInfo:
        raise NotImplementedError("QMT接口待实现")
    
    def get_position(self, stock_code: str) -> Optional[Position]:
        raise NotImplementedError("QMT接口待实现")
    
    def get_all_positions(self) -> List[Position]:
        raise NotImplementedError("QMT接口待实现")
    
    def send_order(self, order: Order) -> Order:
        raise NotImplementedError("QMT接口待实现")
    
    def cancel_order(self, order_id: str) -> bool:
        raise NotImplementedError("QMT接口待实现")
    
    def query_order(self, order_id: str) -> Optional[Order]:
        raise NotImplementedError("QMT接口待实现")
```

- [ ] **Step 5: 创建UFT预留接口**

```python
# backend/trading/brokers/uft.py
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
```

- [ ] **Step 6: 创建同花顺预留接口**

```python
# backend/trading/brokers/tonghuashun.py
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
```

- [ ] **Step 7: 更新trading/__init__.py导出brokers**

```python
# backend/trading/__init__.py
"""
自动交易模块 - 包含交易引擎、持仓管理、风控、券商接口
"""
from .models import (
    Order, Position, Trade, Performance,
    AccountInfo, StrategySignal
)
from .brokers import BrokerBase, SimulatedBroker, get_broker

__all__ = [
    'Order', 'Position', 'Trade', 'Performance',
    'AccountInfo', 'StrategySignal',
    'BrokerBase', 'SimulatedBroker', 'get_broker',
]
```

---

## Task 4: 扩展数据库表结构

**Files:**
- Modify: `backend/storage/database.py`

- [ ] **Step 1: 读取现有database.py**

- [ ] **Step 2: 在StockDatabase类中添加交易表初始化方法**

```python
    def _init_trading_tables(self):
        """初始化交易相关表"""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE NOT NULL,
                stock_code TEXT NOT NULL,
                stock_name TEXT,
                direction TEXT NOT NULL,
                order_type TEXT NOT NULL,
                price REAL,
                quantity INTEGER NOT NULL,
                status TEXT NOT NULL,
                filled_qty INTEGER DEFAULT 0,
                filled_price REAL,
                create_time TEXT NOT NULL,
                update_time TEXT NOT NULL,
                strategy_name TEXT,
                signal_id TEXT,
                retry_count INTEGER DEFAULT 0,
                last_error TEXT,
                is_retryable INTEGER DEFAULT 1,
                broker_order_id TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                position_id TEXT UNIQUE NOT NULL,
                stock_code TEXT NOT NULL UNIQUE,
                stock_name TEXT,
                quantity INTEGER NOT NULL,
                available_qty INTEGER NOT NULL,
                cost_price REAL NOT NULL,
                current_price REAL,
                stop_loss REAL,
                take_profit REAL,
                entry_time TEXT NOT NULL,
                strategy_name TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_id TEXT UNIQUE NOT NULL,
                stock_code TEXT NOT NULL,
                stock_name TEXT,
                direction TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                amount REAL NOT NULL,
                trade_time TEXT NOT NULL,
                order_id TEXT,
                strategy_name TEXT,
                pnl REAL,
                pnl_ratio REAL,
                hold_days INTEGER
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_date TEXT NOT NULL UNIQUE,
                total_trades INTEGER,
                win_count INTEGER,
                loss_count INTEGER,
                win_rate REAL,
                total_pnl REAL,
                total_pnl_ratio REAL,
                avg_win REAL,
                avg_loss REAL,
                profit_factor REAL,
                max_drawdown REAL,
                sharpe_ratio REAL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_order_id ON orders(order_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_stock_code ON orders(stock_code)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_positions_stock_code ON positions(stock_code)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_trades_trade_id ON trades(trade_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_trades_stock_code ON trades(stock_code)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_trades_trade_time ON trades(trade_time)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_performance_snapshot_date ON performance(snapshot_date)")
        
        self.conn.commit()
```

- [ ] **Step 3: 在StockDatabase.__init__中调用_init_trading_tables**

找到现有的`__init__`方法，在初始化表的部分添加调用。

- [ ] **Step 4: 添加订单、持仓、成交的CRUD方法**

```python
    def save_order(self, order: Order):
        cursor = self.conn.cursor()
        data = order.to_dict()
        placeholders = ', '.join(['?'] * len(data))
        columns = ', '.join(data.keys())
        updates = ', '.join([f'{k}=?' for k in data.keys()])
        values = list(data.values()) * 2
        
        cursor.execute(f"""
            INSERT OR REPLACE INTO orders ({columns})
            VALUES ({placeholders})
        """, list(data.values()))
        self.conn.commit()
    
    def get_order(self, order_id: str) -> Optional[Order]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,))
        row = cursor.fetchone()
        if row:
            columns = [desc[0] for desc in cursor.description]
            data = dict(zip(columns, row))
            return Order.from_dict(data)
        return None
    
    def get_all_orders(self) -> List[Order]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM orders ORDER BY create_time DESC")
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        orders = []
        for row in rows:
            data = dict(zip(columns, row))
            orders.append(Order.from_dict(data))
        return orders
    
    def save_position(self, position: Position):
        cursor = self.conn.cursor()
        data = position.to_dict()
        cursor.execute(f"""
            INSERT OR REPLACE INTO positions 
            (position_id, stock_code, stock_name, quantity, available_qty, 
             cost_price, current_price, stop_loss, take_profit, entry_time, strategy_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data['position_id'], data['stock_code'], data['stock_name'],
            data['quantity'], data['available_qty'], data['cost_price'],
            data['current_price'], data['stop_loss'], data['take_profit'],
            data['entry_time'], data['strategy_name']
        ))
        self.conn.commit()
    
    def get_position(self, stock_code: str) -> Optional[Position]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM positions WHERE stock_code = ?", (stock_code,))
        row = cursor.fetchone()
        if row:
            columns = [desc[0] for desc in cursor.description]
            data = dict(zip(columns, row))
            return Position.from_dict(data)
        return None
    
    def get_all_positions(self) -> List[Position]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM positions")
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        positions = []
        for row in rows:
            data = dict(zip(columns, row))
            positions.append(Position.from_dict(data))
        return positions
    
    def delete_position(self, stock_code: str):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM positions WHERE stock_code = ?", (stock_code,))
        self.conn.commit()
    
    def save_trade(self, trade: Trade):
        cursor = self.conn.cursor()
        data = trade.to_dict()
        cursor.execute(f"""
            INSERT OR REPLACE INTO trades 
            (trade_id, stock_code, stock_name, direction, quantity, price, 
             amount, trade_time, order_id, strategy_name, pnl, pnl_ratio, hold_days)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data['trade_id'], data['stock_code'], data['stock_name'],
            data['direction'], data['quantity'], data['price'],
            data['amount'], data['trade_time'], data['order_id'],
            data['strategy_name'], data['pnl'], data['pnl_ratio'], data['hold_days']
        ))
        self.conn.commit()
    
    def get_all_trades(self) -> List[Trade]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM trades ORDER BY trade_time DESC")
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        trades = []
        for row in rows:
            data = dict(zip(columns, row))
            trades.append(Trade.from_dict(data))
        return trades
    
    def save_performance(self, perf: Performance):
        cursor = self.conn.cursor()
        data = perf.to_dict()
        cursor.execute(f"""
            INSERT OR REPLACE INTO performance 
            (snapshot_date, total_trades, win_count, loss_count, win_rate,
             total_pnl, total_pnl_ratio, avg_win, avg_loss, profit_factor,
             max_drawdown, sharpe_ratio, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data['snapshot_date'], data['total_trades'], data['win_count'],
            data['loss_count'], data['win_rate'], data['total_pnl'],
            data['total_pnl_ratio'], data['avg_win'], data['avg_loss'],
            data['profit_factor'], data['max_drawdown'], data['sharpe_ratio'],
            data['created_at']
        ))
        self.conn.commit()
```

---

## Task 5: 创建交易数据存储模块

**Files:**
- Create: `backend/trading/storage.py`

- [ ] **Step 1: 创建storage.py**

```python
# backend/trading/storage.py
from typing import List, Optional
from datetime import datetime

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
        cursor = self.db.conn.cursor()
        cursor.execute("DELETE FROM positions")
        self.db.conn.commit()
```

---

## Task 6: 创建持仓管理模块

**Files:**
- Create: `backend/trading/portfolio.py`

- [ ] **Step 1: 创建portfolio.py**

```python
# backend/trading/portfolio.py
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
```

---

## Task 7: 创建风控模块

**Files:**
- Create: `backend/trading/risk.py`

- [ ] **Step 1: 创建risk.py**

```python
# backend/trading/risk.py
from typing import Tuple, Optional
from datetime import datetime

from backend.trading.config import TradingConfig
from backend.trading.models import Position, StrategySignal, Order
from backend.trading.portfolio import PortfolioManager
from backend.trading.brokers.base import BrokerBase


class RiskManager:
    def __init__(self, config: TradingConfig, portfolio: PortfolioManager, broker: BrokerBase = None):
        self.config = config
        self.portfolio = portfolio
        self.broker = broker
    
    def can_buy(self, signal: StrategySignal, price: float) -> Tuple[bool, str]:
        if signal.direction != 'BUY':
            return False, "非买入信号"
        
        existing_pos = self.portfolio.get_position(signal.stock_code)
        if existing_pos and existing_pos.quantity > 0:
            return False, "已有持仓，不加仓"
        
        account_info = None
        if self.broker and self.broker.is_connected():
            account_info = self.broker.get_account_info()
        elif hasattr(self.broker, 'get_account_info'):
            try:
                account_info = self.broker.get_account_info()
            except:
                pass
        
        if account_info:
            total_asset = account_info.total_asset
            available_cash = account_info.available_cash
        else:
            total_asset = self.config.initial_cash
            available_cash = self.config.initial_cash
            for pos in self.portfolio.get_all_positions():
                total_asset += pos.pnl
                available_cash -= pos.cost_price * pos.quantity
        
        if available_cash <= 0:
            return False, "无可用资金"
        
        max_single_amount = total_asset * self.config.max_single_position_ratio
        max_total_amount = total_asset * self.config.max_total_position_ratio
        
        existing_market_value = sum(
            pos.current_price * pos.quantity
            for pos in self.portfolio.get_all_positions()
        )
        
        if existing_market_value >= max_total_amount:
            return False, "总仓位已满"
        
        estimated_amount = price * 100
        if estimated_amount > max_single_amount:
            return False, "单笔金额超过限制"
        
        return True, "OK"
    
    def can_sell(self, position: Position, reason: str = "") -> Tuple[bool, str]:
        if position.quantity <= 0:
            return False, "无持仓"
        
        if position.available_qty <= 0:
            return False, "无可用持仓"
        
        return True, "OK"
    
    def calculate_position_size(self, stock_code: str, price: float, available_cash: float) -> int:
        max_single_amount = self.config.initial_cash * self.config.max_single_position_ratio
        buy_amount = min(available_cash, max_single_amount)
        
        if price <= 0:
            return 0
        
        quantity = int(buy_amount / price / 100) * 100
        return max(100, quantity) if quantity > 0 else 0
    
    def check_stop_loss_take_profit(self, position: Position) -> Optional[str]:
        if position.current_price <= 0 or position.cost_price <= 0:
            return None
        
        pnl_ratio = (position.current_price - position.cost_price) / position.cost_price
        
        if self.config.stop_loss_ratio and pnl_ratio <= -self.config.stop_loss_ratio:
            return "止损"
        
        if self.config.take_profit_ratio and pnl_ratio >= self.config.take_profit_ratio:
            return "止盈"
        
        if self.config.max_hold_days:
            hold_days = (datetime.now() - position.entry_time).days
            if hold_days >= self.config.max_hold_days:
                return "持有到期"
        
        return None
    
    def calculate_stop_loss_price(self, cost_price: float) -> Optional[float]:
        if self.config.stop_loss_ratio:
            return cost_price * (1 - self.config.stop_loss_ratio)
        return None
    
    def calculate_take_profit_price(self, cost_price: float) -> Optional[float]:
        if self.config.take_profit_ratio:
            return cost_price * (1 + self.config.take_profit_ratio)
        return None
```

---

## Task 8: 创建信号处理器

**Files:**
- Create: `backend/trading/signals.py`

- [ ] **Step 1: 创建signals.py**

```python
# backend/trading/signals.py
from typing import Optional
from datetime import datetime

from backend.trading.models import StrategySignal, Order
from backend.trading.config import TradingConfig
from backend.trading.portfolio import PortfolioManager
from backend.trading.risk import RiskManager


class SignalProcessor:
    def __init__(self, config: TradingConfig, portfolio: PortfolioManager, risk_manager: RiskManager):
        self.config = config
        self.portfolio = portfolio
        self.risk_manager = risk_manager
    
    def process_buy_signal(self, signal: StrategySignal, price: float) -> Optional[Order]:
        can_buy, reason = self.risk_manager.can_buy(signal, price)
        if not can_buy:
            return None
        
        account_info = None
        if hasattr(self.portfolio, 'broker') and self.portfolio.broker:
            try:
                account_info = self.portfolio.broker.get_account_info()
            except:
                pass
        
        available_cash = account_info.available_cash if account_info else self.config.initial_cash
        
        quantity = self.risk_manager.calculate_position_size(signal.stock_code, price, available_cash)
        if quantity <= 0:
            return None
        
        order = Order(
            stock_code=signal.stock_code,
            stock_name=signal.stock_name,
            direction='BUY',
            order_type='MARKET',
            price=price,
            quantity=quantity,
            strategy_name=signal.strategy_name,
            signal_id=signal.signal_id,
        )
        
        return order
    
    def process_sell_signal(self, signal: StrategySignal) -> Optional[Order]:
        position = self.portfolio.get_position(signal.stock_code)
        if not position or position.quantity <= 0:
            return None
        
        can_sell, reason = self.risk_manager.can_sell(position, "策略信号")
        if not can_sell:
            return None
        
        order = Order(
            stock_code=signal.stock_code,
            stock_name=signal.stock_name,
            direction='SELL',
            order_type='MARKET',
            quantity=position.available_qty,
            strategy_name=signal.strategy_name,
            signal_id=signal.signal_id,
        )
        
        return order
    
    def process_risk_sell(self, position: Position, reason: str) -> Optional[Order]:
        can_sell, msg = self.risk_manager.can_sell(position, reason)
        if not can_sell:
            return None
        
        order = Order(
            stock_code=position.stock_code,
            stock_name=position.stock_name,
            direction='SELL',
            order_type='MARKET',
            quantity=position.available_qty,
            strategy_name=position.strategy_name,
        )
        
        return order
```

---

## Task 9: 创建交易引擎

**Files:**
- Create: `backend/trading/engine.py`

- [ ] **Step 1: 创建engine.py**

```python
# backend/trading/engine.py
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
```

---

## Task 10: 创建绩效分析模块

**Files:**
- Create: `backend/trading/analytics.py`

- [ ] **Step 1: 创建analytics.py**

```python
# backend/trading/analytics.py
from typing import List
from datetime import datetime, date
import math

from backend.trading.models import Trade, Performance


class PerformanceAnalyzer:
    def __init__(self, initial_cash: float = 100000.0):
        self.initial_cash = initial_cash
    
    def calculate(self, trades: List[Trade]) -> Performance:
        if not trades:
            return Performance(snapshot_date=date.today().strftime('%Y-%m-%d'))
        
        sell_trades = [t for t in trades if t.direction == 'SELL' and t.pnl is not None]
        
        total_trades = len(sell_trades)
        win_trades = [t for t in sell_trades if t.pnl and t.pnl > 0]
        loss_trades = [t for t in sell_trades if t.pnl and t.pnl <= 0]
        
        win_count = len(win_trades)
        loss_count = len(loss_trades)
        
        win_rate = win_count / total_trades if total_trades > 0 else 0
        
        total_pnl = sum(t.pnl for t in sell_trades if t.pnl)
        total_pnl_ratio = total_pnl / self.initial_cash if self.initial_cash > 0 else 0
        
        avg_win = sum(t.pnl for t in win_trades) / win_count if win_count > 0 else 0
        avg_loss = sum(t.pnl for t in loss_trades) / loss_count if loss_count > 0 else 0
        
        total_win = sum(t.pnl for t in win_trades)
        total_loss = abs(sum(t.pnl for t in loss_trades)) if loss_trades else 0
        profit_factor = total_win / total_loss if total_loss > 0 else 0
        
        max_drawdown = self._calculate_max_drawdown(trades)
        sharpe_ratio = self._calculate_sharpe_ratio(sell_trades)
        
        return Performance(
            snapshot_date=date.today().strftime('%Y-%m-%d'),
            total_trades=total_trades,
            win_count=win_count,
            loss_count=loss_count,
            win_rate=win_rate,
            total_pnl=total_pnl,
            total_pnl_ratio=total_pnl_ratio,
            avg_win=avg_win,
            avg_loss=avg_loss,
            profit_factor=profit_factor,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe_ratio,
        )
    
    def _calculate_max_drawdown(self, trades: List[Trade]) -> float:
        return 0.0
    
    def _calculate_sharpe_ratio(self, sell_trades: List[Trade], risk_free_rate: float = 0.03) -> float:
        if not sell_trades:
            return 0.0
        
        returns = [t.pnl_ratio for t in sell_trades if t.pnl_ratio]
        if not returns:
            return 0.0
        
        avg_return = sum(returns) / len(returns)
        if len(returns) < 2:
            return 0.0
        
        variance = sum((r - avg_return) ** 2 for r in returns) / (len(returns) - 1)
        std_dev = math.sqrt(variance) if variance > 0 else 0
        
        if std_dev == 0:
            return 0.0
        
        return (avg_return - risk_free_rate / 252) / std_dev * math.sqrt(252)
    
    def generate_text_report(self, perf: Performance, trades: List[Trade]) -> str:
        lines = []
        lines.append("=" * 60)
        lines.append("交易绩效报告")
        lines.append("=" * 60)
        lines.append(f"统计日期: {perf.snapshot_date}")
        lines.append("")
        lines.append("--- 交易统计 ---")
        lines.append(f"总交易次数: {perf.total_trades}")
        lines.append(f"盈利次数: {perf.win_count}")
        lines.append(f"亏损次数: {perf.loss_count}")
        lines.append(f"胜率: {perf.win_rate:.2%}")
        lines.append("")
        lines.append("--- 盈亏统计 ---")
        lines.append(f"总盈亏: {perf.total_pnl:.2f}")
        lines.append(f"总收益率: {perf.total_pnl_ratio:.2%}")
        lines.append(f"平均盈利: {perf.avg_win:.2f}")
        lines.append(f"平均亏损: {perf.avg_loss:.2f}")
        lines.append(f"盈亏比: {perf.profit_factor:.2f}")
        lines.append("")
        lines.append("--- 风险指标 ---")
        lines.append(f"最大回撤: {perf.max_drawdown:.2%}")
        lines.append(f"夏普比率: {perf.sharpe_ratio:.2f}")
        lines.append("")
        lines.append("--- 最近交易 ---")
        
        recent_trades = trades[:10]
        for i, trade in enumerate(recent_trades):
            line = f"{i+1}. {trade.trade_time[:10]} {trade.stock_code} {trade.direction} "
            line += f"{trade.quantity}股 @{trade.price:.2f}"
            if trade.pnl is not None:
                line += f" 盈亏: {trade.pnl:.2f}({trade.pnl_ratio:.2%})"
            lines.append(line)
        
        lines.append("")
        lines.append("=" * 60)
        
        return "\n".join(lines)
```

---

## Task 11: 更新trading模块导出

**Files:**
- Modify: `backend/trading/__init__.py`

- [ ] **Step 1: 更新__init__.py导出所有模块**

```python
# backend/trading/__init__.py
"""
自动交易模块 - 包含交易引擎、持仓管理、风控、券商接口
"""
from .models import (
    Order, Position, Trade, Performance,
    AccountInfo, StrategySignal
)
from .brokers import BrokerBase, SimulatedBroker, get_broker
from .config import TradingConfig, DEFAULT_TRADING_CONFIG
from .storage import TradingStorage
from .portfolio import PortfolioManager
from .risk import RiskManager
from .signals import SignalProcessor
from .engine import TradingEngine
from .analytics import PerformanceAnalyzer

__all__ = [
    'Order', 'Position', 'Trade', 'Performance',
    'AccountInfo', 'StrategySignal',
    'BrokerBase', 'SimulatedBroker', 'get_broker',
    'TradingConfig', 'DEFAULT_TRADING_CONFIG',
    'TradingStorage', 'PortfolioManager', 'RiskManager',
    'SignalProcessor', 'TradingEngine', 'PerformanceAnalyzer',
]
```

---

## Task 12: 创建模拟交易脚本

**Files:**
- Create: `scripts/trade_simulation.py`

- [ ] **Step 1: 创建trade_simulation.py**

```python
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
模拟交易脚本
"""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import TRADING_CONFIG
from backend.storage.database import StockDatabase, get_database
from backend.trading import (
    TradingConfig, TradingStorage, TradingEngine,
    SimulatedBroker, StrategySignal, PerformanceAnalyzer
)
from backend.core.data import login, logout, get_kline_data


def run_simulation():
    print("=" * 60)
    print("模拟交易")
    print("=" * 60)
    
    config = TradingConfig(TRADING_CONFIG)
    
    db = get_database()
    storage = TradingStorage(db)
    
    broker_config = config.sim_config
    broker_config['initial_cash'] = config.initial_cash
    broker = SimulatedBroker(broker_config)
    
    engine = TradingEngine(config, storage, broker)
    
    try:
        engine.start()
        print("交易引擎启动成功")
        print(f"初始资金: {config.initial_cash:.2f}")
        print()
        
        login()
        print("登录数据源成功")
        print()
        
        print("请输入股票代码进行测试 (输入 'q' 退出):")
        while True:
            try:
                user_input = input("> ").strip()
                if user_input.lower() == 'q':
                    break
                
                if not user_input:
                    continue
                
                stock_code = user_input
                
                kline = get_kline_data(stock_code, days=5)
                if kline is None or len(kline) < 1:
                    print("获取数据失败")
                    continue
                
                latest = kline.iloc[-1]
                current_price = latest['close']
                stock_name = latest.get('name', stock_code)
                
                print(f"{stock_code} {stock_name} 当前价格: {current_price:.2f}")
                
                engine.update_price(stock_code, current_price)
                
                action = input("买入(b)/卖出(s)/跳过(n)? ").strip().lower()
                if action == 'b':
                    signal = StrategySignal(
                        stock_code=stock_code,
                        stock_name=stock_name,
                        direction='BUY',
                        strategy_name='MANUAL',
                        price=current_price,
                    )
                    trade = engine.on_signal(signal, current_price)
                    if trade:
                        print(f"买入成交: {trade.quantity}股 @{trade.price:.2f}")
                    else:
                        print("买入失败或未执行")
                
                elif action == 's':
                    signal = StrategySignal(
                        stock_code=stock_code,
                        stock_name=stock_name,
                        direction='SELL',
                        strategy_name='MANUAL',
                        price=current_price,
                    )
                    trade = engine.on_signal(signal, current_price)
                    if trade:
                        print(f"卖出成交: {trade.quantity}股 @{trade.price:.2f}")
                        if trade.pnl is not None:
                            print(f"盈亏: {trade.pnl:.2f} ({trade.pnl_ratio:.2%})")
                    else:
                        print("卖出失败或未执行")
                
                account_info = engine.get_account_info()
                print(f"当前资产: {account_info.total_asset:.2f}, "
                      f"现金: {account_info.available_cash:.2f}, "
                      f"市值: {account_info.market_value:.2f}, "
                      f"盈亏: {account_info.total_pnl:.2f}({account_info.pnl_ratio:.2%})")
                
                positions = engine.get_all_positions()
                if positions:
                    print("当前持仓:")
                    for pos in positions:
                        print(f"  {pos.stock_code} {pos.quantity}股 "
                              f"成本:{pos.cost_price:.2f} 当前:{pos.current_price:.2f} "
                              f"盈亏:{pos.pnl:.2f}({pos.pnl_ratio:.2%})")
                
                print()
            
            except KeyboardInterrupt:
                print("\n退出")
                break
            except Exception as e:
                print(f"错误: {e}")
                import traceback
                traceback.print_exc()
        
        print()
        print("=" * 60)
        print("绩效统计")
        print("=" * 60)
        
        trades = engine.get_all_trades()
        analyzer = PerformanceAnalyzer(config.initial_cash)
        perf = analyzer.calculate(trades)
        report = analyzer.generate_text_report(perf, trades)
        print(report)
        
        output_dir = config.output_dir / datetime.now().strftime('%Y-%m-%d')
        output_dir.mkdir(parents=True, exist_ok=True)
        report_file = output_dir / 'simulation_report.txt'
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"报告已保存到: {report_file}")
        
        storage.save_performance(perf)
        
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        engine.stop()
        try:
            logout()
        except:
            pass


if __name__ == '__main__':
    run_simulation()
```

---

## Task 13: 创建报告生成脚本

**Files:**
- Create: `scripts/trade_report.py`

- [ ] **Step 1: 创建trade_report.py**

```python
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
交易报告生成脚本
"""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import TRADING_CONFIG
from backend.storage.database import StockDatabase, get_database
from backend.trading import (
    TradingConfig, TradingStorage, PerformanceAnalyzer
)


def generate_report():
    print("=" * 60)
    print("生成交易报告")
    print("=" * 60)
    
    config = TradingConfig(TRADING_CONFIG)
    
    db = get_database()
    storage = TradingStorage(db)
    
    trades = storage.get_all_trades()
    print(f"获取到 {len(trades)} 条交易记录")
    
    analyzer = PerformanceAnalyzer(config.initial_cash)
    perf = analyzer.calculate(trades)
    
    report = analyzer.generate_text_report(perf, trades)
    print(report)
    
    output_dir = config.output_dir / datetime.now().strftime('%Y-%m-%d')
    output_dir.mkdir(parents=True, exist_ok=True)
    report_file = output_dir / 'trade_report.txt'
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"报告已保存到: {report_file}")
    
    storage.save_performance(perf)


if __name__ == '__main__':
    generate_report()
```

---

## Task 14: 创建券商接入指南

**Files:**
- Create: `docs/券商接入指南.md`

- [ ] **Step 1: 创建券商接入指南文档**

```markdown
# 券商接入指南

## 概述

本系统支持多种券商接口，目前已实现模拟交易，QMT、UFT、同花顺接口待实现。

## 目录结构

```
backend/trading/brokers/
├── __init__.py      # 模块导出和工厂函数
├── base.py          # 券商基类（抽象接口）
├── sim.py           # 模拟券商（已实现）
├── qmt.py           # 迅投QMT（预留）
├── uft.py           # 恒生UFT（预留）
└── tonghuashun.py   # 同花顺（预留）
```

## 接入新券商步骤

### 1. 继承BrokerBase

创建新文件 `backend/trading/brokers/mybroker.py`：

```python
from typing import List, Optional
from backend.trading.brokers.base import BrokerBase
from backend.trading.models import Order, Position, AccountInfo


class MyBroker(BrokerBase):
    name: str = "MYBROKER"
    
    def __init__(self, config: dict = None):
        super().__init__(config)
        # 初始化连接参数
        self.api = None
    
    def connect(self) -> bool:
        # 实现连接逻辑
        try:
            # 连接券商API
            self.connected = True
            return True
        except Exception as e:
            self.last_error = str(e)
            return False
    
    def disconnect(self) -> bool:
        # 实现断开逻辑
        self.connected = False
        return True
    
    def get_account_info(self) -> AccountInfo:
        # 获取账户信息
        pass
    
    def get_position(self, stock_code: str) -> Optional[Position]:
        # 获取单只持仓
        pass
    
    def get_all_positions(self) -> List[Position]:
        # 获取全部持仓
        pass
    
    def send_order(self, order: Order) -> Order:
        # 发送订单
        pass
    
    def cancel_order(self, order_id: str) -> bool:
        # 取消订单
        pass
    
    def query_order(self, order_id: str) -> Optional[Order]:
        # 查询订单
        pass
```

### 2. 在brokers/__init__.py中注册

修改 `backend/trading/brokers/__init__.py`：

```python
from .mybroker import MyBroker

__all__ = [..., 'MyBroker']

def get_broker(broker_type: str, config: dict = None):
    brokers = {
        'SIM': SimulatedBroker,
        'MYBROKER': MyBroker,  # 添加
        ...
    }
```

### 3. 配置settings.py

```python
TRADING_CONFIG = {
    'broker': 'MYBROKER',
    'broker_config': {
        # 券商特定配置
    },
    ...
}
```

## 必须实现的方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| connect() | 连接券商 | bool |
| disconnect() | 断开连接 | bool |
| get_account_info() | 获取账户信息 | AccountInfo |
| get_position(stock_code) | 获取单只持仓 | Position or None |
| get_all_positions() | 获取全部持仓 | List[Position] |
| send_order(order) | 发送订单 | Order |
| cancel_order(order_id) | 取消订单 | bool |
| query_order(order_id) | 查询订单 | Order or None |

## 错误处理建议

- 连接失败时重试3次
- 订单状态实时更新到数据库
- 记录详细的错误日志
- 提供手动重试失败订单的功能

## QMT接入提示

QMT通常需要：
- 安装QMT客户端
- 获取API授权
- 配置连接地址和端口
- 可能需要交易权限

## UFT接入提示

UFT通常需要：
- 恒生UFT系统
- API接入权限
- 相关的DLL或SDK

## 同花顺接入提示

同花顺通常需要：
- 同花顺客户端
- 自动化交易权限
- API接口文档
```

---

## Plan完成

Plan complete and saved to `docs/superpowers/plans/2026-05-17-auto-trading.md`.

Two execution options:

1. Subagent-Driven (recommended) - I dispatch a fresh subagent per task, review between tasks, fast iteration
2. Inline Execution - Execute tasks in this session using executing-plans, batch execution with checkpoints for review

Which approach?
