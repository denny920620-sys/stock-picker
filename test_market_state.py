"""市场状态识别模块测试脚本"""
import sys
from pathlib import Path
from datetime import datetime

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.core.data.data_fetcher import login, logout, get_kline_data
from backend.core.market_state import (
    MarketStateDetector,
    TrendDetector,
    RegimeDetector,
    VolatilityDetector,
    detect_market_state
)


def test_trend_detector():
    """测试趋势识别器"""
    print("=" * 60)
    print("测试1：趋势识别器")
    print("=" * 60)

    try:
        # 获取数据
        df = get_kline_data('sh.600000', days=250)
        if df is None or len(df) == 0:
            print("获取数据失败")
            return False

        # 列名映射
        col_mapping = {
            'date': '日期',
            'open': '开盘价',
            'high': '最高价',
            'low': '最低价',
            'close': '收盘价',
            'volume': '成交量'
        }
        df = df.rename(columns=col_mapping)
        df = df.set_index('日期')

        print(f"获取到 {len(df)} 条数据")

        # 测试趋势识别
        detector = TrendDetector()
        result_df = detector.detect(df)

        print("\n趋势状态分布：")
        print(result_df['趋势状态'].value_counts())

        print("\n最新趋势状态：")
        latest = result_df.iloc[-1]
        print(f"  趋势：{latest['趋势状态'].value}")
        print(f"  强度：{latest['趋势强度']:.2f}")
        print(f"  ADX：{latest['ADX']:.2f}")

        # 获取摘要
        summary = detector.get_trend_summary(df)
        print("\n趋势摘要：")
        for k, v in summary.items():
            print(f"  {k}：{v}")

        print("\n✅ 趋势识别器测试通过")
        return True

    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


def test_regime_detector():
    """测试牛熊识别器"""
    print("\n" + "=" * 60)
    print("测试2：牛熊识别器")
    print("=" * 60)

    try:
        # 获取数据
        df = get_kline_data('sh.600000', days=300)
        if df is None or len(df) == 0:
            print("获取数据失败")
            return False

        # 列名映射
        col_mapping = {
            'date': '日期',
            'open': '开盘价',
            'high': '最高价',
            'low': '最低价',
            'close': '收盘价',
            'volume': '成交量'
        }
        df = df.rename(columns=col_mapping)
        df = df.set_index('日期')

        # 测试牛熊识别
        detector = RegimeDetector()
        result_df = detector.detect(df)

        print("\n牛熊状态分布：")
        print(result_df['牛熊状态'].value_counts())

        print("\n最新牛熊状态：")
        latest = result_df.iloc[-1]
        print(f"  状态：{latest['牛熊状态'].value}")
        print(f"  置信度：{latest['牛熊置信度']:.2f}")
        print(f"  价格位置：{latest['价格位置']:.2f}")

        # 获取摘要
        summary = detector.get_regime_summary(df)
        print("\n牛熊摘要：")
        for k, v in summary.items():
            print(f"  {k}：{v}")

        print("\n✅ 牛熊识别器测试通过")
        return True

    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


def test_volatility_detector():
    """测试波动率识别器"""
    print("\n" + "=" * 60)
    print("测试3：波动率识别器")
    print("=" * 60)

    try:
        # 获取数据
        df = get_kline_data('sh.600000', days=250)
        if df is None or len(df) == 0:
            print("获取数据失败")
            return False

        # 列名映射
        col_mapping = {
            'date': '日期',
            'open': '开盘价',
            'high': '最高价',
            'low': '最低价',
            'close': '收盘价',
            'volume': '成交量'
        }
        df = df.rename(columns=col_mapping)
        df = df.set_index('日期')

        # 测试波动率识别
        detector = VolatilityDetector()
        result_df = detector.detect(df)

        print("\n波动率状态分布：")
        print(result_df['波动率状态'].value_counts())

        print("\n最新波动率状态：")
        latest = result_df.iloc[-1]
        print(f"  状态：{latest['波动率状态'].value}")
        print(f"  水平：{latest['波动率水平']:.2f}")
        print(f"  ATR%：{latest['ATR%']:.2f}")
        print(f"  BB宽度：{latest['BB宽度']:.4f}")

        # 获取摘要
        summary = detector.get_volatility_summary(df)
        print("\n波动率摘要：")
        for k, v in summary.items():
            print(f"  {k}：{v}")

        print("\n✅ 波动率识别器测试通过")
        return True

    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


