"""孕线形态识别模块"""
import pandas as pd
import numpy as np
from .base import BasePattern, calculate_candle_properties


class EngulfingPattern(BasePattern):
    """孕线形态识别器"""

    def __init__(self, body_ratio_threshold: float = 0.5,
                 validate_shadows: bool = True,
                 lookback: int = 1):
        """
        初始化孕线识别器

        Args:
            body_ratio_threshold: 后一根K线实体相对于前一根的最小比例
            validate_shadows: 是否验证影线条件
            lookback: 回看周期，孕线需要lookback+1根K线
        """
        params = {
            'body_ratio_threshold': body_ratio_threshold,
            'validate_shadows': validate_shadows,
            'lookback': lookback
        }
        super().__init__('Engulfing', params)

    def recognize(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        识别孕线形态

        Args:
            data: 包含OHLC数据的DataFrame

        Returns:
            添加了形态识别结果的DataFrame
        """
        df = data.copy()

        # 计算K线属性
        df = calculate_candle_properties(df)

        body_ratio_threshold = self.params['body_ratio_threshold']
        validate_shadows = self.params['validate_shadows']

        # 初始化结果列
        df['孕线'] = False
        df['看涨孕线'] = False
        df['看跌孕线'] = False

        # 从第2根K线开始识别（需要前一根）
        for i in range(1, len(df)):
            current = df.iloc[i]
            prev = df.iloc[i-1]

            # 基本孕线条件：
            # 1. 当前K线实体完全包含在前一根K线实体内
            prev_high = max(prev['开盘价'], prev['收盘价'])
            prev_low = min(prev['开盘价'], prev['收盘价'])
            curr_high = max(current['开盘价'], current['收盘价'])
            curr_low = min(current['开盘价'], current['收盘价'])

            is_engulfing = (
                curr_high <= prev_high and
                curr_low >= prev_low and
                current['实体大小'] < prev['实体大小'] * (1 + 1e-6)
            )

            # 实体比例验证
            if is_engulfing and body_ratio_threshold > 0:
                body_ratio = current['实体大小'] / (prev['实体大小'] + 1e-6)
                is_engulfing = body_ratio >= body_ratio_threshold

            # 影线验证（可选）
            if is_engulfing and validate_shadows:
                # 当前K线的最高价 <= 前一根的最高价
                # 当前K线的最低价 >= 前一根的最低价
                is_engulfing = (
                    current['最高价'] <= prev['最高价'] and
                    current['最低价'] >= prev['最低价']
                )

            if is_engulfing:
                df.loc[df.index[i], '孕线'] = True

                # 判断看涨/看跌孕线
                # 看涨孕线：前阴后阳
                if prev['K线方向'] == -1 and current['K线方向'] == 1:
                    df.loc[df.index[i], '看涨孕线'] = True
                # 看跌孕线：前阳后阴
                elif prev['K线方向'] == 1 and current['K线方向'] == -1:
                    df.loc[df.index[i], '看跌孕线'] = True

        # 计算形态强度
        df['孕线强度'] = np.where(
            df['孕线'],
            df['实体大小'] / (df['实体大小'].shift(1) + 1e-6),
            np.nan
        )

        return df

    def get_required_columns(self) -> list:
        return ['开盘价', '最高价', '最低价', '收盘价']


class HaramiPattern(BasePattern):
    """
    Harami形态（同孕线，西方说法）
    与孕线相同，提供别名
    """

    def __init__(self, body_ratio_threshold: float = 0.5,
                 validate_shadows: bool = True):
        """
        初始化Harami识别器

        Args:
            body_ratio_threshold: 实体比例阈值
            validate_shadows: 是否验证影线
        """
        params = {
            'body_ratio_threshold': body_ratio_threshold,
            'validate_shadows': validate_shadows
        }
        super().__init__('Harami', params)

    def recognize(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        识别Harami形态（同孕线）

        Args:
            data: K线数据

        Returns:
            识别结果
        """
        # 复用孕线识别逻辑
        engulfing = EngulfingPattern(
            self.params['body_ratio_threshold'],
            self.params['validate_shadows']
        )
        df = engulfing.recognize(data)

        # 重命名列
        df = df.rename(columns={
            '孕线': 'Harami',
            '看涨孕线': '看涨Harami',
            '看跌孕线': '看跌Harami',
            '孕线强度': 'Harami强度'
        })

        return df


# 便捷函数
def recognize_engulfing(data: pd.DataFrame,
                       body_ratio_threshold: float = 0.5,
                       validate_shadows: bool = True) -> pd.DataFrame:
    """
    便捷函数：识别孕线形态

    Args:
        data: K线数据
        body_ratio_threshold: 实体比例阈值
        validate_shadows: 是否验证影线

    Returns:
        DataFrame
    """
    pattern = EngulfingPattern(body_ratio_threshold, validate_shadows)
    return pattern.recognize(data)


def recognize_harami(data: pd.DataFrame,
                    body_ratio_threshold: float = 0.5,
                    validate_shadows: bool = True) -> pd.DataFrame:
    """
    便捷函数：识别Harami形态

    Args:
        data: K线数据
        body_ratio_threshold: 实体比例阈值
        validate_shadows: 是否验证影线

    Returns:
        DataFrame
    """
    pattern = HaramiPattern(body_ratio_threshold, validate_shadows)
    return pattern.recognize(data)


def find_engulfing_signals(data: pd.DataFrame,
                          body_ratio_threshold: float = 0.5,
                          validate_shadows: bool = True) -> pd.DataFrame:
    """
    找出孕线信号日期

    Args:
        data: K线数据
        body_ratio_threshold: 实体比例阈值
        validate_shadows: 是否验证影线

    Returns:
        只包含信号行的DataFrame
    """
    df = recognize_engulfing(data, body_ratio_threshold, validate_shadows)
    signal_df = df[df['孕线']].copy()
    return signal_df
