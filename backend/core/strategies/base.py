"""策略基类模块"""
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from enum import Enum


class SignalType(Enum):
    """信号类型"""
    BUY = "买入"
    SELL = "卖出"
    HOLD = "持有"
    NO_SIGNAL = "无信号"


class BaseStrategy(ABC):
    """策略基类"""

    def __init__(self, name: str, params: Optional[Dict[str, Any]] = None):
        """
        初始化策略

        Args:
            name: 策略名称
            params: 参数字典
        """
        self.name = name
        self.params = params or {}
        self._validate_params()

    def _validate_params(self):
        """验证参数，子类可覆盖"""
        pass

    @abstractmethod
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        生成交易信号

        Args:
            data: 包含OHLCV和指标的数据

        Returns:
            添加了信号列的DataFrame
        """
        pass

    def get_required_columns(self) -> list:
        """
        获取需要的数据列名

        Returns:
            需要的列名列表
        """
        return ['日期', '开盘价', '最高价', '最低价', '收盘价', '成交量']

    def __call__(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        允许直接调用实例生成信号

        Args:
            data: 数据

        Returns:
            信号结果
        """
        return self.generate_signals(data)


class SignalCombiner:
    """
    信号组合器
    用于组合多个条件产生最终信号
    """

    @staticmethod
    def combine_and(conditions: list) -> pd.Series:
        """
        AND组合：所有条件都满足

        Args:
            conditions: 布尔Series列表

        Returns:
            组合结果
        """
        if not conditions:
            return pd.Series()

        result = conditions[0].copy()
        for cond in conditions[1:]:
            result = result & cond
        return result

    @staticmethod
    def combine_or(conditions: list) -> pd.Series:
        """
        OR组合：任一条件满足

        Args:
            conditions: 布尔Series列表

        Returns:
            组合结果
        """
        if not conditions:
            return pd.Series()

        result = conditions[0].copy()
        for cond in conditions[1:]:
            result = result | cond
        return result
