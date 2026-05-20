"""MACD指标模块"""
import pandas as pd
from .base import BaseIndicator


class MACDIndicator(BaseIndicator):
    """MACD指标"""

    def __init__(self, fast_period: int = 12, slow_period: int = 26,
                 signal_period: int = 9, price_column: str = '收盘价'):
        """
        初始化MACD指标

        Args:
            fast_period: 快线周期
            slow_period: 慢线周期
            signal_period: 信号线周期
            price_column: 价格列名
        """
        params = {
            'fast_period': fast_period,
            'slow_period': slow_period,
            'signal_period': signal_period,
            'price_column': price_column
        }
        super().__init__('MACD', params)

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算MACD指标

        Args:
            data: 包含价格数据的DataFrame

        Returns:
            添加了MACD指标列的DataFrame
        """
        df = data.copy()
        price_col = self.params['price_column']

        if price_col not in df.columns:
            raise ValueError(f"数据中缺少 '{price_col}' 列")

        fast_period = self.params['fast_period']
        slow_period = self.params['slow_period']
        signal_period = self.params['signal_period']

        # 计算EMA快线
        df['EMA快线'] = df[price_col].ewm(span=fast_period, adjust=False).mean()

        # 计算EMA慢线
        df['EMA慢线'] = df[price_col].ewm(span=slow_period, adjust=False).mean()

        # 计算DIF
        df['DIF'] = df['EMA快线'] - df['EMA慢线']

        # 计算DEA
        df['DEA'] = df['DIF'].ewm(span=signal_period, adjust=False).mean()

        # 计算MACD柱
        df['MACD柱'] = (df['DIF'] - df['DEA']) * 2

        # 计算金叉死叉信号
        df['MACD金叉'] = ((df['DIF'] > df['DEA']) &
                         (df['DIF'].shift(1) <= df['DEA'].shift(1)))
        df['MACD死叉'] = ((df['DIF'] < df['DEA']) &
                         (df['DIF'].shift(1) >= df['DEA'].shift(1)))

        return df

    def get_required_columns(self) -> list:
        return [self.params['price_column']]


# 便捷函数
def calculate_macd(data: pd.DataFrame, fast_period: int = 12,
                   slow_period: int = 26, signal_period: int = 9,
                   price_column: str = '收盘价') -> pd.DataFrame:
    """
    便捷函数：计算MACD指标

    Args:
        data: 价格数据
        fast_period: 快线周期
        slow_period: 慢线周期
        signal_period: 信号线周期
        price_column: 价格列名

    Returns:
        包含MACD指标的DataFrame
    """
    macd = MACDIndicator(fast_period, slow_period, signal_period, price_column)
    return macd.calculate(data)
