"""信号生成器模块"""
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
from .base import BaseStrategy, SignalType, SignalCombiner
# 导入本地模块
try:
    from ..indicators import (
        calculate_macd, calculate_volume_indicators,
        calculate_turnover_indicators, calculate_ma
    )
    from ..patterns import recognize_engulfing
except ImportError:
    # 兼容旧路径
    from indicators import (
        calculate_macd, calculate_volume_indicators,
        calculate_turnover_indicators, calculate_ma
    )
    from patterns import recognize_engulfing


class EngulfingStrategy(BaseStrategy):
    """
    孕线擒牛策略
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化孕线擒牛策略

        Args:
            config: 配置字典，可选
        """
        # 默认配置
        default_config = {
            # 孕线形态条件
            "require_bullish_engulfing": True,
            "body_ratio_threshold": 0.5,
            "validate_shadows": True,

            # MACD条件
            "require_macd": True,
            "macd_golden_cross": True,
            "macd_dif_above_dea": True,

            # 成交量条件
            "require_volume": True,
            "volume_multiplier": 2.0,

            # 换手率条件
            "require_turnover": True,
            "min_turnover": 1.0,
            "max_turnover": 10.0,

            # 均线条件
            "require_ma": False,
            "price_above_ma5": False,
        }

        # 合并配置
        if config:
            default_config.update(config)

        super().__init__("孕线擒牛策略", default_config)

    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        生成交易信号

        Args:
            data: 包含OHLCV数据的DataFrame

        Returns:
            添加了信号列的DataFrame
        """
        df = data.copy()
        config = self.params

        # 1. 计算所有需要的指标
        df = calculate_macd(df)
        df = calculate_volume_indicators(df)
        df = calculate_turnover_indicators(df)
        df = calculate_ma(df)

        # 2. 识别孕线形态
        df = recognize_engulfing(
            df,
            body_ratio_threshold=config["body_ratio_threshold"],
            validate_shadows=config["validate_shadows"]
        )

        # 3. 逐个条件判断
        conditions = []

        # 孕线形态条件
        if config["require_bullish_engulfing"]:
            cond = df["看涨孕线"]
            conditions.append(cond)

        # MACD条件
        if config["require_macd"]:
            if config["macd_golden_cross"]:
                cond = df["MACD金叉"]
                conditions.append(cond)
            if config["macd_dif_above_dea"]:
                cond = df["DIF"] > df["DEA"]
                conditions.append(cond)

        # 成交量条件
        if config["require_volume"]:
            cond = df["成交量"] >= (df["5日均量"] * config["volume_multiplier"])
            conditions.append(cond)

        # 换手率条件
        if config["require_turnover"]:
            cond = (df["换手率"] >= config["min_turnover"]) & \
                   (df["换手率"] <= config["max_turnover"])
            conditions.append(cond)

        # 均线条件
        if config["require_ma"]:
            if config["price_above_ma5"]:
                cond = df["收盘价"] >= df["SMA5"]
                conditions.append(cond)

        # 4. 组合所有条件（AND）
        if conditions:
            df["满足条件数"] = sum(conditions)
            df["买入信号"] = SignalCombiner.combine_and(conditions)
        else:
            df["满足条件数"] = 0
            df["买入信号"] = False

        # 5. 计算综合评分
        df["策略评分"] = self._calculate_score(df)

        # 6. 标记信号类型
        df["信号类型"] = np.where(
            df["买入信号"],
            SignalType.BUY.value,
            SignalType.NO_SIGNAL.value
        )

        return df

    def _calculate_score(self, df: pd.DataFrame) -> pd.Series:
        """
        计算策略综合评分

        Args:
            df: 数据

        Returns:
            评分Series
        """
        score = pd.Series(0.0, index=df.index)

        # 孕线形态权重
        score = np.where(df["孕线"], score + 30, score)
        score = np.where(df["看涨孕线"], score + 20, score)

        # MACD权重
        score = np.where(df["MACD金叉"], score + 20, score)
        score = np.where(df["DIF"] > df["DEA"], score + 10, score)

        # 成交量权重
        if "成交量倍数" in df.columns:
            score = np.where(df["成交量倍数"] >= 2, score + 15, score)
            score = np.where(df["成交量倍数"] >= 3, score + 5, score)

        # 换手率权重
        if "换手率活跃" in df.columns:
            score = np.where(df["换手率活跃"], score + 10, score)

        return score

    def get_required_columns(self) -> list:
        return ['日期', '开盘价', '最高价', '最低价', '收盘价', '成交量', '换手率']


# 便捷函数
def generate_engulfing_signals(data: pd.DataFrame,
                               config: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
    """
    便捷函数：生成孕线擒牛策略信号

    Args:
        data: 数据
        config: 配置字典

    Returns:
        DataFrame
    """
    strategy = EngulfingStrategy(config)
    return strategy.generate_signals(data)


def find_buy_signals(data: pd.DataFrame,
                     config: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
    """
    找出买入信号日期

    Args:
        data: 数据
        config: 配置字典

    Returns:
        只包含买入信号的DataFrame
    """
    df = generate_engulfing_signals(data, config)
    signal_df = df[df["买入信号"]].copy()
    return signal_df


def get_strategy_summary(data: pd.DataFrame,
                         config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    获取策略摘要

    Args:
        data: 数据
        config: 配置字典

    Returns:
        策略摘要字典
    """
    df = generate_engulfing_signals(data, config)

    total = len(df)
    buy_signals = df["买入信号"].sum()
    bullish_engulfings = df["看涨孕线"].sum()
    macd_crosses = df["MACD金叉"].sum()

    avg_score = df.loc[df["买入信号"], "策略评分"].mean() if buy_signals > 0 else 0

    return {
        "总交易天数": total,
        "买入信号数": buy_signals,
        "看涨孕线数": bullish_engulfings,
        "MACD金叉数": macd_crosses,
        "信号占比": buy_signals / total if total > 0 else 0,
        "平均信号评分": avg_score
    }
