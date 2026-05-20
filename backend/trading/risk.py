from typing import Tuple, Optional, Dict, List
from datetime import datetime
from dataclasses import dataclass

from backend.trading.config import TradingConfig
from backend.trading.models import Position, StrategySignal
from backend.trading.portfolio import PortfolioManager
from backend.trading.brokers.base import BrokerBase


@dataclass
class TrailingStop:
    """移动止损数据"""
    stock_code: str
    highest_price: float
    stop_loss_price: float
    callback_ratio: float  # 回调比例，如 0.05 表示 5%
    last_update: datetime


class RiskManager:
    def __init__(self, config: TradingConfig, portfolio: PortfolioManager, broker: BrokerBase = None):
        self.config = config
        self.portfolio = portfolio
        self.broker = broker

        # 移动止损跟踪
        self._trailing_stops: Dict[str, TrailingStop] = {}

        # 凯利公式参数
        self._kelly_win_rate: float = 0.55  # 历史胜率
        self._kelly_win_loss_ratio: float = 1.5  # 平均盈亏比

    def can_buy(self, signal: StrategySignal, price: float) -> Tuple[bool, str]:
        if signal.direction != 'BUY':
            return False, "非买入信号"

        existing_pos = self.portfolio.get_position(signal.stock_code)
        if existing_pos and existing_pos.quantity > 0:
            return False, "已有持仓，不加仓"

        account_info = None
        if self.broker and self.broker.is_connected():
            account_info = self.broker.get_account_info()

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
        """计算仓位大小，支持凯利公式"""
        if hasattr(self.config, 'use_kelly_formula') and self.config.use_kelly_formula:
            return self.calculate_kelly_position_size(stock_code, price, available_cash)

        max_single_amount = self.config.initial_cash * self.config.max_single_position_ratio
        buy_amount = min(available_cash, max_single_amount)

        if price <= 0:
            return 0

        quantity = int(buy_amount / price / 100) * 100
        return max(100, quantity) if quantity > 0 else 0

    def calculate_kelly_position_size(self, stock_code: str, price: float, available_cash: float) -> int:
        """
        使用凯利公式计算最优仓位

        Kelly公式: f* = (p * b - q) / b
        其中:
        - p = 胜率
        - q = 1-p = 败率
        - b = 平均盈亏比（盈利/亏损）

        实际使用时，通常使用 f* 的一半作为安全边际
        """
        p = self._kelly_win_rate
        q = 1.0 - p
        b = self._kelly_win_loss_ratio

        # 计算凯利最优比例
        kelly_f = (p * (b + 1) - 1) / b

        # 安全边际：使用凯利比例的一半
        kelly_f_safe = kelly_f * 0.5

        # 限制最大比例
        max_ratio = min(kelly_f_safe, self.config.max_single_position_ratio, 0.25)

        # 确保不为负
        max_ratio = max(max_ratio, 0.05)  # 最小 5%

        total_asset = self.config.initial_cash
        for pos in self.portfolio.get_all_positions():
            total_asset += pos.pnl

        buy_amount = total_asset * max_ratio
        buy_amount = min(buy_amount, available_cash)

        if price <= 0:
            return 0

        quantity = int(buy_amount / price / 100) * 100
        return max(100, quantity) if quantity > 0 else 0

    def update_kelly_parameters(self, win_rate: float, win_loss_ratio: float):
        """更新凯利公式参数"""
        self._kelly_win_rate = max(0.45, min(0.75, win_rate))  # 限制在合理范围
        self._kelly_win_loss_ratio = max(1.0, min(3.0, win_loss_ratio))

    def check_stop_loss_take_profit(self, position: Position) -> Optional[str]:
        if position.current_price <= 0 or position.cost_price <= 0:
            return None

        pnl_ratio = (position.current_price - position.cost_price) / position.cost_price

        # 检查移动止损（优先）
        trailing_signal = self.check_trailing_stop(position)
        if trailing_signal:
            return trailing_signal

        # 检查固定止损
        if self.config.stop_loss_ratio and pnl_ratio <= -self.config.stop_loss_ratio:
            return "止损"

        if self.config.take_profit_ratio and pnl_ratio >= self.config.take_profit_ratio:
            return "止盈"

        if self.config.max_hold_days:
            hold_days = (datetime.now() - position.entry_time).days
            if hold_days >= self.config.max_hold_days:
                return "持有到期"

        return None

    def init_trailing_stop(self, position: Position, callback_ratio: float = 0.05):
        """初始化移动止损"""
        if position.stock_code not in self._trailing_stops:
            self._trailing_stops[position.stock_code] = TrailingStop(
                stock_code=position.stock_code,
                highest_price=position.current_price,
                stop_loss_price=position.current_price * (1 - callback_ratio),
                callback_ratio=callback_ratio,
                last_update=datetime.now()
            )

    def check_trailing_stop(self, position: Position) -> Optional[str]:
        """
        检查移动止损

        Returns:
            "移动止损" 或 None
        """
        trailing = self._trailing_stops.get(position.stock_code)
        if not trailing:
            return None

        current_price = position.current_price

        # 更新最高价
        if current_price > trailing.highest_price:
            trailing.highest_price = current_price
            trailing.stop_loss_price = current_price * (1 - trailing.callback_ratio)
            trailing.last_update = datetime.now()

        # 检查是否触发止损
        if current_price <= trailing.stop_loss_price:
            return "移动止损"

        return None

    def update_trailing_stop_callback(self, stock_code: str, new_callback_ratio: float):
        """更新移动止损回调比例"""
        trailing = self._trailing_stops.get(stock_code)
        if trailing:
            trailing.callback_ratio = new_callback_ratio

    def remove_trailing_stop(self, stock_code: str):
        """移除移动止损跟踪"""
        if stock_code in self._trailing_stops:
            del self._trailing_stops[stock_code]

    def calculate_position_limits(self, total_asset: float) -> Dict[str, float]:
        """
        计算仓位限制

        Returns:
            包含各种限制的字典
        """
        max_single = total_asset * self.config.max_single_position_ratio
        max_total = total_asset * self.config.max_total_position_ratio

        # 板块限制（如果有配置）
        sector_limit = 0.3  # 单个板块最大 30%

        return {
            'max_single_position': max_single,
            'max_total_position': max_total,
            'max_sector_position': total_asset * sector_limit,
            'max_positions': 10  # 最多持仓数
        }

    def calculate_stop_loss_price(self, cost_price: float) -> Optional[float]:
        if self.config.stop_loss_ratio:
            return cost_price * (1 - self.config.stop_loss_ratio)
        return None

    def calculate_take_profit_price(self, cost_price: float) -> Optional[float]:
        if self.config.take_profit_ratio:
            return cost_price * (1 + self.config.take_profit_ratio)
        return None

    def calculate_partial_exit_sizes(self, total_quantity: int, num_parts: int = 3) -> List[int]:
        """
        计算分批卖出的数量

        Args:
            total_quantity: 总持仓数量
            num_parts: 分批次数

        Returns:
            每批的数量列表
        """
        if num_parts <= 1:
            return [total_quantity]

        base_size = total_quantity // num_parts
        remainder = total_quantity % num_parts

        sizes = [base_size] * (num_parts - 1)

        # 最后一批包含余数
        last_size = base_size + remainder
        sizes.append(last_size)

        # 确保每批是100的整数倍（A股规则）
        sizes = [(size // 100) * 100 for size in sizes]

        # 调整最后一批，确保总数正确
        total_adjusted = sum(sizes)
        if total_adjusted < total_quantity:
            sizes[-1] += (total_quantity - total_adjusted)

        return sizes
