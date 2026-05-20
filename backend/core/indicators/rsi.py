"""RSI指标模块"""
import pandas as pd
import numpy as np
from .base import BaseIndicator


class RSIIndicator(BaseIndicator):
    """RSI相对强弱指标"""

    def __init__(self, period: int = 14, price_col: str = '收盘价'):
        """
        初始化RSI指标

        Args:
            period: RSI周期
            price_col: 价格列名
        """
        params = {
            'period': period,
            'price_col': price_col
        }
        super().__init__('RSI', params)

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算RSI指标

        Args:
            data: 包含价格数据的DataFrame

        Returns:
            添加了RSI指标列的DataFrame
        """
        df = data.copy()
        price_col = self.params['price_col']

        if price_col not in df.columns:
            raise ValueError(f"数据中缺少 '{price_col}' 列")

        period = self.params['period']

        # 计算价格变化
        delta = df[price_col].diff()

        # 分离上涨和下跌
        gain = (delta.where(delta > 0, 0)).fillna(0)
        loss = (-delta.where(delta < 0, 0)).fillna(0)

        # 计算平均涨跌
        avg_gain = gain.rolling(window=period).mean()
        avg_loss = loss.rolling(window=period).mean()

        # 计算 RS 和 RSI
        rs = avg_gain / avg_loss.replace(0, np.nan)
        df['RSI'] = 100 - (100 / (1 + rs))

        # 超买超卖信号
        df['RSI超买'] = df['RSI'] > 70
        df['RSI超卖'] = df['RSI'] < 30

        # RSI金叉死叉（穿过50中线）
        df['RSI上穿50'] = ((df['RSI'] > 50) &
                           (df['RSI'].shift(1) <= 50))
        df['RSI下穿50'] = ((df['RSI'] < 50) &
                           (df['RSI'].shift(1) >= 50))

        return df

    def get_required_columns(self) -> list:
        return [self.params['price_col']]


# 便捷函数
def calculate_rsi(data: pd.DataFrame, period: int = 14,
                  price_col: str = '收盘价') -> pd.DataFrame:
    """
    便捷函数：计算RSI指标

    Args:
        data: 价格数据
        period: RSI周期
        price_col: 价格列名

    Returns:
        包含RSI指标的DataFrame
    """
    rsi = RSIIndicator(period, price_col)
    return rsi.calculate(data)

