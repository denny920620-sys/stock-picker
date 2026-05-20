"""SAR（抛物线转向）指标模块"""
import pandas as pd
import numpy as np
from .base import BaseIndicator


class SARIndicator(BaseIndicator):
    """
    SAR（Stop and Reverse，抛物线转向）指标

    SAR 是一种趋势跟踪指标，用于判断价格趋势的反转。
    """

    def __init__(self, af_start: float = 0.02, af_max: float = 0.2, af_step: float = 0.02):
        """
        初始化 SAR 指标

        Args:
            af_start: 初始加速因子
            af_max: 最大加速因子
            af_step: 加速因子递增步长
        """
        params = {
            'af_start': af_start,
            'af_max': af_max,
            'af_step': af_step
        }
        super().__init__('SAR', params)

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        计算 SAR 指标

        Args:
            data: 包含 OHLC 数据的 DataFrame

        Returns:
            添加了 SAR 指标列的 DataFrame
        """
        df = data.copy()

        af_start = self.params['af_start']
        af_max = self.params['af_max']
        af_step = self.params['af_step']

        # 计算 SAR
        sar_values, trend_values = calculate_sar(
            df,
            af_start=af_start,
            af_max=af_max,
            af_step=af_step
        )

        df['SAR'] = sar_values
        df['SAR趋势'] = trend_values

        # 计算 SAR 信号
        df['SAR买入信号'] = (df['SAR趋势'] == 1) & (df['SAR趋势'].shift(1) == -1)
        df['SAR卖出信号'] = (df['SAR趋势'] == -1) & (df['SAR趋势'].shift(1) == 1)

        return df

    def get_required_columns(self) -> list:
        return ['最高价', '最低价']


def calculate_sar(data: pd.DataFrame,
                  af_start: float = 0.02,
                  af_max: float = 0.2,
                  af_step: float = 0.02) -> tuple:
    """
    计算 SAR（抛物线转向）

    Args:
        data: OHLC 数据
        af_start: 初始加速因子
        af_max: 最大加速因子
        af_step: 加速因子递增步长

    Returns:
        (sar_values, trend_values) 元组
    """
    high = data['最高价'].values
    low = data['最低价'].values
    n = len(data)

    sar = np.zeros(n)
    trend = np.zeros(n, dtype=int)  # 1 表示上升趋势，-1 表示下降趋势
    af = np.zeros(n)
    ep = np.zeros(n)  # Extreme Point（极点）

    # 初始化 - 先根据前几根K线判断初始趋势
    if n < 2:
        return data['收盘价'].copy(), np.zeros(n, dtype=int)

    # 简单的初始趋势判断：比较前两根K线
    if high[1] > high[0] or low[1] > low[0]:
        trend[0] = 1
        trend[1] = 1
        sar[0] = low[0]
        sar[1] = low[0]
        ep[0] = high[0]
        ep[1] = high[1]
    else:
        trend[0] = -1
        trend[1] = -1
        sar[0] = high[0]
        sar[1] = high[0]
        ep[0] = low[0]
        ep[1] = low[1]

    af[0] = af_start
    af[1] = af_start

    # 从第2根开始计算
    for i in range(2, n):
        if trend[i-1] == 1:
            # 上升趋势
            # 计算今日 SAR
            sar[i] = sar[i-1] + af[i-1] * (ep[i-1] - sar[i-1])

            # SAR 不能高于前两日最低价
            sar[i] = min(sar[i], low[i-1], low[i-2])

            # 检查是否反转
            if low[i] < sar[i]:
                # 反转到下降趋势
                trend[i] = -1
                sar[i] = ep[i-1]  # 反转时 SAR 设为前一趋势的极点
                ep[i] = low[i]
                af[i] = af_start
            else:
                # 继续上升趋势
                trend[i] = 1
                # 更新极点
                if high[i] > ep[i-1]:
                    ep[i] = high[i]
                    af[i] = min(af[i-1] + af_step, af_max)
                else:
                    ep[i] = ep[i-1]
                    af[i] = af[i-1]
        else:
            # 下降趋势
            # 计算今日 SAR
            sar[i] = sar[i-1] + af[i-1] * (ep[i-1] - sar[i-1])

            # SAR 不能低于前两日最高价
            sar[i] = max(sar[i], high[i-1], high[i-2])

            # 检查是否反转
            if high[i] > sar[i]:
                # 反转到上升趋势
                trend[i] = 1
                sar[i] = ep[i-1]  # 反转时 SAR 设为前一趋势的极点
                ep[i] = high[i]
                af[i] = af_start
            else:
                # 继续下降趋势
                trend[i] = -1
                # 更新极点
                if low[i] < ep[i-1]:
                    ep[i] = low[i]
                    af[i] = min(af[i-1] + af_step, af_max)
                else:
                    ep[i] = ep[i-1]
                    af[i] = af[i-1]

    return sar, trend
