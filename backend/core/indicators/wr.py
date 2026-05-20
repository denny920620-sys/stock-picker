"""WR威廉指标模块"""
import pandas as pd
from .base import BaseIndicator


class WilliamsRIndicator(BaseIndicator):
    """WR威廉指标"""

    def __init__(self, period: int = 14,
                 high_col: str = '最高价', low_col: str = '最低价',
                 close_col: str = '收盘价'):
        """
        初始化威廉指标

        Args:
            period: WR周期
            high_col: 最高价列名
            low_col: 最低价列名
            close_col: 收盘价列名
        """
        params = {
            'period': period,
            'high_col': high_col,
            'low_col': low_col,
            'close_col': close_col
        }
        super().__init__('WR', params)

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算威廉指标

        Args:
            data: 包含价格数据的DataFrame

        Returns:
            添加了威廉指标列的DataFrame
        """
        df = data.copy()
        high_col = self.params['high_col']
        low_col = self.params['low_col']
        close_col = self.params['close_col']

        for col in [high_col, low_col, close_col]:
            if col not in df.columns:
                raise ValueError(f"数据中缺少 '{col}' 列")

        period = self.params['period']

        # 计算N日内最高价和最低价
        high_max = df[high_col].rolling(window=period).max()
        low_min = df[low_col].rolling(window=period).min()

        # 计算 WR = (最高价 - 收盘价) / (最高价 - 最低价) * -100
        df['WR'] = (high_max - df[close_col]) / \
                   (high_max - low_min).replace(0, pd.NA) * -100

        # 超买超卖信号（注意WR是负值，-20为超买，-80为超卖）
        df['WR超买'] = df['WR'] > -20
        df['WR超卖'] = df['WR'] < -80

        # 穿越信号
        df['WR上穿-50'] = ((df['WR'] > -50) &
                          (df['WR'].shift(1) <= -50))
        df['WR下穿-50'] = ((df['WR'] < -50) &
                          (df['WR'].shift(1) >= -50))

        return df

    def get_required_columns(self) -> list:
        return [self.params['high_col'], self.params['low_col'],
                self.params['close_col']]


# 便捷函数
def calculate_wr(data: pd.DataFrame, period: int = 14,
                 high_col: str = '最高价', low_col: str = '最低价',
                 close_col: str = '收盘价') -> pd.DataFrame:
    """
    便捷函数：计算威廉指标

    Args:
        data: 价格数据
        period: WR周期
        high_col: 最高价列名
        low_col: 最低价列名
        close_col: 收盘价列名

    Returns:
        包含威廉指标的DataFrame
    """
    wr = WilliamsRIndicator(period, high_col, low_col, close_col)
    return wr.calculate(data)

