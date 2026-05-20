"""DMI/ADX趋向指标模块"""
import pandas as pd
import numpy as np
from .base import BaseIndicator


class DMIIndicator(BaseIndicator):
    """DMI/ADX趋向指标"""

    def __init__(self, period: int = 14, adx_period: int = 14,
                 high_col: str = '最高价', low_col: string = '最低价',
                 close_col: str = '收盘价'):
        """
        初始化DMI指标

        Args:
            period: DMI周期
            adx_period: ADX周期
            high_col: 最高价列名
            low_col: 最低价列名
            close_col: 收盘价列名
        """
        params = {
            'period': period,
            'adx_period': adx_period,
            'high_col': high_col,
            'low_col': low_col,
            'close_col': close_col
        }
        super().__init__('DMI', params)

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算DMI/ADX指标

        Args:
            data: 包含价格数据的DataFrame

        Returns:
            添加了DMI/ADX指标列的DataFrame
        """
        df = data.copy()
        high_col = self.params['high_col']
        low_col = self.params['low_col']
        close_col = self.params['close_col']

        for col in [high_col, low_col, close_col]:
            if col not in df.columns:
                raise ValueError(f"数据中缺少 '{col}' 列")

        period = self.params['period']
        adx_period = self.params['adx_period']

        # 计算价格变动
        high = df[high_col]
        low = df[low_col]
        close = df[close_col]

        # 计算 +DM 和 -DM
        up_move = high - high.shift(1)
        down_move = low.shift(1) - low

        plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0)
        minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0)

        # 计算真实波幅 TR
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        # 平滑处理
        def smooth_series(series, window):
            result = series.copy()
            first = series.rolling(window=window).sum()
            for i in range(window, len(series)):
                if pd.isna(result.iloc[i-1]):
                    result.iloc[i] = first.iloc[i]
                else:
                    result.iloc[i] = result.iloc[i-1] - result.iloc[i-1]/window + series.iloc[i]
            return result

        tr_smooth = smooth_series(tr, period)
        plus_dm_smooth = smooth_series(pd.Series(plus_dm, index=df.index), period)
        minus_dm_smooth = smooth_series(pd.Series(minus_dm, index=df.index), period)

        # 计算 +DI 和 -DI
        df['PDI'] = 100 * plus_dm_smooth / tr_smooth.replace(0, pd.NA)
        df['MDI'] = 100 * minus_dm_smooth / tr_smooth.replace(0, pd.NA)

        # 计算 DX 和 ADX
        dx = 100 * abs(df['PDI'] - df['MDI']) / (df['PDI'] + df['MDI']).replace(0, pd.NA)
        df['DX'] = dx
        df['ADX'] = dx.rolling(window=adx_period).mean()

        # 信号生成
        df['PDI上穿MDI'] = ((df['PDI'] > df['MDI']) & (df['PDI'].shift(1) <= df['MDI'].shift(1)))
        df['PDI下穿MDI'] = ((df['PDI'] < df['MDI']) & (df['PDI'].shift(1) >= df['MDI'].shift(1)))
        df['ADX趋势上升'] = df['ADX'] > 20
        df['ADX趋势下降'] = df['ADX'] < 20

        return df

    def get_required_columns(self) -> list:
        return [self.params['high_col'], self.params['low_col'],
                self.params['close_col']]


# 便捷函数
def calculate_dmi(data: pd.DataFrame, period: int = 14, adx_period: int = 14,
                   high_col: str = '最高价', low_col: str = '最低价',
                   close_col: str = '收盘价') -> pd.DataFrame:
    """
    便捷函数：计算DMI/ADX指标

    Args:
        data: 价格数据
        period: DMI周期
        adx_period: ADX周期
        high_col: 最高价列名
        low_col: 最低价列名
        close_col: 收盘价列名

    Returns:
        包含DMI/ADX指标的DataFrame
    """
    dmi = DMIIndicator(period, adx_period, high_col, low_col, close_col)
    return dmi.calculate(data)

