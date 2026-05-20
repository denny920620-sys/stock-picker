"""牛熊识别器模块"""
import pandas as pd
import numpy as np
from typing import Dict, Any
from .base import BaseStateDetector, MarketRegime


class RegimeDetector(BaseStateDetector):
    """
    牛熊识别器

    使用以下指标判断牛熊：
    - MA200：长期趋势判断
    - 52周高低点：相对位置
    - 价格相对位置：在近期区间的位置
    - 动量指标：ROC
    """

    def __init__(self,
                 ma_long_period: int = 200,
                 ma_medium_period: int = 120,
                 lookback_period: int = 252,  # 约一年交易日
                 position_period: int = 60,
                 roc_period: int = 20):
        """
        初始化牛熊识别器

        Args:
            ma_long_period: 长期均线周期
            ma_medium_period: 中期均线周期
            lookback_period: 回望周期（判断52周高低点）
            position_period: 相对位置计算周期
            roc_period: ROC周期
        """
        super().__init__("RegimeDetector")
        self.ma_long_period = ma_long_period
        self.ma_medium_period = ma_medium_period
        self.lookback_period = lookback_period
        self.position_period = position_period
        self.roc_period = roc_period

    def _calculate_ma(self, data: pd.DataFrame, period: int, column: str = '收盘价') -> pd.Series:
        """计算移动平均"""
        return data[column].rolling(window=period).mean()

    def _calculate_roc(self, data: pd.DataFrame, period: int, column: str = '收盘价') -> pd.Series:
        """计算变动率指标"""
        return (data[column] - data[column].shift(period)) / data[column].shift(period) * 100

    def _calculate_position_in_range(self, data: pd.DataFrame, period: int, column: str = '收盘价') -> pd.Series:
        """计算价格在近期区间的位置（0-1）"""
        rolling_high = data[column].rolling(window=period).max()
        rolling_low = data[column].rolling(window=period).min()

        position = (data[column] - rolling_low) / (rolling_high - rolling_low)
        # 处理除零情况
        position = position.fillna(0.5)
        return position

    def detect(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        检测牛熊状态

        Args:
            data: 包含OHLCV的数据

        Returns:
            添加了牛熊状态的DataFrame
        """
        df = data.copy()

        # 计算均线
        ma_long = self._calculate_ma(df, self.ma_long_period)
        ma_medium = self._calculate_ma(df, self.ma_medium_period)
        df[f'MA{self.ma_long_period}'] = ma_long
        df[f'MA{self.ma_medium_period}'] = ma_medium

        # 计算52周高低点
        df['52周最高'] = df['收盘价'].rolling(window=self.lookback_period, min_periods=20).max()
        df['52周最低'] = df['收盘价'].rolling(window=self.lookback_period, min_periods=20).min()

        # 计算相对位置
        df['价格位置'] = self._calculate_position_in_range(df, self.position_period)

        # 计算ROC
        df['ROC'] = self._calculate_roc(df, self.roc_period)

        # 判断牛熊
        regimes = []
        confidences = []

        for i in range(len(df)):
            row = df.iloc[i]

            if pd.isna(row[f'MA{self.ma_long_period}']):
                regimes.append(MarketRegime.NEUTRAL)
                confidences.append(0.5)
                continue

            close = row['收盘价']
            ma_long = row[f'MA{self.ma_long_period}']
            ma_medium = row[f'MA{self.ma_medium_period}']

            # 投票机制
            bull_votes = 0
            bear_votes = 0
            total_votes = 5

            # 1. 价格相对于长期均线
            if close > ma_long * 1.03:  # 超过3%
                bull_votes += 1
            elif close < ma_long * 0.97:
                bear_votes += 1

            # 2. 价格相对于中期均线
            if close > ma_medium * 1.02:
                bull_votes += 1
            elif close < ma_medium * 0.98:
                bear_votes += 1

            # 3. 价格位置
            if row['价格位置'] > 0.7:
                bull_votes += 1
            elif row['价格位置'] < 0.3:
                bear_votes += 1

            # 4. ROC
            if row['ROC'] > 5:
                bull_votes += 1
            elif row['ROC'] < -5:
                bear_votes += 1

            # 5. 均线排列
            if pd.notna(ma_medium) and ma_medium > ma_long:
                bull_votes += 1
            elif pd.notna(ma_medium) and ma_medium < ma_long:
                bear_votes += 1

            # 确定状态
            if bull_votes >= 3:
                regime = MarketRegime.BULL
                confidence = bull_votes / total_votes
            elif bear_votes >= 3:
                regime = MarketRegime.BEAR
                confidence = bear_votes / total_votes
            else:
                regime = MarketRegime.NEUTRAL
                confidence = 1.0 - (abs(bull_votes - bear_votes) / total_votes)

            regimes.append(regime)
            confidences.append(confidence)

        df['牛熊状态'] = regimes
        df['牛熊置信度'] = confidences

        return df

    def get_regime_summary(self, data: pd.DataFrame) -> Dict[str, Any]:
        """获取牛熊状态摘要"""
        result_df = self.detect(data)
        if len(result_df) == 0:
            return {}

        latest = result_df.iloc[-1]

        # 统计最近状态分布
        recent_regimes = result_df['牛熊状态'].tail(60).value_counts()

        return {
            '当前状态': latest['牛熊状态'].value,
            '置信度': latest['牛熊置信度'],
            '价格位置': latest['价格位置'],
            'ROC': latest['ROC'],
            '相对长期均线': (latest['收盘价'] / latest[f'MA{self.ma_long_period}'] - 1) * 100 if pd.notna(latest[f'MA{self.ma_long_period}']) else None,
            '近期状态分布': {k.value: v for k, v in recent_regimes.items()}
        }
