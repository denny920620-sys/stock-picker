"""趋势识别器模块"""
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
from .base import BaseStateDetector, MarketTrend


class TrendDetector(BaseStateDetector):
    """
    趋势识别器

    使用以下指标判断趋势：
    - ADX：趋势强度
    - MA斜率：短期/长期均线斜率
    - 高低点序列：价格创新高/新低
    - MACD：趋势方向确认
    """

    def __init__(self,
                 adx_period: int = 14,
                 adx_threshold_strong: float = 25.0,
                 adx_threshold_weak: float = 15.0,
                 ma_short_period: int = 20,
                 ma_long_period: int = 60,
                 swing_period: int = 20):
        """
        初始化趋势识别器

        Args:
            adx_period: ADX周期
            adx_threshold_strong: 强趋势阈值
            adx_threshold_weak: 弱趋势阈值
            ma_short_period: 短期均线周期
            ma_long_period: 长期均线周期
            swing_period: 高低点判断周期
        """
        super().__init__("TrendDetector")
        self.adx_period = adx_period
        self.adx_threshold_strong = adx_threshold_strong
        self.adx_threshold_weak = adx_threshold_weak
        self.ma_short_period = ma_short_period
        self.ma_long_period = ma_long_period
        self.swing_period = swing_period

    def _calculate_ma(self, data: pd.DataFrame, period: int, column: str = '收盘价') -> pd.Series:
        """计算移动平均"""
        return data[column].rolling(window=period).mean()

    def _calculate_ma_slope(self, ma_series: pd.Series, lookback: int = 5) -> pd.Series:
        """计算均线斜率（标准化）"""
        # 计算线性回归斜率
        slopes = pd.Series(index=ma_series.index, dtype=float)

        for i in range(lookback, len(ma_series)):
            window = ma_series.iloc[i-lookback:i+1]
            if len(window.dropna()) < lookback // 2:
                slopes.iloc[i] = np.nan
                continue

            # 标准化价格
            norm_window = (window - window.mean()) / window.std() if window.std() > 0 else window
            x = np.arange(len(norm_window))
            y = norm_window.values

            # 计算斜率
            slope = np.polyfit(x, y, 1)[0]
            slopes.iloc[i] = slope

        return slopes

    def _calculate_adx(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算ADX指标"""
        df = data.copy()

        # 计算真实波幅 TR
        high = df['最高价']
        low = df['最低价']
        close = df['收盘价']

        prev_close = close.shift(1)
        tr1 = high - low
        tr2 = abs(high - prev_close)
        tr3 = abs(low - prev_close)
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        # 计算 +DM 和 -DM
        up_move = high - high.shift(1)
        down_move = low.shift(1) - low

        plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0)
        minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0)

        # 平滑
        tr_smooth = tr.rolling(window=self.adx_period).mean()
        plus_dm_smooth = pd.Series(plus_dm, index=df.index).rolling(window=self.adx_period).mean()
        minus_dm_smooth = pd.Series(minus_dm, index=df.index).rolling(window=self.adx_period).mean()

        # 计算 +DI 和 -DI
        plus_di = 100 * (plus_dm_smooth / tr_smooth)
        minus_di = 100 * (minus_dm_smooth / tr_smooth)

        # 计算 DX 和 ADX
        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
        adx = dx.rolling(window=self.adx_period).mean()

        return pd.DataFrame({
            'ADX': adx,
            '+DI': plus_di,
            '-DI': minus_di,
            'DX': dx
        }, index=df.index)

    def _detect_swing_highs_lows(self, data: pd.DataFrame) -> pd.DataFrame:
        """检测高低点"""
        df = data.copy()
        close = df['收盘价']

        # 创新高/新低
        swing_high = close.rolling(window=self.swing_period).max()
        swing_low = close.rolling(window=self.swing_period).min()

        new_high = (close == swing_high)
        new_low = (close == swing_low)

        return pd.DataFrame({
            '近期最高': swing_high,
            '近期最低': swing_low,
            '创新高': new_high,
            '创新低': new_low
        }, index=df.index)

    def detect(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        检测趋势状态

        Args:
            data: 包含OHLCV的数据

        Returns:
            添加了趋势状态的DataFrame
        """
        df = data.copy()

        # 计算均线
        ma_short = self._calculate_ma(df, self.ma_short_period)
        ma_long = self._calculate_ma(df, self.ma_long_period)
        df[f'MA{self.ma_short_period}'] = ma_short
        df[f'MA{self.ma_long_period}'] = ma_long

        # 计算均线斜率
        ma_short_slope = self._calculate_ma_slope(ma_short)
        ma_long_slope = self._calculate_ma_slope(ma_long)
        df['短期均线斜率'] = ma_short_slope
        df['长期均线斜率'] = ma_long_slope

        # 计算ADX
        adx_df = self._calculate_adx(df)
        df = pd.concat([df, adx_df], axis=1)

        # 检测高低点
        swing_df = self._detect_swing_highs_lows(df)
        df = pd.concat([df, swing_df], axis=1)

        # 判断趋势
        trends = []
        trend_strengths = []

        for i in range(len(df)):
            row = df.iloc[i]

            # 趋势方向判断
            ma_up = (row[f'MA{self.ma_short_period}'] > row[f'MA{self.ma_long_period}'])
            ma_slope_up = (row['短期均线斜率'] > 0 and row['长期均线斜率'] > 0)
            ma_down = (row[f'MA{self.ma_short_period}'] < row[f'MA{self.ma_long_period}'])
            ma_slope_down = (row['短期均线斜率'] < 0 and row['长期均线斜率'] < 0)

            di_up = row['+DI'] > row['-DI']
            di_down = row['+DI'] < row['-DI']

            # 综合判断方向
            up_votes = sum([ma_up, ma_slope_up, di_up])
            down_votes = sum([ma_down, ma_slope_down, di_down])

            # 趋势强度
            adx = row['ADX'] if pd.notna(row['ADX']) else 0
            strength = min(1.0, adx / 50.0)  # 标准化到0-1

            # 确定趋势状态
            if up_votes > down_votes:
                if adx > self.adx_threshold_strong:
                    trend = MarketTrend.STRONG_UP
                elif adx > self.adx_threshold_weak:
                    trend = MarketTrend.UP_TREND
                else:
                    trend = MarketTrend.UP_TREND if up_votes >= 2 else MarketTrend.SIDEWAYS
            elif down_votes > up_votes:
                if adx > self.adx_threshold_strong:
                    trend = MarketTrend.STRONG_DOWN
                elif adx > self.adx_threshold_weak:
                    trend = MarketTrend.DOWN_TREND
                else:
                    trend = MarketTrend.DOWN_TREND if down_votes >= 2 else MarketTrend.SIDEWAYS
            else:
                trend = MarketTrend.SIDEWAYS

            trends.append(trend)
            trend_strengths.append(strength)

        df['趋势状态'] = trends
        df['趋势强度'] = trend_strengths

        return df

    def get_trend_summary(self, data: pd.DataFrame) -> Dict[str, Any]:
        """获取趋势摘要"""
        result_df = self.detect(data)
        if len(result_df) == 0:
            return {}

        latest = result_df.iloc[-1]

        # 统计最近趋势分布
        recent_trends = result_df['趋势状态'].tail(20).value_counts()

        return {
            '当前趋势': latest['趋势状态'].value,
            '趋势强度': latest['趋势强度'],
            'ADX': latest['ADX'],
            '+DI': latest['+DI'],
            '-DI': latest['-DI'],
            '近期趋势分布': {k.value: v for k, v in recent_trends.items()}
        }
