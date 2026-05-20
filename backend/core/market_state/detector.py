"""综合市场状态检测器模块"""
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, List
from datetime import datetime

from .base import (
    MarketRegime, MarketTrend, VolatilityRegime, MarketState, BaseStateDetector
)
from .trend import TrendDetector
from .regime import RegimeDetector
from .volatility import VolatilityDetector


class MarketStateDetector:
    """
    综合市场状态检测器

    整合趋势识别、牛熊识别、波动率识别，
    提供统一的市场状态分析接口
    """

    def __init__(self,
                 trend_detector: Optional[TrendDetector] = None,
                 regime_detector: Optional[RegimeDetector] = None,
                 volatility_detector: Optional[VolatilityDetector] = None):
        """
        初始化综合检测器

        Args:
            trend_detector: 趋势识别器（可选，默认创建）
            regime_detector: 牛熊识别器（可选，默认创建）
            volatility_detector: 波动率识别器（可选，默认创建）
        """
        self.trend_detector = trend_detector or TrendDetector()
        self.regime_detector = regime_detector or RegimeDetector()
        self.volatility_detector = volatility_detector or VolatilityDetector()

    def detect(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        综合检测市场状态

        Args:
            data: 包含OHLCV的数据

        Returns:
            添加了所有市场状态的DataFrame
        """
        df = data.copy()

        # 运行各检测器
        df = self.trend_detector.detect(df)
        df = self.regime_detector.detect(df)
        df = self.volatility_detector.detect(df)

        return df

    def get_current_state(self, data: pd.DataFrame) -> Optional[MarketState]:
        """
        获取当前市场状态

        Args:
            data: 包含OHLCV的数据

        Returns:
            MarketState对象
        """
        if len(data) == 0:
            return None

        # 检测状态
        result_df = self.detect(data)
        latest = result_df.iloc[-1]

        # 计算价格在近期区间的位置
        position_period = 60
        if len(result_df) >= position_period:
            window = result_df['收盘价'].tail(position_period)
            rolling_high = window.max()
            rolling_low = window.min()
            if rolling_high > rolling_low:
                position = (latest['收盘价'] - rolling_low) / (rolling_high - rolling_low)
            else:
                position = 0.5
        else:
            position = 0.5

        # 构建MarketState对象
        state = MarketState(
            date=latest.name if hasattr(latest, 'name') and isinstance(latest.name, datetime)
            else datetime.now(),
            regime=latest['牛熊状态'],
            trend=latest['趋势状态'],
            volatility=latest['波动率状态'],
            trend_strength=latest['趋势强度'],
            regime_confidence=latest['牛熊置信度'],
            volatility_level=latest['波动率水平'],
            position_in_range=position,
            metadata={
                'ADX': latest.get('ADX'),
                '+DI': latest.get('+DI'),
                '-DI': latest.get('-DI'),
                'ROC': latest.get('ROC'),
                '价格位置': latest.get('价格位置'),
                'ATR%': latest.get('ATR%'),
                'BB宽度': latest.get('BB宽度')
            }
        )

        return state

    def get_state_history(self, data: pd.DataFrame) -> List[MarketState]:
        """
        获取历史市场状态序列

        Args:
            data: 包含OHLCV的数据

        Returns:
            MarketState列表
        """
        result_df = self.detect(data)
        states = []

        position_period = 60

        for i in range(len(result_df)):
            row = result_df.iloc[i]

            # 计算价格位置
            if i >= position_period - 1:
                window = result_df['收盘价'].iloc[i - position_period + 1:i + 1]
                rolling_high = window.max()
                rolling_low = window.min()
                if rolling_high > rolling_low:
                    position = (row['收盘价'] - rolling_low) / (rolling_high - rolling_low)
                else:
                    position = 0.5
            else:
                position = 0.5

            state = MarketState(
                date=row.name if hasattr(row, 'name') and isinstance(row.name, datetime)
                else result_df.index[i] if hasattr(result_df, 'index') else datetime.now(),
                regime=row['牛熊状态'],
                trend=row['趋势状态'],
                volatility=row['波动率状态'],
                trend_strength=row['趋势强度'],
                regime_confidence=row['牛熊置信度'],
                volatility_level=row['波动率水平'],
                position_in_range=position
            )
            states.append(state)

        return states

    def get_full_summary(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        获取完整的市场状态摘要

        Args:
            data: 包含OHLCV的数据

        Returns:
            摘要字典
        """
        # 获取各检测器的摘要
        trend_summary = self.trend_detector.get_trend_summary(data)
        regime_summary = self.regime_detector.get_regime_summary(data)
        volatility_summary = self.volatility_detector.get_volatility_summary(data)

        # 获取当前状态
        current_state = self.get_current_state(data)

        # 整合
        summary = {
            '当前状态': current_state.to_dict() if current_state else None,
            '趋势分析': trend_summary,
            '牛熊分析': regime_summary,
            '波动率分析': volatility_summary
        }

        # 添加策略建议
        if current_state:
            summary['策略建议'] = self._generate_strategy_recommendation(current_state)

        return summary

    def _generate_strategy_recommendation(self, state: MarketState) -> Dict[str, Any]:
        """根据市场状态生成策略建议"""
        recommendations = {
            '适合的策略': [],
            '风险提示': [],
            '仓位建议': ''
        }

        # 根据牛熊状态
        if state.regime == MarketRegime.BULL:
            recommendations['适合的策略'].append('趋势跟踪策略')
            recommendations['适合的策略'].append('动量策略')
            recommendations['仓位建议'] = '适度偏高仓位'
        elif state.regime == MarketRegime.BEAR:
            recommendations['适合的策略'].append('防御性策略')
            recommendations['适合的策略'].append('空仓或轻仓')
            recommendations['风险提示'].append('注意下行风险')
            recommendations['仓位建议'] = '偏低仓位'
        else:
            recommendations['适合的策略'].append('震荡策略')
            recommendations['适合的策略'].append('网格交易')
            recommendations['仓位建议'] = '中性仓位'

        # 根据波动率
        if state.volatility == VolatilityRegime.HIGH_VOLATILITY:
            recommendations['风险提示'].append('高波动市场，注意控制仓位')
            recommendations['适合的策略'].append('波动率策略')
        elif state.volatility == VolatilityRegime.LOW_VOLATILITY:
            recommendations['适合的策略'].append('持有策略')

        # 根据趋势
        if state.trend in [MarketTrend.STRONG_UP, MarketTrend.UP_TREND]:
            recommendations['适合的策略'].append('顺势做多')
        elif state.trend in [MarketTrend.STRONG_DOWN, MarketTrend.DOWN_TREND]:
            recommendations['适合的策略'].append('顺势做空或观望')

        # 去重
        recommendations['适合的策略'] = list(set(recommendations['适合的策略']))

        return recommendations


# 便捷函数
def create_market_state_detector() -> MarketStateDetector:
    """创建市场状态检测器"""
    return MarketStateDetector()


def detect_market_state(data: pd.DataFrame) -> Optional[MarketState]:
    """
    便捷函数：检测当前市场状态

    Args:
        data: 包含OHLCV的数据

    Returns:
        MarketState对象
    """
    detector = create_market_state_detector()
    return detector.get_current_state(data)
