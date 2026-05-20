"""KDJ指标模块"""
import pandas as pd
from .base import BaseIndicator


class KDJIndicator(BaseIndicator):
    """KDJ随机指标"""

    def __init__(self, n: int = 9, m1: int = 3, m2: int = 3,
                 high_col: str = '最高价', low_col: str = '最低价',
                 close_col: str = '收盘价'):
        """
        初始化KDJ指标

        Args:
            n: RSV周期
            m1: K值平滑周期
            m2: D值平滑周期
            high_col: 最高价列名
            low_col: 最低价列名
            close_col: 收盘价列名
        """
        params = {
            'n': n,
            'm1': m1,
            'm2': m2,
            'high_col': high_col,
            'low_col': low_col,
            'close_col': close_col
        }
        super().__init__('KDJ', params)

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算KDJ指标

        Args:
            data: 包含价格数据的DataFrame

        Returns:
            添加了KDJ指标列的DataFrame
        """
        df = data.copy()
        high_col = self.params['high_col']
        low_col = self.params['low_col']
        close_col = self.params['close_col']

        for col in [high_col, low_col, close_col]:
            if col not in df.columns:
                raise ValueError(f"数据中缺少 '{col}' 列")

        n = self.params['n']
        m1 = self.params['m1']
        m2 = self.params['m2']

        # 计算 RSV: (收盘价 - N日最低价) / (N日最高价 - N日最低价) * 100
        low_min = df[low_col].rolling(window=n).min()
        high_max = df[high_col].rolling(window=n).max()
        rsv = (df[close_col] - low_min) / (high_max - low_min) * 100

        # 计算 K 值: EMA(RSV, m1)
        df['K'] = rsv.ewm(com=m1 - 1, adjust=False).mean()

        # 计算 D 值: EMA(K, m2)
        df['D'] = df['K'].ewm(com=m2 - 1, adjust=False).mean()

        # 计算 J 值: 3K - 2D
        df['J'] = 3 * df['K'] - 2 * df['D']

        # 计算金叉死叉信号
        df['KDJ金叉'] = ((df['K'] > df['D']) &
                         (df['K'].shift(1) <= df['D'].shift(1)))
        df['KDJ死叉'] = ((df['K'] < df['D']) &
                         (df['K'].shift(1) >= df['D'].shift(1)))

        # 超买超卖信号
        df['KDJ超买'] = df['K'] > 80
        df['KDJ超卖'] = df['K'] < 20

        return df

    def get_required_columns(self) -> list:
        return [self.params['high_col'], self.params['low_col'],
                self.params['close_col']]


# 便捷函数
def calculate_kdj(data: pd.DataFrame, n: int = 9, m1: int = 3, m2: int = 3,
                  high_col: str = '最高价', low_col: str = '最低价',
                  close_col: str = '收盘价') -> pd.DataFrame:
    """
    便捷函数：计算KDJ指标

    Args:
        data: 价格数据
        n: RSV周期
        m1: K值平滑周期
        m2: D值平滑周期
        high_col: 最高价列名
        low_col: 最低价列名
        close_col: 收盘价列名

    Returns:
        包含KDJ指标的DataFrame
    """
    kdj = KDJIndicator(n, m1, m2, high_col, low_col, close_col)
    return kdj.calculate(data)

