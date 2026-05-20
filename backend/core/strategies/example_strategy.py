"""示例策略模块 - MACD+KDJ策略"""
import pandas as pd
from typing import Dict, Any, Optional
from .base import BaseStrategy, SignalType

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from backend.core.indicators import MACDIndicator, KDJIndicator


class MACDKDJStrategy(BaseStrategy):
    """
    MACD+KDJ 组合策略

    买入条件：
    1. MACD 金叉 或 DIF > DEA
    2. KDJ 金叉 或 K > D 且 K < 80（未超买）

    卖出条件：
    1. MACD 死叉
    2. KDJ 死叉 或 K > 80（超买）
    """

    def __init__(self, params: Optional[Dict[str, Any]] = None):
        """
        初始化策略

        Args:
            params: 参数字典，可覆盖默认参数
        """
        default_params = {
            'macd_fast': 12,
            'macd_slow': 26,
            'macd_signal': 9,
            'kdj_n': 9,
            'kdj_m1': 3,
            'kdj_m2': 3,
            'kdj_overbought': 80,
            'kdj_oversold': 20
        }

        if params:
            default_params.update(params)

        super().__init__('MACD_KDJ', default_params)

    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        生成交易信号

        Args:
            data: 包含OHLCV数据的DataFrame

        Returns:
            添加了信号列的DataFrame
        """
        df = data.copy()

        # 计算MACD指标
        macd = MACDIndicator(
            fast_period=self.params['macd_fast'],
            slow_period=self.params['macd_slow'],
            signal_period=self.params['macd_signal']
        )
        df = macd.calculate(df)

        # 计算KDJ指标
        kdj = KDJIndicator(
            n=self.params['kdj_n'],
            m1=self.params['kdj_m1'],
            m2=self.params['kdj_m2']
        )
        df = kdj.calculate(df)

        # 初始化信号列
        df['买入信号'] = False
        df['卖出信号'] = False
        df['信号类型'] = SignalType.NO_SIGNAL.value

        # 生成买入信号
        # 条件1: MACD 金叉
        macd_golden_cross = df['MACD金叉']
        # 条件2: KDJ 金叉
        kdj_golden_cross = df['KDJ金叉']
        # 条件3: MACD 多头排列（DIF > DEA）且 KDJ 未超买
        macd_bullish = df['DIF'] > df['DEA']
        kdj_not_overbought = df['K'] < self.params['kdj_overbought']

        # 组合买入条件
        buy_condition = (
            macd_golden_cross |
            kdj_golden_cross |
            (macd_bullish & kdj_golden_cross)
        )

        df.loc[buy_condition, '买入信号'] = True
        df.loc[buy_condition, '信号类型'] = SignalType.BUY.value

        # 生成卖出信号
        # 条件1: MACD 死叉
        macd_death_cross = df['MACD死叉']
        # 条件2: KDJ 死叉
        kdj_death_cross = df['KDJ死叉']
        # 条件3: KDJ 超买
        kdj_overbought = df['K'] > self.params['kdj_overbought']
        # 条件4: MACD 空头排列（DIF < DEA）
        macd_bearish = df['DIF'] < df['DEA']

        # 组合卖出条件
        sell_condition = (
            macd_death_cross |
            kdj_death_cross |
            kdj_overbought |
            (macd_bearish & kdj_death_cross)
        )

        df.loc[sell_condition, '卖出信号'] = True
        df.loc[sell_condition, '信号类型'] = SignalType.SELL.value

        return df


class SimpleMovingAverageStrategy(BaseStrategy):
    """
    简单均线策略

    买入条件：
    - 短期均线上穿长期均线（金叉）

    卖出条件：
    - 短期均线下穿长期均线（死叉）
    """

    def __init__(self, short_period: int = 5, long_period: int = 20,
                 price_col: str = '收盘价'):
        """
        初始化均线策略

        Args:
            short_period: 短期均线周期
            long_period: 长期均线周期
            price_col: 价格列名
        """
        params = {
            'short_period': short_period,
            'long_period': long_period,
            'price_col': price_col
        }
        super().__init__('SMA_CROSS', params)

    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        df = data.copy()

        price_col = self.params['price_col']
        short_period = self.params['short_period']
        long_period = self.params['long_period']

        # 计算均线
        df['SMA_SHORT'] = df[price_col].rolling(window=short_period).mean()
        df['SMA_LONG'] = df[price_col].rolling(window=long_period).mean()

        # 初始化信号
        df['买入信号'] = False
        df['卖出信号'] = False
        df['信号类型'] = SignalType.NO_SIGNAL.value

        # 金叉买入
        golden_cross = (
            (df['SMA_SHORT'] > df['SMA_LONG']) &
            (df['SMA_SHORT'].shift(1) <= df['SMA_LONG'].shift(1))
        )
        df.loc[golden_cross, '买入信号'] = True
        df.loc[golden_cross, '信号类型'] = SignalType.BUY.value

        # 死叉卖出
        death_cross = (
            (df['SMA_SHORT'] < df['SMA_LONG']) &
            (df['SMA_SHORT'].shift(1) >= df['SMA_LONG'].shift(1))
        )
        df.loc[death_cross, '卖出信号'] = True
        df.loc[death_cross, '信号类型'] = SignalType.SELL.value

        return df


# 便捷函数
def create_macd_kdj_strategy(**kwargs) -> MACDKDJStrategy:
    """创建MACD+KDJ策略"""
    return MACDKDJStrategy(kwargs)


def create_sma_strategy(short_period: int = 5, long_period: int = 20) -> SimpleMovingAverageStrategy:
    """创建均线策略"""
    return SimpleMovingAverageStrategy(short_period, long_period)

