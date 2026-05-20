"""BOLL布林带指标模块"""
import pandas as pd
from .base import BaseIndicator


class BollingerBandsIndicator(BaseIndicator):
    """BOLL布林带指标"""

    def __init__(self, period: int = 20, std_dev: float = 2.0,
                 price_col: str = '收盘价'):
        """
        初始化布林带指标

        Args:
            period: 周期
            std_dev: 标准差倍数
            price_col: 价格列名
        """
        params = {
            'period': period,
            'std_dev': std_dev,
            'price_col': price_col
        }
        super().__init__('BOLL', params)

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算布林带指标

        Args:
            data: 包含价格数据的DataFrame

        Returns:
            添加了布林带指标列的DataFrame
        """
        df = data.copy()
        price_col = self.params['price_col']

        if price_col not in df.columns:
            raise ValueError(f"数据中缺少 '{price_col}' 列")

        period = self.params['period']
        std_dev = self.params['std_dev']

        # 计算中轨（均线）
        df['BOLL中轨'] = df[price_col].rolling(window=period).mean()

        # 计算标准差
        rolling_std = df[price_col].rolling(window=period).std()

        # 计算上轨和下轨
        df['BOLL上轨'] = df['BOLL中轨'] + (rolling_std * std_dev)
        df['BOLL下轨'] = df['BOLL中轨'] - (rolling_std * std_dev)

        # 计算带宽
        df['BOLL带宽'] = (df['BOLL上轨'] - df['BOLL下轨']) / df['BOLL中轨']

        # 计算位置百分比（当前价格在带宽中的位置）
        df['BOLL位置'] = (df[price_col] - df['BOLL下轨']) / \
                         (df['BOLL上轨'] - df['BOLL下轨'])

        # 突破信号
        df['BOLL突破上轨'] = df[price_col] > df['BOLL上轨']
        df['BOLL跌破下轨'] = df[price_col] < df['BOLL下轨']

        # 穿越中轨信号
        df['BOLL上穿中轨'] = ((df[price_col] > df['BOLL中轨']) &
                              (df[price_col].shift(1) <= df['BOLL中轨'].shift(1)))
        df['BOLL下穿中轨'] = ((df[price_col] < df['BOLL中轨']) &
                              (df[price_col].shift(1) >= df['BOLL中轨'].shift(1)))

        return df

    def get_required_columns(self) -> list:
        return [self.params['price_col']]


# 便捷函数
def calculate_boll(data: pd.DataFrame, period: int = 20, std_dev: float = 2.0,
                   price_col: str = '收盘价') -> pd.DataFrame:
    """
    便捷函数：计算布林带指标

    Args:
        data: 价格数据
        period: 周期
        std_dev: 标准差倍数
        price_col: 价格列名

    Returns:
        包含布林带指标的DataFrame
    """
    boll = BollingerBandsIndicator(period, std_dev, price_col)
    return boll.calculate(data)

