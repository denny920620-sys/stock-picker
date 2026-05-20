"""指标管理器模块"""
import pandas as pd
from typing import Dict, List, Optional
from .base import BaseIndicator
from .macd import MACDIndicator
from .ma import MovingAverageIndicator
from .volume import VolumeIndicator, TurnoverIndicator
from .kdj import KDJIndicator
from .rsi import RSIIndicator
from .boll import BollingerBandsIndicator
from .cci import CCIIndicator
from .wr import WilliamsRIndicator
from .dmi import DMIIndicator
from .obv import OBVIndicator
from .sar import SARIndicator


class IndicatorManager:
    """指标管理器 - 方便统一管理和计算多个指标"""

    def __init__(self):
        self.indicators: Dict[str, BaseIndicator] = {}
        self._register_default_indicators()

    def _register_default_indicators(self):
        """注册默认指标"""
        self.indicators['MACD'] = MACDIndicator()
        self.indicators['MA'] = MovingAverageIndicator()
        self.indicators['VOLUME'] = VolumeIndicator()
        self.indicators['TURNOVER'] = TurnoverIndicator()
        self.indicators['KDJ'] = KDJIndicator()
        self.indicators['RSI'] = RSIIndicator()
        self.indicators['BOLL'] = BollingerBandsIndicator()
        self.indicators['CCI'] = CCIIndicator()
        self.indicators['WR'] = WilliamsRIndicator()
        self.indicators['DMI'] = DMIIndicator()
        self.indicators['OBV'] = OBVIndicator()
        self.indicators['SAR'] = SARIndicator()

    def register(self, name: str, indicator: BaseIndicator):
        """
        注册自定义指标

        Args:
            name: 指标名称
            indicator: 指标实例
        """
        self.indicators[name.upper()] = indicator

    def get_indicator(self, name: str) -> Optional[BaseIndicator]:
        """
        获取指标实例

        Args:
            name: 指标名称

        Returns:
            指标实例，如果不存在返回None
        """
        return self.indicators.get(name.upper())

    def get_available_indicators(self) -> List[str]:
        """
        获取所有可用指标名称列表

        Returns:
            指标名称列表
        """
        return list(self.indicators.keys())

    def calculate(self, data: pd.DataFrame, indicator_names: Optional[List[str]] = None) -> pd.DataFrame:
        """
        计算指定指标

        Args:
            data: OHLCV数据
            indicator_names: 要计算的指标名称列表，如果为None则计算所有

        Returns:
            添加了指标列的DataFrame
        """
        df = data.copy()

        if indicator_names is None:
            indicator_names = self.get_available_indicators()

        for name in indicator_names:
            indicator = self.get_indicator(name)
            if indicator:
                try:
                    df = indicator.calculate(df)
                except Exception as e:
                    print(f"计算指标 {name} 时出错: {e}")

        return df

    def calculate_all(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算所有已注册指标

        Args:
            data: OHLCV数据

        Returns:
            添加了所有指标列的DataFrame
        """
        return self.calculate(data, None)


# 便捷函数：创建默认管理器
def create_indicator_manager() -> IndicatorManager:
    """
    创建默认的指标管理器

    Returns:
        IndicatorManager实例
    """
    return IndicatorManager()

