"""CCI指标模块"""
import pandas as pd
from .base import BaseIndicator


class CCIIndicator(BaseIndicator):
    """CCI顺势指标"""

    def __init__(self, period: int = 20,
                 high_col: str = '最高价', low_col: str = '最低价',
                 close_col: str = '收盘价'):
        """
        初始化CCI指标

        Args:
            period: CCI周期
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
        super().__init__('CCI', params)

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算CCI指标

        Args:
            data: 包含价格数据的DataFrame

        Returns:
            添加了CCI指标列的DataFrame
        """
        df = data.copy()
        high_col = self.params['high_col']
        low_col = self.params['low_col']
        close_col = self.params['close_col']

        for col in [high_col, low_col, close_col]:
            if col not in df.columns:
                raise ValueError(f"数据中缺少 '{col}' 列")

        period = self.params['period']

        # 计算典型价格 TP = (最高价 + 最低价 + 收盘价) / 3
        tp = (df[high_col] + df[low_col] + df[close_col]) / 3
        df['TP'] = tp

        # 计算TP的移动平均
        ma_tp = tp.rolling(window=period).mean()
        df['TP_MA'] = ma_tp

        # 计算平均绝对偏差 MD
        def mean_deviation(x):
            return abs(x - x.mean()).mean()

        md = tp.rolling(window=period).apply(mean_deviation, raw=True)
        df['MD'] = md

        # 计算 CCI = (TP - MA_TP) / (0.015 * MD)
        df['CCI'] = (tp - ma_tp) / (0.015 * md.replace(0, pd.NA))

        # 超买超卖信号
        df['CCI超买'] = df['CCI'] > 100
        df['CCI超卖'] = df['CCI'] < -100

        # 穿越0线信号
        df['CCI上穿0'] = ((df['CCI'] > 0) &
                         (df['CCI'].shift(1) <= 0))
        df['CCI下穿0'] = ((df['CCI'] < 0) &
                         (df['CCI'].shift(1) >= 0))

        return df

    def get_required_columns(self) -> list:
        return [self.params['high_col'], self.params['low_col'],
                self.params['close_col']]


# 便捷函数
def calculate_cci(data: pd.DataFrame, period: int = 20,
                  high_col: str = '最高价', low_col: str = '最低价',
                  close_col: str = '收盘价') -> pd.DataFrame:
    """
    便捷函数：计算CCI指标

    Args:
        data: 价格数据
        period: CCI周期
        high_col: 最高价列名
        low_col: 最低价列名
        close_col: 收盘价列名

    Returns:
        包含CCI指标的DataFrame
    """
    cci = CCIIndicator(period, high_col, low_col, close_col)
    return cci.calculate(data)

