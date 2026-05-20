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
