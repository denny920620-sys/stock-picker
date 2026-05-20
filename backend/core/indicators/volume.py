"""成交量和换手率指标模块"""
import pandas as pd
import numpy as np
from .base import BaseIndicator


class VolumeIndicator(BaseIndicator):
    """成交量指标"""

    def __init__(self, ma_periods: list = None, volume_column: str = '成交量'):
        """
        初始化成交量指标

        Args:
            ma_periods: 均线周期列表，默认 [5, 10, 20]
            volume_column: 成交量列名
        """
        if ma_periods is None:
            ma_periods = [5, 10, 20]
        params = {
            'ma_periods': ma_periods,
            'volume_column': volume_column
        }
        super().__init__('Volume', params)

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算成交量指标

        Args:
            data: 包含成交量数据的DataFrame

        Returns:
            添加了成交量指标列的DataFrame
        """
        df = data.copy()
        volume_col = self.params['volume_column']

        if volume_col not in df.columns:
            raise ValueError(f"数据中缺少 '{volume_col}' 列")

        ma_periods = self.params['ma_periods']

        # 计算各周期均线
        for period in ma_periods:
            col_name = f'{period}日均量'
            df[col_name] = df[volume_col].rolling(window=period).mean()

        # 计算成交量与5日均线的倍数
        if 5 in ma_periods:
            df['成交量倍数'] = df[volume_col] / df['5日均量']
            df['成交量翻倍'] = df['成交量倍数'] >= 2.0

            # 计算量比
            df['量比'] = df[volume_col] / df['5日均量']

        return df

    def get_required_columns(self) -> list:
        return [self.params['volume_column']]


class TurnoverIndicator(BaseIndicator):
    """换手率指标"""

    def __init__(self, min_rate: float = 1.0, max_rate: float = 10.0,
                 turnover_column: str = '换手率'):
        """
        初始化换手率指标

        Args:
            min_rate: 最小活跃换手率
            max_rate: 最大活跃换手率
            turnover_column: 换手率列名
        """
        params = {
            'min_rate': min_rate,
            'max_rate': max_rate,
            'turnover_column': turnover_column
        }
        super().__init__('Turnover', params)

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算换手率指标

        Args:
            data: 包含换手率数据的DataFrame

        Returns:
            添加了换手率指标列的DataFrame
        """
        df = data.copy()
        turnover_col = self.params['turnover_column']

        if turnover_col not in df.columns:
            raise ValueError(f"数据中缺少 '{turnover_col}' 列")

        min_rate = self.params['min_rate']
        max_rate = self.params['max_rate']

        # 判断换手率是否在活跃区间
        df['换手率活跃'] = ((df[turnover_col] >= min_rate) &
                            (df[turnover_col] <= max_rate))

        # 换手率分级
        df['换手率等级'] = pd.cut(
            df[turnover_col],
            bins=[-np.inf, 1, 3, 7, 10, np.inf],
            labels=['极低', '低', '中等', '高', '极高']
        )

        return df

    def get_required_columns(self) -> list:
        return [self.params['turnover_column']]


# 便捷函数
def calculate_volume_indicators(data: pd.DataFrame,
                               ma_periods: list = None) -> pd.DataFrame:
    """
    便捷函数：计算成交量指标

    Args:
        data: 数据
        ma_periods: 均线周期

    Returns:
        DataFrame
    """
    volume_ind = VolumeIndicator(ma_periods)
    return volume_ind.calculate(data)


def calculate_turnover_indicators(data: pd.DataFrame,
                                  min_rate: float = 1.0,
                                  max_rate: float = 10.0) -> pd.DataFrame:
    """
    便捷函数：计算换手率指标

    Args:
        data: 数据
        min_rate: 最小活跃换手率
        max_rate: 最大活跃换手率

    Returns:
        DataFrame
    """
    turnover_ind = TurnoverIndicator(min_rate, max_rate)
    return turnover_ind.calculate(data)
