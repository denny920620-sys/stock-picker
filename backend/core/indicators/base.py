"""指标基类模块"""
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class BaseIndicator(ABC):
    """技术指标基类"""

    def __init__(self, name: str, params: Optional[Dict[str, Any]] = None):
        """
        初始化指标

        Args:
            name: 指标名称
            params: 参数字典
        """
        self.name = name
        self.params = params or {}
        self._validate_params()

    def _validate_params(self):
        """验证参数，子类可覆盖"""
        pass

    @abstractmethod
    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算指标

        Args:
            data: 包含OHLCV数据的DataFrame

        Returns:
            包含计算结果的DataFrame，会添加新列到原数据
        """
        pass

    def get_required_columns(self) -> list:
        """
        获取需要的数据列名

        Returns:
            需要的列名列表
        """
        return ['收盘价']

    def __call__(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        允许直接调用实例进行计算

        Args:
            data: 包含OHLCV数据的DataFrame

        Returns:
            计算后的DataFrame
        """
        return self.calculate(data)