def test_market_state_detector():
    """测试综合市场状态检测器"""
    print("\n" + "=" * 60)
    print("测试4：综合市场状态检测器")
    print("=" * 60)

    try:
        # 获取数据
        df = get_kline_data('sh.600000', days=300)
        if df is None or len(df) == 0:
            print("获取数据失败")
            return False

        # 列名映射
        col_mapping = {
            'date': '日期',
            'open': '开盘价',
            'high': '最高价',
            'low': '最低价',
            'close': '收盘价',
            'volume': '成交量'
        }
        df = df.rename(columns=col_mapping)
        df = df.set_index('日期')

        # 测试综合检测器
        detector = MarketStateDetector()
        result_df = detector.detect(df)

        print(f"\n综合检测完成，生成了 {len(result_df.columns)} 列数据")

        # 获取当前状态
        current_state = detector.get_current_state(df)
        if current_state:
            print("\n当前市场状态：")
            print(f"  牛熊：{current_state.regime.value}")
            print(f"  趋势：{current_state.trend.value}")
            print(f"  波动率：{current_state.volatility.value}")
            print(f"  趋势强度：{current_state.trend_strength:.2f}")
            print(f"  牛熊置信度：{current_state.regime_confidence:.2f}")
            print(f"  波动率水平：{current_state.volatility_level:.2f}")
            print(f"  价格位置：{current_state.position_in_range:.2f}")

        # 获取完整摘要
        summary = detector.get_full_summary(df)
        print("\n完整摘要：")
        import json
        print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))

        print("\n✅ 综合市场状态检测器测试通过")
        return True

    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


def test_convenience_function():
    """测试便捷函数"""
    print("\n" + "=" * 60)
    print("测试5：便捷函数")
    print("=" * 60)

    try:
        # 获取数据
        df = get_kline_data('sh.600000', days=200)
        if df is None or len(df) == 0:
            print("获取数据失败")
            return False

        # 列名映射
        col_mapping = {
            'date': '日期',
            'open': '开盘价',
            'high': '最高价',
            'low': '最低价',
            'close': '收盘价',
            'volume': '成交量'
        }
        df = df.rename(columns=col_mapping)
        df = df.set_index('日期')

        # 测试便捷函数
        state = detect_market_state(df)
        if state:
            print("便捷函数检测结果：")
            print(f"  牛熊：{state.regime.value}")
            print(f"  趋势：{state.trend.value}")
            print(f"  波动率：{state.volatility.value}")

        print("\n✅ 便捷函数测试通过")
        return True

    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("市场状态识别模块测试")
    print("=" * 60)

    try:
        # 登录
        login()

        # 运行所有测试
        results = []
        results.append(("趋势识别器", test_trend_detector()))
        results.append(("牛熊识别器", test_regime_detector()))
        results.append(("波动率识别器", test_volatility_detector()))
        results.append(("综合检测器", test_market_state_detector()))
        results.append(("便捷函数", test_convenience_function()))

        # 汇总结果
        print("\n" + "=" * 60)
        print("测试汇总")
        print("=" * 60)

        for name, result in results:
            status = "✅ 通过" if result else "❌ 失败"
            print(f"  {name}：{status}")

        passed = sum(1 for _, r in results if r)
        total = len(results)
        print(f"\n总计：{passed}/{total} 通过")

        if passed == total:
            print("\n🎉 所有测试通过！")
        else:
            print(f"\n⚠️  {total - passed} 个测试失败")

    except Exception as e:
        print(f"\n测试异常：{e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            logout()
        except:
            pass


if __name__ == '__main__':
    main()
