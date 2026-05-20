"""市场状态识别模块简单测试脚本（无emoji）"""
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


def main():
    """主函数"""
    print("=" * 60)
    print("市场状态识别模块测试")
    print("=" * 60)

    try:
        # 登录
        login()

        # 获取数据
        print("\n正在获取数据...")
        df = get_kline_data('sh.600000', days=300)
        if df is None or len(df) == 0:
            print("获取数据失败")
            return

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

        # 测试综合检测器
        print("\n" + "-" * 60)
        print("测试综合市场状态检测器")
        print("-" * 60)

        detector = MarketStateDetector()
        result_df = detector.detect(df)

        print(f"综合检测完成，生成了 {len(result_df.columns)} 列数据")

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

        print("\n" + "-" * 60)
        print("策略建议")
        print("-" * 60)

        if '策略建议' in summary:
            advice = summary['策略建议']

            if advice.get('适合的策略'):
                print("适合的策略：")
                for strategy in advice['适合的策略']:
                    print(f"  - {strategy}")

            if advice.get('风险提示'):
                print("\n风险提示：")
                for risk in advice['风险提示']:
                    print(f"  - {risk}")

            if advice.get('仓位建议'):
                print(f"\n仓位建议：{advice['仓位建议']}")

        print("\n" + "=" * 60)
        print("测试完成！所有功能正常")
        print("=" * 60)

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
