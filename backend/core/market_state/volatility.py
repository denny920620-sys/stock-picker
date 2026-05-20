"""波动率识别器模块"""
import pandas as pd
import numpy as np
from typing import Dict, Any
from .base import BaseStateDetector, VolatilityRegime


class VolatilityDetector(BaseStateDetector):
    """
    波动率识别器

    使用以下指标判断波动率：
    - ATR：平均真实波幅
    - 布林带宽度：相对波动率
    - 历史波动率：收益率标准差
    - 日涨跌幅绝对值：短期波动
    """

    def __init__(self,
                 atr_period: int = 14,
                 bollinger_period: int = 20,
                 bollinger_std: float = 2.0,
                 vol_period: int = 20,
                 high_vol_threshold: float = 0.7,
                 low_vol_threshold: float = 0.3):
        """
        初始化波动率识别器

        Args:
            atr_period: ATR周期
            bollinger_period: 布林带周期
            bollinger_std: 布林带标准差倍数
            vol_period: 历史波动率周期
            high_vol_threshold: 高波动率阈值（分位数）
            low_vol_threshold: 低波动率阈值（分位数）
        """
        super().__init__("VolatilityDetector")
        self.atr_period = atr_period
        self.bollinger_period = bollinger_period
        self.bollinger_std = bollinger_std
        self.vol_period = vol_period
        self.high_vol_threshold = high_vol_threshold
        self.low_vol_threshold = low_vol_threshold

        # 历史波动率百分位数（用于标准化）
        self._atr_percentiles = None
        self._bb_width_percentiles = None

    def _calculate_atr(self, data: pd.DataFrame) -> pd.Series:
        """计算ATR"""
        high = data['最高价']
        low = data['最低价']
        close = data['收盘价']

        prev_close = close.shift(1)
        tr1 = high - low
        tr2 = abs(high - prev_close)
        tr3 = abs(low - prev_close)
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        atr = tr.rolling(window=self.atr_period).mean()
        return atr

    def _calculate_bollinger_bands(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算布林带"""
        close = data['收盘价']
        sma = close.rolling(window=self.bollinger_period).mean()
        std = close.rolling(window=self.bollinger_period).std()

        upper = sma + self.bollinger_std * std
        lower = sma - self.bollinger_std * std

        # 布林带宽度（标准化）
        bb_width = (upper - lower) / sma

        return pd.DataFrame({
            'BB中轨': sma,
            'BB上轨': upper,
            'BB下轨': lower,
            'BB宽度': bb_width
        }, index=data.index)

    def _calculate_historical_volatility(self, data: pd.DataFrame) -> pd.Series:
        """计算历史波动率（年化）"""
        returns = data['收盘价'].pct_change()
        vol = returns.rolling(window=self.vol_period).std() * np.sqrt(252) * 100  # 年化百分比
        return vol

    def _calculate_true_range_pct(self, data: pd.DataFrame) -> pd.Series:
        """计算真实波幅百分比"""
        high = data['最高价']
        low = data['最低价']
        close = data['收盘价']

        tr = pd.concat([high - low,
                       abs(high - close.shift(1)),
                       abs(low - close.shift(1))], axis=1).max(axis=1)
        tr_pct = tr / close.shift(1) * 100
        return tr_pct

    def detect(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        检测波动率状态

        Args:
            data: 包含OHLCV的数据

        Returns:
            添加了波动率状态的DataFrame
        """
        df = data.copy()

        # 计算各波动率指标
        df['ATR'] = self._calculate_atr(df)
        df['ATR%'] = df['ATR'] / df['收盘价'] * 100

        bb_df = self._calculate_bollinger_bands(df)
        df = pd.concat([df, bb_df], axis=1)

        df['历史波动率'] = self._calculate_historical_volatility(df)
        df['真实波幅%'] = self._calculate_true_range_pct(df)

        # 使用历史数据计算百分位数（如果是第一次）
        if self._atr_percentiles is None:
            self._calculate_percentiles(df)

        # 判断波动率状态
        vol_regimes = []
        vol_levels = []

        for i in range(len(df)):
            row = df.iloc[i]

            if pd.isna(row['ATR%']) or pd.isna(row['BB宽度']):
                vol_regimes.append(VolatilityRegime.MEDIUM_VOLATILITY)
                vol_levels.append(0.5)
                continue

            # 综合波动率评分（0-1）
            # 使用多个指标的平均
            scores = []

            # ATR相对位置
            if self._atr_percentiles is not None:
                atr_score = self._get_percentile_score(row['ATR%'], self._atr_percentiles)
                scores.append(atr_score)

            # BB宽度相对位置
            if self._bb_width_percentiles is not None:
                bb_score = self._get_percentile_score(row['BB宽度'], self._bb_width_percentiles)
                scores.append(bb_score)

            # 如果没有历史百分位数，使用滚动窗口内的相对位置
            if len(scores) == 0:
                # 使用滚动窗口内的相对位置
                window = min(100, i + 1)
                atr_window = df['ATR%'].iloc[max(0, i - window + 1):i + 1]
                bb_window = df['BB宽度'].iloc[max(0, i - window + 1):i + 1]

                atr_score = (atr_window.rank(pct=True).iloc[-1] if len(atr_window.dropna()) > 10 else 0.5)
                bb_score = (bb_window.rank(pct=True).iloc[-1] if len(bb_window.dropna()) > 10 else 0.5)
                scores = [atr_score, bb_score]

            vol_level = np.mean(scores) if scores else 0.5
            vol_levels.append(vol_level)

            # 确定波动率状态
            if vol_level > self.high_vol_threshold:
                regime = VolatilityRegime.HIGH_VOLATILITY
            elif vol_level < self.low_vol_threshold:
                regime = VolatilityRegime.LOW_VOLATILITY
            else:
                regime = VolatilityRegime.MEDIUM_VOLATILITY

            vol_regimes.append(regime)

        df['波动率状态'] = vol_regimes
        df['波动率水平'] = vol_levels

        return df

    def _calculate_percentiles(self, data: pd.DataFrame):
        """计算历史百分位数"""
        atr_pct = data['ATR%'].dropna()
        bb_width = data['BB宽度'].dropna()

        if len(atr_pct) > 50:
            self._atr_percentiles = np.percentile(atr_pct, [10, 25, 50, 75, 90])

        if len(bb_width) > 50:
            self._bb_width_percentiles = np.percentile(bb_width, [10, 25, 50, 75, 90])

    def _get_percentile_score(self, value: float, percentiles: np.ndarray) -> float:
        """根据百分位数获取评分（0-1）"""
        if percentiles is None:
            return 0.5

        if value < percentiles[0]:
            return 0.1
        elif value < percentiles[1]:
            return 0.25
        elif value < percentiles[2]:
            return 0.5
        elif value < percentiles[3]:
            return 0.75
        elif value < percentiles[4]:
            return 0.9
        else:
            return 1.0

    def get_volatility_summary(self, data: pd.DataFrame) -> Dict[str, Any]:
        """获取波动率摘要"""
        result_df = self.detect(data)
        if len(result_df) == 0:
            return {}

        latest = result_df.iloc[-1]

        # 统计最近状态分布
        recent_vols = result_df['波动率状态'].tail(20).value_counts()

        return {
            '当前状态': latest['波动率状态'].value,
            '波动率水平': latest['波动率水平'],
            'ATR%': latest['ATR%'],
            'BB宽度': latest['BB宽度'],
            '历史波动率': latest['历史波动率'],
            '近期状态分布': {k.value: v for k, v in recent_vols.items()}
        }
