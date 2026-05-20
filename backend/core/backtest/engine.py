"""回测核心引擎模块"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
from .stats import BacktestStats

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from backend.trading.models import Trade, Position, Order


@dataclass
class BacktestResult:
    """回测结果数据类"""
    initial_cash: float
    final_cash: float
    final_equity: float
    total_return: float
    annual_return: float
    max_drawdown: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    total_trades: int
    win_rate: float
    profit_factor: float
    avg_win: float
    avg_loss: float
    equity_curve: pd.Series
    drawdown_curve: pd.Series
    trades: List[Trade]
    positions: Dict[str, Position]
    signals: pd.DataFrame


class BacktestEngine:
    """回测核心引擎"""

    def __init__(self, initial_cash: float = 100000.0,
                 commission_rate: float = 0.0003,
                 slippage: float = 0.001,
                 min_commission: float = 5.0,
                 max_position_ratio: float = 0.2):
        """
        初始化回测引擎

        Args:
            initial_cash: 初始资金
            commission_rate: 佣金率
            slippage: 滑点（成交价相对于收盘价的比例）
            min_commission: 最低佣金
            max_position_ratio: 单只股票最大仓位比例
        """
        self.initial_cash = initial_cash
        self.commission_rate = commission_rate
        self.slippage = slippage
        self.min_commission = min_commission
        self.max_position_ratio = max_position_ratio

        # 状态变量
        self.cash = initial_cash
        self.positions: Dict[str, Position] = {}
        self.trades: List[Trade] = []
        self.equity_history: List[float] = []
        self.date_history: List[Any] = []

    def reset(self):
        """重置回测状态"""
        self.cash = self.initial_cash
        self.positions = {}
        self.trades = []
        self.equity_history = []
        self.date_history = []

    def _calculate_commission(self, amount: float) -> float:
        """
        计算佣金

        Args:
            amount: 交易金额

        Returns:
            佣金
        """
        commission = amount * self.commission_rate
        return max(commission, self.min_commission)

    def _calculate_trade_price(self, close_price: float, direction: str) -> float:
        """
        计算实际成交价（考虑滑点）

        Args:
            close_price: 收盘价
            direction: 方向 'BUY' 或 'SELL'

        Returns:
            实际成交价
        """
        if direction == 'BUY':
            return close_price * (1 + self.slippage)
        else:
            return close_price * (1 - self.slippage)

    def _execute_buy(self, stock_code: str, stock_name: str,
                     close_price: float, date: Any,
                     strategy_name: str = 'Backtest'):
        """
        执行买入操作

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            close_price: 收盘价
            date: 日期
            strategy_name: 策略名称
        """
        # 计算可买入金额（使用当前总权益计算）
        current_equity = self.cash
        for pos in self.positions.values():
            current_equity += pos.current_price * pos.quantity

        max_amount = current_equity * self.max_position_ratio

        if self.cash < self.min_commission * 2:
            return

        # 计算买入价格（考虑滑点）
        buy_price = self._calculate_trade_price(close_price, 'BUY')

        # 计算可买入股数（100股的整数倍）
        amount = min(max_amount, self.cash)
        shares = int(amount / buy_price / 100) * 100

        if shares < 100:
            return

        # 计算实际金额和佣金
        trade_amount = shares * buy_price
        commission = self._calculate_commission(trade_amount)
        total_cost = trade_amount + commission

        if total_cost > self.cash:
            shares = int((self.cash - commission) / buy_price / 100) * 100
            if shares < 100:
                return
            trade_amount = shares * buy_price
            commission = self._calculate_commission(trade_amount)
            total_cost = trade_amount + commission

        # 更新现金
        self.cash -= total_cost

        # 创建或更新持仓
        if stock_code in self.positions:
            # 加仓：计算新的成本价
            pos = self.positions[stock_code]
            old_value = pos.cost_price * pos.quantity
            new_value = buy_price * shares
            total_shares = pos.quantity + shares
            new_cost_price = (old_value + new_value) / total_shares

            pos.quantity = total_shares
            pos.available_qty = total_shares
            pos.cost_price = new_cost_price
            pos.current_price = close_price
        else:
            pos = Position(
                position_id=f'POS_{stock_code}_{date}',
                stock_code=stock_code,
                stock_name=stock_name,
                quantity=shares,
                available_qty=shares,
                cost_price=buy_price,
                current_price=close_price,
                entry_time=date if isinstance(date, datetime) else datetime.now(),
                strategy_name=strategy_name
            )
            self.positions[stock_code] = pos

        # 记录交易
        trade = Trade(
            trade_id=f'TRADE_BUY_{stock_code}_{date}',
            stock_code=stock_code,
            stock_name=stock_name,
            direction='BUY',
            quantity=shares,
            price=buy_price,
            amount=trade_amount,
            trade_time=date if isinstance(date, datetime) else datetime.now(),
            strategy_name=strategy_name
        )
        self.trades.append(trade)

    def _execute_sell(self, stock_code: str, stock_name: str,
                      close_price: float, date: Any,
                      strategy_name: str = 'Backtest'):
        """
        执行卖出操作

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            close_price: 收盘价
            date: 日期
            strategy_name: 策略名称
        """
        if stock_code not in self.positions:
            return

        pos = self.positions[stock_code]
        shares = pos.quantity

        if shares <= 0:
            return

        # 计算卖出价格（考虑滑点）
        sell_price = self._calculate_trade_price(close_price, 'SELL')

        # 计算金额和佣金
        trade_amount = shares * sell_price
        commission = self._calculate_commission(trade_amount)
        net_proceeds = trade_amount - commission

        # 计算盈亏
        cost_basis = pos.cost_price * shares
        pnl = net_proceeds - cost_basis
        pnl_ratio = pnl / cost_basis if cost_basis > 0 else 0

        # 更新现金
        self.cash += net_proceeds

        # 记录交易
        trade = Trade(
            trade_id=f'TRADE_SELL_{stock_code}_{date}',
            stock_code=stock_code,
            stock_name=stock_name,
            direction='SELL',
            quantity=shares,
            price=sell_price,
            amount=trade_amount,
            trade_time=date if isinstance(date, datetime) else datetime.now(),
            strategy_name=strategy_name,
            pnl=pnl,
            pnl_ratio=pnl_ratio
        )
        self.trades.append(trade)

        # 删除持仓
        del self.positions[stock_code]

    def _update_positions_price(self, prices: Dict[str, float]):
        """
        更新持仓的当前价格

        Args:
            prices: 股票价格字典 {code: price}
        """
        for code, pos in self.positions.items():
            if code in prices:
                pos.current_price = prices[code]

    def _calculate_current_equity(self) -> float:
        """
        计算当前总权益

        Returns:
            总权益（现金 + 持仓市值）
        """
        equity = self.cash
        for pos in self.positions.values():
            equity += pos.current_price * pos.quantity
        return equity

    def _close_all_positions(self, close_prices: Dict[str, float], date: Any):
        """
        回测结束时平掉所有持仓

        Args:
            close_prices: 收盘价字典
            date: 日期
        """
        # 复制持仓列表，因为遍历时会删除
        stock_codes = list(self.positions.keys())
        for code in stock_codes:
            if code in close_prices:
                pos = self.positions[code]
                self._execute_sell(code, pos.stock_name, close_prices[code], date)

    def run_single_stock(self, data: pd.DataFrame, strategy,
                         stock_code: str = 'STOCK',
                         stock_name: str = '股票') -> BacktestResult:
        """
        单股票回测

        Args:
            data: 包含OHLCV数据的DataFrame，需要有'收盘价'列
            strategy: 策略实例，需要有generate_signals方法
                     或者是一个DataFrame，包含'买入信号'和'卖出信号'列
            stock_code: 股票代码
            stock_name: 股票名称

        Returns:
            回测结果
        """
        self.reset()

        df = data.copy()

        # 生成信号
        if hasattr(strategy, 'generate_signals'):
            df = strategy.generate_signals(df)
        else:
            # 假设strategy已经是包含信号的DataFrame
            pass

        # 确保有必要的列
        if '收盘价' not in df.columns:
            raise ValueError("数据中缺少 '收盘价' 列")

        if '买入信号' not in df.columns:
            df['买入信号'] = False
        if '卖出信号' not in df.columns:
            df['卖出信号'] = False

        # 逐日回测
        for idx, row in df.iterrows():
            current_date = idx
            close_price = row['收盘价']

            # 更新持仓价格
            self._update_positions_price({stock_code: close_price})

            # 检查并执行信号
            if row['卖出信号'] and stock_code in self.positions:
                self._execute_sell(stock_code, stock_name, close_price, current_date)

            if row['买入信号'] and stock_code not in self.positions:
                self._execute_buy(stock_code, stock_name, close_price, current_date)

            # 记录权益
            current_equity = self._calculate_current_equity()
            self.equity_history.append(current_equity)
            self.date_history.append(current_date)

        # 回测结束，平掉所有持仓
        if len(df) > 0:
            last_date = df.index[-1]
            last_price = df['收盘价'].iloc[-1]
            self._close_all_positions({stock_code: last_price}, last_date)

            # 记录最终权益
            final_equity = self._calculate_current_equity()
            if len(self.equity_history) == len(df):
                self.equity_history[-1] = final_equity
            else:
                self.equity_history.append(final_equity)
                self.date_history.append(last_date)

        # 生成结果
        return self._create_result(df)

    def _create_result(self, original_data: pd.DataFrame) -> BacktestResult:
        """
        创建回测结果

        Args:
            original_data: 原始数据

        Returns:
            回测结果
        """
        # 创建权益曲线
        equity_series = pd.Series(self.equity_history, index=self.date_history)

        # 计算收益率序列
        returns = equity_series.pct_change().dropna()

        # 计算最大回撤曲线
        rolling_max = equity_series.cummax()
        drawdown_series = (equity_series - rolling_max) / rolling_max

        # 计算各项指标
        total_return = (equity_series.iloc[-1] / self.initial_cash) - 1
        annual_return = BacktestStats.calculate_annual_return(equity_series)
        max_drawdown = BacktestStats.calculate_max_drawdown(equity_series)
        sharpe_ratio = BacktestStats.calculate_sharpe_ratio(returns)
        sortino_ratio = BacktestStats.calculate_sortino_ratio(returns)
        calmar_ratio = BacktestStats.calculate_calmar_ratio(equity_series)
        win_rate = BacktestStats.calculate_win_rate(self.trades)
        profit_factor = BacktestStats.calculate_profit_factor(self.trades)
        avg_win, avg_loss = BacktestStats.calculate_avg_win_loss(self.trades)

        # 过滤出已平仓的交易
        closed_trades = [t for t in self.trades if t.direction == 'SELL']

        return BacktestResult(
            initial_cash=self.initial_cash,
            final_cash=self.cash,
            final_equity=equity_series.iloc[-1] if len(equity_series) > 0 else self.initial_cash,
            total_return=total_return,
            annual_return=annual_return,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            calmar_ratio=calmar_ratio,
            total_trades=len(closed_trades),
            win_rate=win_rate,
            profit_factor=profit_factor,
            avg_win=avg_win,
            avg_loss=avg_loss,
            equity_curve=equity_series,
            drawdown_curve=drawdown_series,
            trades=self.trades,
            positions=self.positions.copy(),
            signals=original_data
        )

