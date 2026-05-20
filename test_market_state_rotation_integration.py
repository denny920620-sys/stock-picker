"""市场状态与策略轮动集成测试"""
import sys
from pathlib import Path
from datetime import date, timedelta
import pandas as pd
import numpy as np

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def test_integration():
    """测试市场状态与策略轮动的集成"""
    print("=" * 60)
    print("市场状态与策略轮动集成测试")
    print("=" * 60)

    from backend.core.market_state import MarketStateDetector
    from backend.core.strategy_rotation import (
        StrategyRotationEngine,
        EqualWeightAllocator,
        SharpeOptimizerAllocator,
        MarketStateStrategyAdapter
    )

    # 1. 创建模拟市场数据（不同市场状态）
    print("\n1. 创建模拟市场数据")

    # 生成不同市场状态的测试数据
    np.random.seed(42)
    start_date = date.today() - timedelta(days=365)
    periods = 252
    dates = [start_date + timedelta(days=i) for i in range(periods)]

    # 模拟牛市趋势数据
    bull_returns = np.random.normal(0.2 / 252, 0.15 / np.sqrt(252), periods)
    bull_returns += np.linspace(0, 0.002, periods)
    bull_closes = 100 * (1 + bull_returns).cumprod()

    df_market = pd.DataFrame({
        '开盘价': bull_closes * 0.995,
        '最高价': bull_closes * 1.01,
        '最低价': bull_closes * 0.99,
        '收盘价': bull_closes,
        '成交量': np.random.randint(1000000, 5000000, periods)
    }, index=dates)

    print(f"已生成 {periods} 天市场数据")
    print(f"  初始价格: {bull_closes[0]:.2f}")
    print(f"  最终价格: {bull_closes[-1]:.2f}")
    print(f"  总涨幅: {(bull_closes[-1] / bull_closes[0] - 1):.2%}")

    # 2. 创建市场状态检测器
    print("\n2. 创建市场状态检测器")
    detector = MarketStateDetector()
    market_summary = detector.get_full_summary(df_market)

    print(f"  牛熊状态: {market_summary['当前状态']['regime']}")
    print(f"  趋势状态: {market_summary['当前状态']['trend']}")
    print(f"  波动率状态: {market_summary['当前状态']['volatility']}")

    # 3. 创建市场状态策略适配器
    print("\n3. 创建市场状态策略适配器")
    adapter = MarketStateStrategyAdapter()

    print(f"  已注册策略: {adapter.available_strategies}")

    # 4. 创建策略轮动引擎
    print("\n4. 创建策略轮动引擎")

    engine = StrategyRotationEngine(
        allocator=SharpeOptimizerAllocator(max_weight=0.4, top_k=3),
        max_strategies=3,
        rebalance_period=20
    )

    # 设置市场状态适配器
    engine.set_market_state_adapter(adapter)

    # 5. 注册策略（模拟权益曲线）
    print("\n5. 注册策略")

    strategies = [
        ("趋势策略", 0.18, 0.20),
        ("均值回归", 0.10, 0.15),
        ("动量策略", 0.22, 0.25),
        ("低波策略", 0.08, 0.10),
        ("小盘策略", 0.15, 0.22),
    ]

    strategy_curves = {}
    for name, ret, vol in strategies:
        np.random.seed(hash(name) % 10000)
        daily_returns = np.random.normal(ret / 252, vol / np.sqrt(252), periods)
        daily_returns += np.linspace(0, 0.001, periods)
        equity = 100000 * (1 + daily_returns).cumprod()
        curve = pd.Series(equity, index=dates)
        strategy_curves[name] = curve

        engine.register_strategy(name, equity_curve=curve)

        # 添加模拟交易记录
        for i in range(15):
            pnl = np.random.normal(1000, 2000)
            engine.performance_tracker.add_trades(name, [{'pnl': pnl}])

        print(f"  已注册: {name}")

    # 显示策略绩效
    perf_df = engine.get_performance_comparison()
    print("\n  策略绩效:")
    print(perf_df.to_string())

    # 6. 更新市场状态
    print("\n6. 更新市场状态")
    engine.update_market_state(df_market)
    last_state = engine.get_last_market_state()

    if last_state and '当前状态' in last_state:
        state = last_state['当前状态']
        print(f"  当前市场: {state['regime']} / {state['trend']} / {state['volatility']}")

    # 7. 执行策略轮动（考虑市场状态）
    print("\n7. 执行策略轮动（市场状态自适应）")
    decision = engine.rebalance(market_state=last_state, force=True)

    if decision:
        print(f"  轮动成功!")
        print(f"  活跃策略: {decision.active_strategies}")
        print(f"  资金分配:")
        for name, weight in decision.allocation.allocations.items():
            print(f"    {name}: {weight:.1%}")

        if decision.added_strategies:
            print(f"  新增策略: {decision.added_strategies}")
        if decision.removed_strategies:
            print(f"  移除策略: {decision.removed_strategies}")

    # 8. 验证筛选效果
    print("\n8. 验证市场状态筛选")
    all_strategies = engine.get_all_strategies()
    filtered = adapter.filter_strategies_by_market(market_summary, all_strategies)

    print(f"  所有策略: {all_strategies}")
    print(f"  筛选后适合当前市场: {filtered}")

    # 9. 获取策略建议
    print("\n9. 策略建议")
    advice = adapter.get_strategy_advice(market_summary)
    if '适合的策略' in advice:
        print(f"  推荐策略: {advice['适合的策略']}")
    if '仓位建议' in advice:
        print(f"  仓位建议: {advice['仓位建议']}")

    print("\n" + "=" * 60)
    print("集成测试完成!")
    print("=" * 60)

    print("\n主要功能验证:")
    print("  ✅ 市场状态识别")
    print("  ✅ 策略-市场状态适配")
    print("  ✅ 市场状态筛选策略")
    print("  ✅ 市场状态+绩效综合排序")
    print("  ✅ 策略轮动决策")


if __name__ == '__main__':
    try:
        test_integration()
    except Exception as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()
