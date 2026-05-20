"""参数优化器测试脚本"""
import sys
from pathlib import Path
from datetime import datetime

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.core.data.data_fetcher import login, logout, get_kline_data
from backend.core.backtest import (
    BacktestEngine, ParameterOptimizer, OptimizationResult, WalkForwardResult
)
from backend.core.strategies import EnhancedMACDKDJStrategy
from backend.core.indicators import IndicatorManager


class OptimizableMACDStrategy:
    """可优化的MACD策略包装类 - 兼容优化器接口"""

    def __init__(self, macd_fast: int = 12, macd_slow: int = 26,
                 macd_signal: int = 9, kdj_n: int = 9,
                 min_score: int = 70, volume_multiplier: float = 1.5):
        """
        初始化策略（使用关键字参数，便于优化器）

        Args:
            macd_fast: MACD快线周期
            macd_slow: MACD慢线周期
            macd_signal: MACD信号线周期
            kdj_n: KDJ的N周期
            min_score: 最小买入评分
            volume_multiplier: 成交量倍数要求
        """
        self.params = {
            'macd_fast': macd_fast,
            'macd_slow': macd_slow,
            'macd_signal': macd_signal,
            'kdj_n': kdj_n,
            'min_score': min_score,
            'volume_multiplier': volume_multiplier
        }
        self.strategy = EnhancedMACDKDJStrategy(self.params)

    def generate_signals(self, data):
        """生成信号"""
        return self.strategy.generate_signals(data)


def main():
    """主函数"""
    print("=" * 60)
    print("参数优化器测试")
    print("=" * 60)

    try:
        # 登录
        login()

        # 获取数据
        print("\n正在获取数据...")
        df = get_kline_data('sh.600000', days=300)

        if df is None or len(df) < 100:
            print("数据不足！")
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

        print(f"获取到 {len(df)} 条数据，日期范围: {df.index[0]} ~ {df.index[-1]}")

        # ================== 测试1: 网格搜索 ==================
        print("\n" + "=" * 60)
        print("测试1: 网格搜索优化")
        print("=" * 60)

        # 定义参数网格
        param_grid = {
            'macd_fast': [10, 12, 14],
            'macd_slow': [24, 26, 28],
            'macd_signal': [8, 9, 10],
            'min_score': [60, 70, 80],
            'volume_multiplier': [1.3, 1.5, 1.7]
        }

        print("参数网格:")
        for k, v in param_grid.items():
            print(f"  {k}: {v}")

        # 创建优化器
        optimizer = ParameterOptimizer(
            data=df,
            strategy_class=OptimizableMACDStrategy,
            param_grid=param_grid,
            initial_cash=100000.0
        )

        # 运行网格搜索
        print("\n开始网格搜索...")
        grid_result = optimizer.grid_search(objective='sharpe_ratio')

        print(f"\n网格搜索完成！耗时: {grid_result.optimization_time:.2f}秒")
        print(f"最优参数: {grid_result.best_params}")
        print(f"总收益率: {grid_result.best_result.total_return:.2%}")
        print(f"夏普比率: {grid_result.best_result.sharpe_ratio:.3f}")
        print(f"最大回撤: {grid_result.best_result.max_drawdown:.2%}")
        print(f"交易次数: {grid_result.best_result.total_trades}")
        print(f"胜率: {grid_result.best_result.win_rate:.2%}")

        # ================== 测试2: 遗传算法 ==================
        print("\n" + "=" * 60)
        print("测试2: 遗传算法优化")
        print("=" * 60)

        # 使用较小的参数网格
        small_param_grid = {
            'macd_fast': list(range(10, 16)),
            'macd_slow': list(range(22, 30)),
            'macd_signal': list(range(7, 12)),
            'min_score': list(range(55, 85, 5)),
            'volume_multiplier': [1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8]
        }

        optimizer2 = ParameterOptimizer(
            data=df,
            strategy_class=OptimizableMACDStrategy,
            param_grid=small_param_grid,
            initial_cash=100000.0
        )

        print("开始遗传算法优化...")
        ga_result = optimizer2.genetic_algorithm(
            population_size=15,
            generations=5,
            mutation_rate=0.25,
            elite_size=3,
            objective='sharpe_ratio'
        )

        print(f"\n遗传算法完成！耗时: {ga_result.optimization_time:.2f}秒")
        print(f"最优参数: {ga_result.best_params}")
        print(f"总收益率: {ga_result.best_result.total_return:.2%}")
        print(f"夏普比率: {ga_result.best_result.sharpe_ratio:.3f}")
        print(f"最大回撤: {ga_result.best_result.max_drawdown:.2%}")
        print(f"交易次数: {ga_result.best_result.total_trades}")
        print(f"胜率: {ga_result.best_result.win_rate:.2%}")

        # ================== 测试3: Walk-Forward验证 ==================
        print("\n" + "=" * 60)
        print("测试3: Walk-Forward验证")
        print("=" * 60)

        # 用回测中最优的参数网格
        wf_param_grid = {
            'macd_fast': [10, 12, 14],
            'macd_slow': [24, 26, 28],
            'min_score': [60, 70, 80]
        }

        wf_optimizer = ParameterOptimizer(
            data=df,
            strategy_class=OptimizableMACDStrategy,
            param_grid=wf_param_grid,
            initial_cash=100000.0
        )

        print("开始Walk-Forward验证...")
        wf_result = wf_optimizer.walk_forward_analysis(
            train_window=80,
            test_window=30,
            objective='sharpe_ratio'
        )

        print(f"\nWalk-Forward验证完成！")
        print(f"测试周期数: {len(wf_result.period_results)}")
        print(f"平均收益率: {wf_result.overall_return:.2%}")
        print(f"综合夏普比率: {wf_result.Sharpe_ratio:.3f}")
        print("\n各周期表现:")
        for i, (params, result) in enumerate(wf_result.period_results):
            print(f"  周期{i+1}: 参数={params}, 收益率={result.total_return:.2%}, 夏普={result.sharpe_ratio:.3f}")

        print("\n" + "=" * 60)
        print("所有测试完成！")
        print("=" * 60)

    except Exception as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            logout()
        except:
            pass


if __name__ == '__main__':
    main()
