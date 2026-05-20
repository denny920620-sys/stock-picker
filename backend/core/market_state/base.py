"""市场状态基类模块"""
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, List
from enum import Enum
from dataclasses import dataclass
from datetime import datetime


class MarketRegime(Enum):
    """市场状态（牛熊）"""
    BULL = "牛市"
    BEAR = "熊市"
    NEUTRAL = "震荡市"


class MarketTrend(Enum):
    """趋势状态"""
    UP_TREND = "上升趋势"
    DOWN_TREND = "下降趋势"
    SIDEWAYS = "震荡"
    STRONG_UP = "强势上升"
    STRONG_DOWN = "强势下降"


class VolatilityRegime(Enum):
    """波动率状态"""
    HIGH_VOLATILITY = "高波动"
    MEDIUM_VOLATILITY = "中波动"
    LOW_VOLATILITY = "低波动"


@dataclass
class MarketState:
    """市场状态数据类"""
    date: datetime
    regime: MarketRegime  # 牛熊
    trend: MarketTrend  # 趋势
    volatility: VolatilityRegime  # 波动率
    trend_strength: float  # 趋势强度（0-1）
    regime_confidence: float  # 牛熊置信度（0-1）
    volatility_level: float  # 波动率水平（标准化）
    position_in_range: float  # 价格在近期区间的位置（0-1）
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'date': self.date,
            'regime': self.regime.value,
            'trend': self.trend.value,
            'volatility': self.volatility.value,
            'trend_strength': self.trend_strength,
            'regime_confidence': self.regime_confidence,
            'volatility_level': self.volatility_level,
            'position_in_range': self.position_in_range,
            'metadata': self.metadata
        }


class BaseStateDetector:
    """状态检测器基类"""

    def __init__(self, name: str):
        self.name = name

    def detect(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        检测状态，返回带状态列的DataFrame

        Args:
            data: 包含OHLCV的数据

        Returns:
            添加了状态列的DataFrame
        """
        raise NotImplementedError

    def detect_single(self, data: pd.DataFrame) -> Optional[Any]:
        """
        检测最新一个时点的状态

        Args:
            data: 包含OHLCV的数据

        Returns:
            状态值
        """
        if len(data) == 0:
            return None
        result_df = self.detect(data)
        if len(result_df) > 0:
            return result_df.iloc[-1]
        return None
