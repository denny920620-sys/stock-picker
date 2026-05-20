"""OBV能量潮指标模块"""
import pandas as pd
from .base import BaseIndicator


class OBVIndicator(BaseIndicator):
    """OBV能量潮指标"""

    def __init__(self, close_col: str = '收盘价', volume_col: str = '成交量',
                 ma_period: int = 10):
        """
        初始化OBV指标

        Args:
            close_col: 收盘价列名
            volume_col: 成交量列名
            ma_period: OBV均线周期
        """
        params = {
            'close_col': close_col,
            'volume_col': volume_col,
            'ma_period': ma_period
        }
        super().__init__('OBV', params)

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算OBV指标

        Args:
            data: 包含价格和成交量数据的DataFrame

        Returns:
            添加了OBV指标列的DataFrame
        """
        df = data.copy()
        close_col = self.params['close_col']
        volume_col = self.params['volume_col']
        ma_period = self.params['ma_period']

        for col in [close_col, volume_col]:
            if col not in df.columns:
                raise ValueError(f"数据中缺少 '{col}' 列")

        # 计算价格变化方向
        price_change = df[close_col].diff()

        # 计算 OBV
        obv = pd.Series(index=df.index, dtype='float64')
        obv.iloc[0] = 0  # 初始值

        for i in range(1, len(df)):
            if price_change.iloc[i] > 0:
                obv.iloc[i] = obv.iloc[i-1] + df[volume_col].iloc[i]
            elif price_change.iloc[i] < 0:
                obv.iloc[i] = obv.iloc[i-1] - df[volume_col].iloc[i]
            else:
                obv.iloc[i] = obv.iloc[i-1]

        df['OBV'] = obv

        # 计算OBV均线
        df['OBV_MA'] = df['OBV'].rolling(window=ma_period).mean()

        # OBV变化信号
        df['OBV上升'] = df['OBV'] > df['OBV'].shift(1)
        df['OBV下降'] = df['OBV'] < df['OBV'].shift(1)

        # OBV与均线关系
        df['OBV上穿均线'] = ((df['OBV'] > df['OBV_MA']) &
                            (df['OBV'].shift(1) <= df['OBV_MA'].shift(1)))
        df['OBV下穿均线'] = ((df['OBV'] < df['OBV_MA']) &
                            (df['OBV'].shift(1) >= df['OBV_MA'].shift(1)))

        # 量价背离信号（简化版）
        df['价格创高OBV未创高'] = ((df[close_col] > df[close_col].rolling(20).max().shift(1)) &
                                  (df['OBV'] <= df['OBV'].rolling(20).max().shift(1)))
        df['价格创低OBV未创低'] = ((df[close_col] < df[close_col].rolling(20).min().shift(1)) &
                                  (df['OBV'] >= df['OBV'].rolling(20).min().shift(1)))

        return df

    def get_required_columns(self) -> list:
        return [self.params['close_col'], self.params['volume_col']]


# 便捷函数
def calculate_obv(data: pd.DataFrame, close_col: str = '收盘价',
                  volume_col: str = '成交量', ma_period: int = 10) -> pd.DataFrame:
    """
    便捷函数：计算OBV指标

    Args:
        data: 价格和成交量数据
        close_col: 收盘价列名
        volume_col: 成交量列名
        ma_period: OBV均线周期

    Returns:
        包含OBV指标的DataFrame
    """
    obv = OBVIndicator(close_col, volume_col, ma_period)
    return obv.calculate(data)

