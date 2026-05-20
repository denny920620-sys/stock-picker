"""形态识别基类模块"""
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class BasePattern(ABC):
    """K线形态基类"""

    def __init__(self, name: str, params: Optional[Dict[str, Any]] = None):
        """
        初始化形态识别器

        Args:
            name: 形态名称
            params: 参数字典
        """
        self.name = name
        self.params = params or {}
        self._validate_params()

    def _validate_params(self):
        """验证参数，子类可覆盖"""
        pass

    @abstractmethod
    def recognize(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        识别形态

        Args:
            data: 包含OHLC数据的DataFrame

        Returns:
            添加了形态识别结果列的DataFrame
        """
        pass

    def get_required_columns(self) -> list:
        """
        获取需要的数据列名

        Returns:
            需要的列名列表
        """
        return ['开盘价', '最高价', '最低价', '收盘价']

    def __call__(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        允许直接调用实例进行识别

        Args:
            data: 包含OHLC数据的DataFrame

        Returns:
            识别结果
        """
        return self.recognize(data)


def calculate_candle_properties(data: pd.DataFrame) -> pd.DataFrame:
    """
    计算K线属性

    Args:
        data: K线数据

    Returns:
        添加了K线属性的DataFrame
    """
    df = data.copy()

    # 实体大小
    df['实体大小'] = abs(df['收盘价'] - df['开盘价'])

    # 上影线
    df['上影线'] = df.apply(
        lambda row: row['最高价'] - max(row['开盘价'], row['收盘价']),
        axis=1
    )

    # 下影线
    df['下影线'] = df.apply(
        lambda row: min(row['开盘价'], row['收盘价']) - row['最低价'],
        axis=1
    )

    # 实体方向：1=阳线，-1=阴线，0=平盘
    df['K线方向'] = df.apply(
        lambda row: 1 if row['收盘价'] > row['开盘价'] else
                   -1 if row['收盘价'] < row['开盘价'] else 0,
        axis=1
    )

    # K线位置（相对于前一根）
    df['实体位置%'] = (df['收盘价'] + df['开盘价']) / 2

    return df
