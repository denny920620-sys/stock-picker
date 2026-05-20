"""增强版MACD+KDJ策略 - 整合多个买入条件和评分机制"""
import pandas as pd
from typing import Dict, Any, Optional
from .base import BaseStrategy, SignalType

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from backend.core.indicators import (
    MACDIndicator, KDJIndicator, RSIIndicator,
    VolumeIndicator, MovingAverageIndicator
)


class EnhancedMACDKDJStrategy(BaseStrategy):
    """
    增强版MACD+KDJ策略

    整合多个维度的买入条件：
    1. MACD金叉/多头
    2. KDJ金叉/未超买
    3. 成交量放大确认
    4. 均线支撑确认
    5. RSI状态确认
    6. 形态突破确认

    采用加权评分机制，总分≥70分才发出买入信号
    """

    def __init__(self, params: Optional[Dict[str, Any]] = None):
        """
        初始化增强版策略

        Args:
            params: 参数字典，可覆盖默认参数
        """
        default_params = {
            # 原MACD+KDJ参数
            'macd_fast': 12,
            'macd_slow': 26,
            'macd_signal': 9,
            'kdj_n': 9,
            'kdj_m1': 3,
            'kdj_m2': 3,
            'kdj_overbought': 80,
            'kdj_oversold': 20,

            # 新增参数
            'volume_multiplier': 1.5,           # 成交量倍数要求
            'volume_increase_days': 3,          # 连续放量天数
            'rsi_low': 30,                      # RSI低位
            'rsi_high': 70,                     # RSI高位
            'breakout_period': 20,              # 突破周期
            'min_score': 70,                    # 最低买入评分

            # 各条件权重（总分100）
            'weights': {
                'macd_signal': 25,
                'kdj_signal': 20,
                'volume_boost': 20,
                'ma_support': 15,
                'rsi_ok': 10,
                'breakout': 10
            }
        }

        if params:
            default_params.update(params)

        super().__init__('Enhanced_MACDKDJ', default_params)

    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        生成交易信号

        Args:
            data: 包含OHLCV数据的DataFrame

        Returns:
            添加了信号列的DataFrame
        """
        df = data.copy()

        # ========== 步骤1：计算所有需要的指标 ==========

        # 计算MACD
        macd = MACDIndicator(
            fast_period=self.params['macd_fast'],
            slow_period=self.params['macd_slow'],
            signal_period=self.params['macd_signal']
        )
        df = macd.calculate(df)

        # 计算KDJ
        kdj = KDJIndicator(
            n=self.params['kdj_n'],
            m1=self.params['kdj_m1'],
            m2=self.params['kdj_m2']
        )
        df = kdj.calculate(df)

        # 计算RSI
        rsi = RSIIndicator(period=14, price_col='收盘价')
        df = rsi.calculate(df)

        # 计算成交量指标
        volume = VolumeIndicator(ma_periods=[5, 10, 20], volume_column='成交量')
        df = volume.calculate(df)

        # 计算均线指标
        ma = MovingAverageIndicator(
            periods=[5, 10, 20, 60],
            price_column='收盘价',
            ma_types=['SMA']
        )
        df = ma.calculate(df)

        # ========== 步骤2：计算各个买入条件 ==========

        weights = self.params['weights']
        df['策略评分'] = 0

        # 条件1：MACD信号（25分）
        macd_golden_cross = df['MACD金叉']
        macd_bullish = df['DIF'] > df['DEA']
        df['MACD条件满足'] = macd_golden_cross | macd_bullish
        df.loc[df['MACD条件满足'], '策略评分'] += weights['macd_signal']

        # 条件2：KDJ信号（20分）
        kdj_golden_cross = df['KDJ金叉']
        kdj_bullish = (df['K'] > df['D']) & (df['K'] < self.params['kdj_overbought'])
        df['KDJ条件满足'] = kdj_golden_cross | kdj_bullish
        df.loc[df['KDJ条件满足'], '策略评分'] += weights['kdj_signal']

        # 条件3：成交量放大（20分）
        volume_multiplier = self.params['volume_multiplier']
        df['成交量放大'] = df['成交量倍数'] >= volume_multiplier

        # 连续放量检测
        if self.params['volume_increase_days'] > 1:
            n = self.params['volume_increase_days']
            df['连续放量'] = True
            for i in range(1, n):
                df['连续放量'] = df['连续放量'] & (df['成交量'] > df['成交量'].shift(i))
            df['成交量条件满足'] = df['成交量放大'] | df['连续放量']
        else:
            df['成交量条件满足'] = df['成交量放大']

        df.loc[df['成交量条件满足'], '策略评分'] += weights['volume_boost']

        # 条件4：均线支撑（15分）
        if '站上MA20' in df.columns:
            df['均线支撑'] = df['站上MA20']
        else:
            df['均线支撑'] = df['收盘价'] >= df['SMA20']

        # 均线多头排列加分
        if '均线多头' in df.columns:
            df['均线支撑'] = df['均线支撑'] | df['均线多头']

        df.loc[df['均线支撑'], '策略评分'] += weights['ma_support']

        # 条件5：RSI状态（10分）
        rsi_low = self.params['rsi_low']
        rsi_high = self.params['rsi_high']
        df['RSI合理'] = (df['RSI'] >= rsi_low) & (df['RSI'] <= rsi_high)

        # RSI超卖反弹加分
        df['RSI反弹'] = (df['RSI'] > rsi_low) & (df['RSI'].shift(1) <= rsi_low)
        df['RSI条件满足'] = df['RSI合理'] | df['RSI反弹']
        df.loc[df['RSI条件满足'], '策略评分'] += weights['rsi_ok']

        # 条件6：形态突破（10分）
        breakout_period = self.params['breakout_period']
        if '最高价' in df.columns:
            # 计算最近N日最高价
            df['N日最高'] = df['最高价'].rolling(window=breakout_period).max()
            df['突破新高'] = df['收盘价'] > df['N日最高']
            df['突破条件满足'] = df['突破新高']
        else:
            df['突破条件满足'] = False

        df.loc[df['突破条件满足'], '策略评分'] += weights['breakout']

        # ========== 步骤3：生成最终买入信号 ==========

        min_score = self.params['min_score']

        # 初始化信号列
        df['买入信号'] = False
        df['卖出信号'] = False
        df['信号类型'] = SignalType.NO_SIGNAL.value

        # 买入条件：评分达到要求
        buy_condition = df['策略评分'] >= min_score
        df.loc[buy_condition, '买入信号'] = True
        df.loc[buy_condition, '信号类型'] = SignalType.BUY.value

        # ========== 步骤4：生成卖出信号（保持原策略逻辑） ==========

        macd_death_cross = df['MACD死叉']
        kdj_death_cross = df['KDJ死叉']
        kdj_overbought = df['K'] > self.params['kdj_overbought']
        macd_bearish = df['DIF'] < df['DEA']

        sell_condition = (
            macd_death_cross |
            kdj_death_cross |
            kdj_overbought |
            (macd_bearish & kdj_death_cross)
        )

        df.loc[sell_condition, '卖出信号'] = True
        df.loc[sell_condition, '信号类型'] = SignalType.SELL.value

        return df


# 便捷函数
def create_enhanced_strategy(**kwargs) -> EnhancedMACDKDJStrategy:
    """创建增强版MACD+KDJ策略"""
    return EnhancedMACDKDJStrategy(kwargs)


def create_conservative_enhanced_strategy() -> EnhancedMACDKDJStrategy:
    """创建保守版本（要求更高评分）"""
    return EnhancedMACDKDJStrategy({
        'min_score': 80,
        'volume_multiplier': 2.0
    })


def create_aggressive_enhanced_strategy() -> EnhancedMACDKDJStrategy:
    """创建激进版本（要求较低评分）"""
    return EnhancedMACDKDJStrategy({
        'min_score': 60,
        'volume_multiplier': 1.2
    })
