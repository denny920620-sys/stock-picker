"""均线指标模块"""
import pandas as pd
from .base import BaseIndicator


class MovingAverageIndicator(BaseIndicator):
    """移动平均指标"""

    def __init__(self, periods: list = None, price_column: str = '收盘价',
                 ma_types: list = None):
        """
        初始化均线指标

        Args:
            periods: 周期列表，默认 [5, 10, 20, 60]
            price_column: 价格列名
            ma_types: 均线类型列表，['SMA', 'EMA']，默认都计算
        """
        if periods is None:
            periods = [5, 10, 20, 60]
        if ma_types is None:
            ma_types = ['SMA', 'EMA']

        params = {
            'periods': periods,
            'price_column': price_column,
            'ma_types': ma_types
        }
        super().__init__('MA', params)

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算均线指标

        Args:
            data: 包含价格数据的DataFrame

        Returns:
            添加了均线指标列的DataFrame
        """
        df = data.copy()
        price_col = self.params['price_column']

        if price_col not in df.columns:
            raise ValueError(f"数据中缺少 '{price_col}' 列")

        periods = self.params['periods']
        ma_types = self.params['ma_types']

        for period in periods:
            if 'SMA' in ma_types:
                # 简单移动平均
                df[f'SMA{period}'] = df[price_col].rolling(window=period).mean()

            if 'EMA' in ma_types:
                # 指数移动平均
                df[f'EMA{period}'] = df[price_col].ewm(span=period, adjust=False).mean()

        # 判断价格与均线关系
        if 5 in periods and 'SMA' in ma_types:
            df['站上MA5'] = df[price_col] >= df['SMA5']
        if 20 in periods and 'SMA' in ma_types:
            df['站上MA20'] = df[price_col] >= df['SMA20']

        # 均线排列（多头/空头）
        if all(p in periods for p in [5, 10, 20]) and 'SMA' in ma_types:
            df['均线多头'] = ((df['SMA5'] > df['SMA10']) &
                            (df['SMA10'] > df['SMA20']))
            df['均线空头'] = ((df['SMA5'] < df['SMA10']) &
                            (df['SMA10'] < df['SMA20']))

        return df

    def get_required_columns(self) -> list:
        return [self.params['price_column']]


# 便捷函数
def calculate_ma(data: pd.DataFrame, periods: list = None,
                price_column: str = '收盘价',
                ma_types: list = None) -> pd.DataFrame:
    """
    便捷函数：计算均线指标

    Args:
        data: 数据
        periods: 周期列表
        price_column: 价格列名
        ma_types: 均线类型

    Returns:
        DataFrame
    """
    ma_ind = MovingAverageIndicator(periods, price_column, ma_types)
    return ma_ind.calculate(data)


def calculate_sma(data: pd.DataFrame, period: int,
                 price_column: str = '收盘价') -> pd.Series:
    """
    便捷函数：计算单条SMA

    Args:
        data: 数据
        period: 周期
        price_column: 价格列名

    Returns:
        Series
    """
    return data[price_column].rolling(window=period).mean()


def calculate_ema(data: pd.DataFrame, period: int,
                 price_column: str = '收盘价') -> pd.Series:
    """
    便捷函数：计算单条EMA

    Args:
        data: 数据
        period: 周期
        price_column: 价格列名

    Returns:
        Series
    """
    return data[price_column].ewm(span=period, adjust=False).mean()
