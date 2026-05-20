"""测试新添加的 SAR 指标和 K线形态"""
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.core.data.data_fetcher import login, logout, get_kline_data
from backend.core.indicators import IndicatorManager
from backend.core.patterns import (
    recognize_hammer,
    recognize_morning_star,
    recognize_evening_star,
    recognize_doji,
    recognize_engulfing
)


def get_data_with_chinese_columns(stock_code, days=100):
    """获取数据并转换为中文列名"""
    # 获取原始数据
    df = get_kline_data(stock_code, days=days)
    if df is None or len(df) == 0:
        return None

    # 列名映射
    col_mapping = {
        'date': '日期',
        'open': '开盘价',
        'high': '最高价',
        'low': '最低价',
        'close': '收盘价',
        'volume': '成交量',
        'turn': '换手率'
    }
    df = df.rename(columns=col_mapping).copy()
    return df


def test_sar_indicator():
    """测试 SAR 指标"""
    print("=" * 50)
    print("测试 SAR 指标")
    print("=" * 50)

    try:
        # 登录
        login()

        # 获取一只股票的数据
        df = get_data_with_chinese_columns('sh.600000', days=100)
        if df is None or len(df) == 0:
            print("获取数据失败")
            return

        print(f"获取到 {len(df)} 条数据")

        # 使用指标管理器计算所有指标
        manager = IndicatorManager()
        print(f"可用指标: {manager.get_available_indicators()}")

        df_with_indicators = manager.calculate_all(df)
        print(f"计算后列名: {list(df_with_indicators.columns)}")

        # 检查 SAR 指标是否计算成功
        if 'SAR' in df_with_indicators.columns:
            print("\nSAR 指标计算成功！")
            # 显示最后几天的 SAR 值
            print(df_with_indicators[['收盘价', 'SAR', 'SAR趋势', 'SAR买入信号', 'SAR卖出信号']].tail(10))

            # 统计买入卖出信号
            buy_signals = df_with_indicators['SAR买入信号'].sum()
            sell_signals = df_with_indicators['SAR卖出信号'].sum()
            print(f"\n买入信号数量: {buy_signals}")
            print(f"卖出信号数量: {sell_signals}")
        else:
            print("SAR 指标未计算！")
    finally:
        logout()

    print("\n")


def test_patterns():
    """测试 K线形态识别"""
    print("=" * 50)
    print("测试 K线形态识别")
    print("=" * 50)

    try:
        # 登录
        login()

        # 获取一只股票的数据
        df = get_data_with_chinese_columns('sh.600000', days=200)
        if df is None or len(df) == 0:
            print("获取数据失败")
            return

        # 测试锤子线
        print("\n--- 测试锤子线/上吊线 ---")
        df = recognize_hammer(df)
        if '锤子线' in df.columns:
            hammer_count = df['锤子线'].sum()
            print(f"锤子线/上吊线数量: {hammer_count}")
            if hammer_count > 0:
                print(df[df['锤子线']][['开盘价', '收盘价', '最高价', '最低价']].tail())

        # 测试晨星
        print("\n--- 测试晨星 ---")
        df = recognize_morning_star(df)
        if '晨星' in df.columns:
            morning_count = df['晨星'].sum()
            print(f"晨星形态数量: {morning_count}")
            if morning_count > 0:
                print(df[df['晨星']][['开盘价', '收盘价', '最高价', '最低价']].tail())

        # 测试暮星
        print("\n--- 测试暮星 ---")
        df = recognize_evening_star(df)
        if '暮星' in df.columns:
            evening_count = df['暮星'].sum()
            print(f"暮星形态数量: {evening_count}")
            if evening_count > 0:
                print(df[df['暮星']][['开盘价', '收盘价', '最高价', '最低价']].tail())

        # 测试十字星
        print("\n--- 测试十字星 ---")
        df = recognize_doji(df)
        if '十字星' in df.columns:
            doji_count = df['十字星'].sum()
            print(f"十字星形态数量: {doji_count}")
            if doji_count > 0:
                print(df[df['十字星']][['开盘价', '收盘价', '最高价', '最低价']].tail())

        # 测试孕线（已存在）
        print("\n--- 测试孕线 ---")
        df = recognize_engulfing(df)
        if '孕线' in df.columns:
            engulfing_count = df['孕线'].sum()
            print(f"孕线形态数量: {engulfing_count}")
            if engulfing_count > 0:
                print(df[df['孕线']][['开盘价', '收盘价', '最高价', '最低价', '看涨孕线', '看跌孕线']].tail())
    finally:
        logout()

    print("\n" + "=" * 50)
    print("所有形态测试完成")
    print("=" * 50)


if __name__ == '__main__':
    test_sar_indicator()
    test_patterns()
