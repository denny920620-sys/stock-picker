"""策略组合轮动测试脚本"""
import sys
from pathlib import Path
from datetime import datetime, timedelta, date
import pandas as pd
import numpy as np

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def generate_mock_equity_curve(start_date: date, periods: int = 252,
                               base_return: float = 0.1, volatility: float = 0.2,
                               seed: int = None) -> pd.Series:
    """生成模拟权益曲线"""
    if seed:
        np.random.seed(seed)

    dates = [start_date + timedelta(days=i) for i in range(periods)]

    # 生成对数收益率
    daily_returns = np.random.normal(
        base_return / 252,
        volatility / np.sqrt(252),
        periods
    )
    # 加一点趋势
    daily_returns += np.linspace(0, 0.001, periods)

    # 计算权益曲线
    equity = 100000 * (1 + daily_returns).cumprod()

    return pd.Series(equity, index=dates)


def test_performance_tracker():
    """测试绩效跟踪器"""
    print("=" * 60)
    print("测试1: 绩效跟踪器")
    print("=" * 60)

    from backend.core.strategy_rotation.performance import StrategyPerformanceTracker

    tracker = StrategyPerformanceTracker()

    start_date = date.today() - timedelta(days=365)

    # 生成几个模拟策略
    strategies = [
        ("策略A", 0.15, 0.2, 1),
        ("策略B", 0.10, 0.15, 2),
        ("策略C", 0.20, 0.25, 3),
        ("策略D", 0.05, 0.1, 4)
    ]

    for name, ret, vol, seed in strategies:
        ec = generate_mock_equity_curve(start_date, periods=252,
                                          base_return=ret, volatility=vol,
                                          seed=seed)
        tracker.add_strategy(name, ec)

        # 添加模拟交易
        for i in range(10):
            tracker.add_trades(name, [
                {'pnl': np.random.normal(1000, 2000)}
            ])

    # 计算绩效
    perfs = tracker.calculate_all_performances()

    print(f"已跟踪 {len(perfs)} 个策略")

    for name, perf in perfs.items():
        print(f"\n{name}:")
        print(f"  总收益率: {perf.total_return:.2%}")
        print(f"  年化: {perf.annual_return:.2%}")
        print(f"  夏普: {perf.sharpe_ratio:.3f}")
        print(f"  回撤: {perf.max_drawdown:.2%}")

    # 获取排名
    ranking = tracker.rank_strategies(by='sharpe_ratio')
    print(f"\n策略排名 (按夏普比率): {ranking}")

    # 获取比较表格
    comp_df = tracker.get_performance_comparison()
    print("\n绩效比较:")
    print(comp_df)

    print("\n✅ 绩效跟踪器测试通过")


def test_allocators():
    """测试资金分配器"""
    print("\n" + "=" * 60)
    print("测试2: 资金分配器")
    print("=" * 60)

    from backend.core.strategy_rotation.performance import StrategyPerformanceTracker
    from backend.core.strategy_rotation.allocator import (
        EqualWeightAllocator,
        SharpeOptimizerAllocator,
        KellyCriterionAllocator
    )

    # 创建模拟绩效
    tracker = StrategyPerformanceTracker()
    start_date = date.today() - timedelta(days=365)

    strategies = [
        ("策略A", 0.15, 0.2, 1),
        ("策略B", 0.10, 0.15, 2),
        ("策略C", 0.20, 0.25, 3),
        ("策略D", 0.05, 0.1, 4)
    ]

    for name, ret, vol, seed in strategies:
        ec = generate_mock_equity_curve(start_date, periods=252,
                                          base_return=ret, volatility=vol,
                                          seed=seed)
        tracker.add_strategy(name, ec)

    perfs = tracker.get_all_performances()

    # 等权分配
    print("\n等权分配:")
    ew_alloc = EqualWeightAllocator()
    ew_result = ew_alloc.allocate(perfs)
    for name, weight in ew_result.allocations.items():
        print(f"  {name}: {weight:.2%}")

    # 夏普优化
    print("\n夏普优化分配:")
    sharpe_alloc = SharpeOptimizerAllocator(max_weight=0.4)
    sharpe_result = sharpe_alloc.allocate(perfs)
    for name, weight in sharpe_result.allocations.items():
        print(f"  {name}: {weight:.2%}")

    # 凯利公式
    print("\n凯利公式分配:")
    kelly_alloc = KellyCriterionAllocator(max_weight=0.3)
    # 添加一些交易记录让凯利可以计算
    for name in perfs:
        tracker.add_trades(name, [
            {'pnl': 1500} for _ in range(6)
        ] + [
            {'pnl': -800} for _ in range(4)
        ])
    perfs = tracker.get_all_performances()

    kelly_result = kelly_alloc.allocate(perfs)
    for name, weight in kelly_result.allocations.items():
        print(f"  {name}: {weight:.2%}")

    print("\n✅ 资金分配器测试通过")


def test_rotation_engine():
    """测试策略轮动引擎"""
    print("\n" + "=" * 60)
    print("测试3: 策略轮动引擎")
    print("=" * 60)

    from backend.core.strategy_rotation.rotation import StrategyRotationEngine
    from backend.core.strategy_rotation.performance import StrategyPerformanceTracker
    from backend.core.strategy_rotation.allocator import SharpeOptimizerAllocator

    start_date = date.today() - timedelta(days=365)

    # 创建引擎
    engine = StrategyRotationEngine(
        allocator=SharpeOptimizerAllocator(max_weight=0.4),
        rebalance_period=20,
        max_strategies=3
    )

    # 注册策略
    strategies = [
        ("趋势策略", 0.18, 0.22, 1),
        ("均值回归", 0.12, 0.18, 2),
        ("动量策略", 0.22, 0.28, 3),
        ("低波策略", 0.08, 0.12, 4),
        ("小盘策略", 0.15, 0.25, 5)
    ]

    for name, ret, vol, seed in strategies:
        ec = generate_mock_equity_curve(start_date, periods=252,
                                          base_return=ret, volatility=vol,
                                          seed=seed)
        engine.register_strategy(name, equity_curve=ec)

        # 添加交易
        for _ in range(15):
            engine.performance_tracker.add_trades(name, [
                {'pnl': np.random.normal(800, 1500)}
            ])

    # 第一次调仓
    print("\n第一次调仓:")
    decision = engine.rebalance(force=True)

    if decision:
        print(f"活跃策略: {decision.active_strategies}")
        print("资金分配:")
        for name, weight in decision.allocation.allocations.items():
            print(f"  {name}: {weight:.2%}")

    # 获取绩效比较
    comp_df = engine.get_performance_comparison()
    print("\n策略绩效:")
    print(comp_df)

    # 获取当前策略
    current = engine.get_current_strategies()
    print(f"\n当前活跃策略: {current}")

    print("\n✅ 策略轮动引擎测试通过")


def main():
    """主函数"""
    print("=" * 60)
    print("策略组合轮动模块测试")
    print("=" * 60)

    try:
        test_performance_tracker()
        test_allocators()
        test_rotation_engine()

        print("\n" + "=" * 60)
        print("所有测试通过！")
        print("=" * 60)
        print("\n策略组合轮动功能已完成:")
        print("  - 策略绩效跟踪")
        print("  - 多种资金分配方式")
        print("  - 策略轮动引擎")
        print("  - Web界面支持 (待添加)")

    except Exception as e:
        print(f"\n测试异常: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
