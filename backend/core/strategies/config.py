"""策略配置模块"""
import json
from pathlib import Path
from typing import Dict, Any, Optional


def load_config(config_path: str = "config/strategy_config.json") -> Dict[str, Any]:
    """
    从JSON文件加载配置

    Args:
        config_path: 配置文件路径

    Returns:
        配置字典
    """
    path = Path(config_path)
    if not path.exists():
        print(f"配置文件不存在: {config_path}，使用默认配置")
        return get_default_config()

    try:
        with open(path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        print(f"配置加载成功: {config_path}")
        return config
    except Exception as e:
        print(f"配置加载失败: {e}")
        return get_default_config()


def get_default_config() -> Dict[str, Any]:
    """
    获取默认配置

    Returns:
        默认配置字典
    """
    return {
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

        # 回测配置
        "backtest": {
            "initial_capital": 100000,
            "position_size": 0.1,
            "stop_loss": 0.05,
            "take_profit": 0.15
        }
    }


def save_config(config: Dict[str, Any], config_path: str = "config/strategy_config.json"):
    """
    保存配置到JSON文件

    Args:
        config: 配置字典
        config_path: 保存路径
    """
    path = Path(config_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    print(f"配置保存成功: {config_path}")


def validate_config(config: Dict[str, Any]) -> bool:
    """
    验证配置有效性

    Args:
        config: 配置字典

    Returns:
        是否有效
    """
    required_keys = [
        "require_bullish_engulfing",
        "body_ratio_threshold",
        "require_macd",
        "require_volume",
        "require_turnover"
    ]

    for key in required_keys:
        if key not in config:
            print(f"配置缺少必要键: {key}")
            return False

    # 验证数值范围
    if config.get("body_ratio_threshold", 0) < 0 or config.get("body_ratio_threshold", 1) > 1:
        print("实体比例阈值应在0-1之间")
        return False

    if config.get("min_turnover", 0) < 0:
        print("最小换手率应大于0")
        return False

    if config.get("max_turnover", 100) < config.get("min_turnover", 0):
        print("最大换手率应大于最小换手率")
        return False

    return True


def config_to_str(config: Dict[str, Any]) -> str:
    """
    配置转换为字符串

    Args:
        config: 配置字典

    Returns:
        配置字符串
    """
    return json.dumps(config, ensure_ascii=False, indent=2)
