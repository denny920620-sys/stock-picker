"""基础K线形态识别模块 - 锤子线、上吊线、晨星、暮星等"""
import pandas as pd
import numpy as np
from .base import BasePattern, calculate_candle_properties


class HammerPattern(BasePattern):
    """锤子线/上吊线形态识别器"""

    def __init__(self,
                 body_to_total_ratio: float = 0.3,
                 lower_shadow_to_body_ratio: float = 2.0,
                 upper_shadow_ratio: float = 0.1):
        """
        初始化锤子线识别器

        Args:
            body_to_total_ratio: 实体占K线总长度的最大比例
            lower_shadow_to_body_ratio: 下影线与实体的最小比例
            upper_shadow_ratio: 上影线占总长度的最大比例
        """
        params = {
            'body_to_total_ratio': body_to_total_ratio,
            'lower_shadow_to_body_ratio': lower_shadow_to_body_ratio,
            'upper_shadow_ratio': upper_shadow_ratio
        }
        super().__init__('Hammer', params)

    def recognize(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        识别锤子线和上吊线形态

        Args:
            data: 包含OHLC数据的DataFrame

        Returns:
            添加了形态识别结果的DataFrame
        """
        df = data.copy()
        df = calculate_candle_properties(df)

        params = self.params

        # 计算K线总长度
        df['K线总长度'] = df['最高价'] - df['最低价']

        # 初始化结果列
        df['锤子线'] = False
        df['上吊线'] = False

        for i in range(len(df)):
            row = df.iloc[i]

            # 避免除零
            if row['K线总长度'] <= 0 or row['实体大小'] <= 0:
                continue

            # 检查实体比例
            body_ratio = row['实体大小'] / row['K线总长度']
            if body_ratio > params['body_to_total_ratio']:
                continue

            # 检查下影线比例
            lower_shadow_ratio = row['下影线'] / (row['实体大小'] + 1e-6)
            if lower_shadow_ratio < params['lower_shadow_to_body_ratio']:
                continue

            # 检查上影线很短
            upper_shadow_ratio = row['上影线'] / row['K线总长度']
            if upper_shadow_ratio > params['upper_shadow_ratio']:
                continue

            # 实体应该在K线上部
            body_mid = (row['开盘价'] + row['收盘价']) / 2
            range_mid = row['最低价'] + row['K线总长度'] * 0.5
            if body_mid < range_mid:
                continue

            # 符合形态基本条件，区分锤子线和上吊线看位置（需要趋势判断）
            # 这里简化标记，两者形态相同，区别在于出现的位置
            df.loc[df.index[i], '锤子线'] = True
            df.loc[df.index[i], '上吊线'] = True

        return df

    def get_required_columns(self) -> list:
        return ['开盘价', '最高价', '最低价', '收盘价']


class MorningStarPattern(BasePattern):
    """晨星形态识别器"""

    def __init__(self,
                 gap_ratio: float = 0.01,
                 middle_body_ratio: float = 0.5):
        """
        初始化晨星识别器

        Args:
            gap_ratio: 缺口最小比例
            middle_body_ratio: 中间K线实体最大比例
        """
        params = {
            'gap_ratio': gap_ratio,
            'middle_body_ratio': middle_body_ratio
        }
        super().__init__('MorningStar', params)

    def recognize(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        识别晨星形态（3根K线）

        Args:
            data: 包含OHLC数据的DataFrame

        Returns:
            添加了形态识别结果的DataFrame
        """
        df = data.copy()
        df = calculate_candle_properties(df)

        params = self.params

        # 初始化结果列
        df['晨星'] = False

        # 需要至少3根K线
        for i in range(2, len(df)):
            day1 = df.iloc[i-2]
            day2 = df.iloc[i-1]
            day3 = df.iloc[i]

            # 第1根：长阴线
            if day1['K线方向'] != -1:
                continue

            # 第3根：阳线
            if day3['K线方向'] != 1:
                continue

            # 检查向下跳空
            gap1 = day1['最低价'] - day2['最高价']
            if gap1 < day1['收盘价'] * params['gap_ratio']:
                continue

            # 检查向上跳空
            gap2 = day3['最低价'] - day2['最高价']
            if gap2 < day2['收盘价'] * params['gap_ratio'] * 0.5:
                # 可以接受小缺口
                pass

            # 中间K线实体小（十字星或小实体）
            day2_total = day2['最高价'] - day2['最低价']
            if day2_total > 0:
                middle_body_ratio = day2['实体大小'] / day2_total
                if middle_body_ratio > params['middle_body_ratio']:
                    continue

            # 第3根阳线实体深入第1根阴线实体
            day1_close = day1['收盘价']
            day1_open = day1['开盘价']
            day3_mid = (day3['开盘价'] + day3['收盘价']) / 2
            if day3_mid < (day1_close + day1_open) / 2:
                continue

            # 符合晨星形态
            df.loc[df.index[i], '晨星'] = True

        return df

    def get_required_columns(self) -> list:
        return ['开盘价', '最高价', '最低价', '收盘价']


class EveningStarPattern(BasePattern):
    """暮星形态识别器"""

    def __init__(self,
                 gap_ratio: float = 0.01,
                 middle_body_ratio: float = 0.5):
        """
        初始化暮星识别器

        Args:
            gap_ratio: 缺口最小比例
            middle_body_ratio: 中间K线实体最大比例
        """
        params = {
            'gap_ratio': gap_ratio,
            'middle_body_ratio': middle_body_ratio
        }
        super().__init__('EveningStar', params)

    def recognize(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        识别暮星形态（3根K线）

        Args:
            data: 包含OHLC数据的DataFrame

        Returns:
            添加了形态识别结果的DataFrame
        """
        df = data.copy()
        df = calculate_candle_properties(df)

        params = self.params

        # 初始化结果列
        df['暮星'] = False

        # 需要至少3根K线
        for i in range(2, len(df)):
            day1 = df.iloc[i-2]
            day2 = df.iloc[i-1]
            day3 = df.iloc[i]

            # 第1根：长阳线
            if day1['K线方向'] != 1:
                continue

            # 第3根：阴线
            if day3['K线方向'] != -1:
                continue

            # 检查向上跳空
            gap1 = day2['最低价'] - day1['最高价']
            if gap1 < day1['收盘价'] * params['gap_ratio']:
                continue

            # 中间K线实体小
            day2_total = day2['最高价'] - day2['最低价']
            if day2_total > 0:
                middle_body_ratio = day2['实体大小'] / day2_total
                if middle_body_ratio > params['middle_body_ratio']:
                    continue

            # 第3根阴线实体深入第1根阳线实体
            day1_close = day1['收盘价']
            day1_open = day1['开盘价']
            day3_mid = (day3['开盘价'] + day3['收盘价']) / 2
            if day3_mid > (day1_close + day1_open) / 2:
                continue

            # 符合暮星形态
            df.loc[df.index[i], '暮星'] = True

        return df

    def get_required_columns(self) -> list:
        return ['开盘价', '最高价', '最低价', '收盘价']


class DojiPattern(BasePattern):
    """十字星形态识别器"""

    def __init__(self,
                 body_to_total_ratio: float = 0.1,
                 min_wick_length: float = 0.005):
        """
        初始化十字星识别器

        Args:
            body_to_total_ratio: 实体占K线总长度的最大比例
            min_wick_length: 影线最小长度（相对于收盘价）
        """
        params = {
            'body_to_total_ratio': body_to_total_ratio,
            'min_wick_length': min_wick_length
        }
        super().__init__('Doji', params)

    def recognize(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        识别十字星形态

        Args:
            data: 包含OHLC数据的DataFrame

        Returns:
            添加了形态识别结果的DataFrame
        """
        df = data.copy()
        df = calculate_candle_properties(df)

        params = self.params

        # 初始化结果列
        df['十字星'] = False

        for i in range(len(df)):
            row = df.iloc[i]

            total_range = row['最高价'] - row['最低价']
            if total_range <= 0:
                continue

            # 检查实体比例
            body_ratio = row['实体大小'] / total_range
            if body_ratio > params['body_to_total_ratio']:
                continue

            # 检查上下影线都有一定长度
            min_wick = row['收盘价'] * params['min_wick_length']
            if row['上影线'] < min_wick or row['下影线'] < min_wick:
                continue

            df.loc[df.index[i], '十字星'] = True

        return df

    def get_required_columns(self) -> list:
        return ['开盘价', '最高价', '最低价', '收盘价']


# 便捷函数
def recognize_hammer(data: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """识别锤子线"""
    pattern = HammerPattern(**kwargs)
    return pattern.recognize(data)


def recognize_morning_star(data: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """识别晨星"""
    pattern = MorningStarPattern(**kwargs)
    return pattern.recognize(data)


def recognize_evening_star(data: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """识别暮星"""
    pattern = EveningStarPattern(**kwargs)
    return pattern.recognize(data)


def recognize_doji(data: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """识别十字星"""
    pattern = DojiPattern(**kwargs)
    return pattern.recognize(data)
