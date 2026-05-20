"""参数优化器模块 - 网格搜索、遗传算法、Walk-Forward验证"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Tuple, Optional, Callable
from dataclasses import dataclass
from datetime import datetime
import itertools
import random
from copy import deepcopy

from .engine import BacktestEngine, BacktestResult


@dataclass
class OptimizationResult:
    """优化结果"""
    best_params: Dict[str, Any]
    best_result: BacktestResult
    all_results: List[Tuple[Dict[str, Any], BacktestResult]]
    optimization_time: float
    method: str


@dataclass
class WalkForwardResult:
    """Walk-Forward验证结果"""
    train_periods: List[Tuple[int, int]]
    test_periods: List[Tuple[int, int]]
    period_results: List[Tuple[Dict[str, Any], BacktestResult]]
    overall_return: float
    Sharpe_ratio: float


class ParameterOptimizer:
    """参数优化器"""

    def __init__(self, data: pd.DataFrame, strategy_class,
                 param_grid: Dict[str, List[Any]],
                 initial_cash: float = 100000.0):
        """
        初始化优化器

        Args:
            data: 回测数据
            strategy_class: 策略类（需要接收参数字典初始化）
            param_grid: 参数网格 {param_name: [values]}
            initial_cash: 初始资金
        """
        self.data = data
        self.strategy_class = strategy_class
        self.param_grid = param_grid
        self.initial_cash = initial_cash

    def grid_search(self, objective: str = 'sharpe_ratio') -> OptimizationResult:
        """
        网格搜索优化

        Args:
            objective: 优化目标 ('sharpe_ratio', 'total_return', 'calmar_ratio')

        Returns:
            OptimizationResult
        """
        start_time = datetime.now()
        all_results = []

        # 生成所有参数组合
        param_names = list(self.param_grid.keys())
        param_values = list(self.param_grid.values())

        total_combinations = np.prod([len(v) for v in param_values])
        print(f"网格搜索: 共 {total_combinations} 种参数组合")

        for i, combination in enumerate(itertools.product(*param_values)):
            params = dict(zip(param_names, combination))

            # 回测
            result = self._backtest_with_params(params)

            all_results.append((params, result))

            if (i + 1) % 10 == 0:
                print(f"已完成 {i + 1}/{total_combinations}")

        # 找出最优参数
        best_idx = self._select_best(all_results, objective)
        best_params, best_result = all_results[best_idx]

        end_time = datetime.now()
        optimization_time = (end_time - start_time).total_seconds()

        return OptimizationResult(
            best_params=best_params,
            best_result=best_result,
            all_results=all_results,
            optimization_time=optimization_time,
            method='grid_search'
        )

    def genetic_algorithm(self, population_size: int = 20,
                          generations: int = 10,
                          mutation_rate: float = 0.2,
                          elite_size: int = 3,
                          objective: str = 'sharpe_ratio') -> OptimizationResult:
        """
        遗传算法优化

        Args:
            population_size: 种群大小
            generations: 迭代代数
            mutation_rate: 变异概率
            elite_size: 精英保留数量
            objective: 优化目标

        Returns:
            OptimizationResult
        """
        start_time = datetime.now()
        all_results = []
        population = self._init_population(population_size)

        print(f"遗传算法: {generations} 代，每代 {population_size} 个个体")

        for gen in range(generations):
            print(f"\n第 {gen + 1} 代...")

            # 评估种群
            scored_population = []
            for params in population:
                result = self._backtest_with_params(params)
                score = self._get_objective_score(result, objective)
                scored_population.append((score, params, result))
                all_results.append((params, result))

            # 按得分排序
            scored_population.sort(reverse=True, key=lambda x: x[0])

            # 打印本代最优
            best_score, best_params, best_result = scored_population[0]
            print(f"  最优得分: {best_score:.4f}, 收益率: {best_result.total_return:.2%}")

            # 生成下一代
            next_population = []

            # 保留精英
            elite = scored_population[:elite_size]
            next_population.extend([p for (s, p, r) in elite])

            # 选择、交叉、变异
            while len(next_population) < population_size:
                # 选择父代
                parent1 = self._select_parent(scored_population)
                parent2 = self._select_parent(scored_population)

                # 交叉
                child = self._crossover(parent1, parent2)

                # 变异
                if random.random() < mutation_rate:
                    child = self._mutate(child)

                next_population.append(child)

            population = next_population

        # 找出所有结果中的最优
        scored_all = [(self._get_objective_score(r, objective), p, r)
                      for p, r in all_results]
        scored_all.sort(reverse=True, key=lambda x: x[0])
        best_score, best_params, best_result = scored_all[0]

        end_time = datetime.now()
        optimization_time = (end_time - start_time).total_seconds()

        return OptimizationResult(
            best_params=best_params,
            best_result=best_result,
            all_results=all_results,
            optimization_time=optimization_time,
            method='genetic_algorithm'
        )

    def walk_forward_analysis(self, train_window: int = 60,
                              test_window: int = 20,
                              objective: str = 'sharpe_ratio') -> WalkForwardResult:
        """
        Walk-Forward验证（滚动窗口验证）

        Args:
            train_window: 训练窗口大小（天数）
            test_window: 测试窗口大小（天数）
            objective: 优化目标

        Returns:
            WalkForwardResult
        """
        n = len(self.data)
        train_periods = []
        test_periods = []
        period_results = []

        start_idx = 0
        while start_idx + train_window + test_window <= n:
            train_start = start_idx
            train_end = start_idx + train_window
            test_start = train_end
            test_end = test_start + test_window

            train_periods.append((train_start, train_end))
            test_periods.append((test_start, test_end))

            # 在训练集上优化
            train_data = self.data.iloc[train_start:train_end].copy()
            train_optimizer = ParameterOptimizer(
                train_data, self.strategy_class, self.param_grid, self.initial_cash
            )
            train_opt_result = train_optimizer.grid_search(objective=objective)
            best_params = train_opt_result.best_params

            # 在测试集上验证
            test_data = self.data.iloc[test_start:test_end].copy()
            test_result = self._backtest_with_params_on_data(best_params, test_data)

            period_results.append((best_params, test_result))

            print(f"周期 {len(period_results)}: 训练 {train_start}-{train_end}, "
                  f"测试 {test_start}-{test_end}, "
                  f"收益率 {test_result.total_return:.2%}")

            start_idx += test_window  # 滚动一个测试窗口

        # 计算综合表现
        returns = [r.total_return for (p, r) in period_results]
        sharpe = np.mean(returns) / (np.std(returns) + 1e-6) * np.sqrt(252 / test_window)

        return WalkForwardResult(
            train_periods=train_periods,
            test_periods=test_periods,
            period_results=period_results,
            overall_return=np.mean(returns),
            Sharpe_ratio=sharpe
        )

    def _backtest_with_params(self, params: Dict[str, Any]) -> BacktestResult:
        """使用给定参数回测"""
        return self._backtest_with_params_on_data(params, self.data)

    def _backtest_with_params_on_data(self, params: Dict[str, Any],
                                      data: pd.DataFrame) -> BacktestResult:
        """使用给定参数在指定数据上回测"""
        # 创建策略实例
        strategy = self.strategy_class(**params)

        # 回测
        engine = BacktestEngine(initial_cash=self.initial_cash)

        # 尝试获取股票代码（如果有）
        stock_code = 'STOCK'
        if 'code' in data.columns:
            stock_code = data['code'].iloc[0]

        result = engine.run_single_stock(data, strategy, stock_code=stock_code)
        return result

    def _init_population(self, size: int) -> List[Dict[str, Any]]:
        """初始化种群"""
        population = []
        param_names = list(self.param_grid.keys())

        for _ in range(size):
            params = {}
            for name in param_names:
                values = self.param_grid[name]
                params[name] = random.choice(values)
            population.append(params)

        return population

    def _select_parent(self, scored_population: List[Tuple[float, Dict, Any]]) -> Dict[str, Any]:
        """选择父代（轮盘赌选择）"""
        scores = [s for s, p, r in scored_population]
        # 确保得分都是正数
        min_score = min(scores)
        adjusted_scores = [s - min_score + 0.01 for s in scores]
        total = sum(adjusted_scores)
        probs = [s / total for s in adjusted_scores]

        idx = np.random.choice(len(scored_population), p=probs)
        return scored_population[idx][1]

    def _crossover(self, parent1: Dict[str, Any], parent2: Dict[str, Any]) -> Dict[str, Any]:
        """交叉"""
        child = {}
        for key in parent1.keys():
            if random.random() < 0.5:
                child[key] = parent1[key]
            else:
                child[key] = parent2[key]
        return child

    def _mutate(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """变异"""
        new_params = deepcopy(params)
        param_names = list(self.param_grid.keys())
        mutate_key = random.choice(param_names)
        new_values = self.param_grid[mutate_key]
        new_params[mutate_key] = random.choice(new_values)
        return new_params

    def _get_objective_score(self, result: BacktestResult, objective: str) -> float:
        """获取目标函数得分"""
        if objective == 'sharpe_ratio':
            return result.sharpe_ratio if not np.isnan(result.sharpe_ratio) else -999
        elif objective == 'total_return':
            return result.total_return
        elif objective == 'calmar_ratio':
            return result.calmar_ratio if not np.isnan(result.calmar_ratio) else -999
        else:
            return result.sharpe_ratio

    def _select_best(self, results: List[Tuple[Dict, BacktestResult]],
                     objective: str) -> int:
        """选择最优结果的索引"""
        scores = [self._get_objective_score(r, objective) for p, r in results]
        return np.argmax(scores)
