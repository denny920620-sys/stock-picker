"""策略参数优化器 - 网格搜索、遗传算法、Walk-Forward验证"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import product
import random

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from backend.core.backtest.engine import BacktestEngine, BacktestResult


@dataclass
class OptimizationResult:
    """优化结果"""
    best_params: Dict[str, Any]
    best_score: float
    all_results: List[Dict[str, Any]]
    optimization_method: str
    optimization_time: float
    walk_forward_results: Optional[List[Dict[str, Any]]] = None


class ParameterOptimizer:
    """策略参数优化器"""

    def __init__(self, strategy_class: Any, data: pd.DataFrame,
                 param_grid: Dict[str, List[Any]]):
        """
        初始化优化器

        Args:
            strategy_class: 策略类
            data: 回测数据
            param_grid: 参数网格 {param_name: [values]}
        """
        self.strategy_class = strategy_class
        self.data = data
        self.param_grid = param_grid

        # 优化目标权重
        self.objective_weights = {
            'total_return': 0.4,
            'sharpe_ratio': 0.3,
            'max_drawdown': 0.2,
            'win_rate': 0.1
        }

    def set_objective_weights(self, weights: Dict[str, float]):
        """设置优化目标权重"""
        self.objective_weights = weights

    def calculate_objective_score(self, result: BacktestResult) -> float:
        """
        计算综合评分

        Args:
            result: 回测结果

        Returns:
            综合评分
        """
        # 归一化各项指标
        total_return = result.total_return
        sharpe = result.sharpe_ratio
        max_dd = result.max_drawdown
        win_rate = result.win_rate

        # 夏普比率归一化（0-2范围）
        sharpe_score = min(max(sharpe, 0), 3) / 3

        # 最大回撤归一化（越小越好，转为0-1）
        dd_score = max(0, 1 + max_dd)  # max_dd 是负数，越小（越负）分数越低

        # 胜率归一化
        win_score = win_rate

        # 收益率归一化（假设年化0-100%范围）
        return_score = min(max(total_return, 0), 2.0) / 2.0

        # 加权综合评分
        score = (
            return_score * self.objective_weights['total_return'] +
            sharpe_score * self.objective_weights['sharpe_ratio'] +
            dd_score * self.objective_weights['max_drawdown'] +
            win_score * self.objective_weights['win_rate']
        )

        return score

    def grid_search(self, initial_cash: float = 100000.0,
                    stock_code: str = 'STOCK',
                    stock_name: str = '股票',
                    verbose: bool = True) -> OptimizationResult:
        """
        网格搜索优化

        Args:
            initial_cash: 初始资金
            stock_code: 股票代码
            stock_name: 股票名称
            verbose: 是否打印进度

        Returns:
            优化结果
        """
        start_time = datetime.now()

        # 生成所有参数组合
        param_names = list(self.param_grid.keys())
        param_values = list(self.param_grid.values())
        all_combinations = list(product(*param_values))

        if verbose:
            print(f"网格搜索: 共 {len(all_combinations)} 个参数组合")

        all_results = []
        best_score = -float('inf')
        best_params = None

        for idx, combination in enumerate(all_combinations):
            params = dict(zip(param_names, combination))

            if verbose and idx % 10 == 0:
                print(f"进度: {idx}/{len(all_combinations)}")

            # 运行回测
            try:
                strategy = self.strategy_class(params)
                engine = BacktestEngine(initial_cash=initial_cash)
                result = engine.run_single_stock(
                    self.data, strategy, stock_code, stock_name
                )

                score = self.calculate_objective_score(result)

                result_dict = {
                    'params': params.copy(),
                    'score': score,
                    'total_return': result.total_return,
                    'sharpe_ratio': result.sharpe_ratio,
                    'max_drawdown': result.max_drawdown,
                    'win_rate': result.win_rate,
                    'total_trades': result.total_trades
                }

                all_results.append(result_dict)

                # 更新最佳
                if score > best_score:
                    best_score = score
                    best_params = params.copy()

                    if verbose:
                        print(f"新最佳: {params}, 评分: {score:.4f}")

            except Exception as e:
                if verbose:
                    print(f"参数组合 {params} 失败: {e}")

        optimization_time = (datetime.now() - start_time).total_seconds()

        return OptimizationResult(
            best_params=best_params or {},
            best_score=best_score,
            all_results=all_results,
            optimization_method='grid_search',
            optimization_time=optimization_time
        )

    def genetic_algorithm(self, initial_cash: float = 100000.0,
                         stock_code: str = 'STOCK',
                         stock_name: str = '股票',
                         population_size: int = 30,
                         generations: int = 20,
                         mutation_rate: float = 0.2,
                         crossover_rate: float = 0.8,
                         verbose: bool = True) -> OptimizationResult:
        """
        遗传算法优化

        Args:
            initial_cash: 初始资金
            stock_code: 股票代码
            stock_name: 股票名称
            population_size: 种群大小
            generations: 代数
            mutation_rate: 变异概率
            crossover_rate: 交叉概率
            verbose: 是否打印进度

        Returns:
            优化结果
        """
        start_time = datetime.now()

        # 参数名和可能的取值
        param_names = list(self.param_grid.keys())
        param_options = {k: v for k, v in self.param_grid.items()}

        # 初始化种群
        population = self._init_population(param_names, param_options, population_size)

        all_results = []
        best_score = -float('inf')
        best_params = None

        for gen in range(generations):
            if verbose:
                print(f"第 {gen+1}/{generations} 代")

            # 评估种群
            fitness_scores = []
            for idx, individual in enumerate(population):
                params = dict(zip(param_names, individual))

                try:
                    strategy = self.strategy_class(params)
                    engine = BacktestEngine(initial_cash=initial_cash)
                    result = engine.run_single_stock(
                        self.data, strategy, stock_code, stock_name
                    )

                    score = self.calculate_objective_score(result)
                    fitness_scores.append(score)

                    result_dict = {
                        'generation': gen,
                        'params': params.copy(),
                        'score': score,
                        'total_return': result.total_return,
                        'sharpe_ratio': result.sharpe_ratio,
                        'max_drawdown': result.max_drawdown,
                        'win_rate': result.win_rate,
                        'total_trades': result.total_trades
                    }
                    all_results.append(result_dict)

                    if score > best_score:
                        best_score = score
                        best_params = params.copy()

                        if verbose:
                            print(f"  新最佳: {params}, 评分: {score:.4f}")

                except Exception as e:
                    fitness_scores.append(0.0)
                    if verbose:
                        print(f"  个体 {idx} 失败: {e}")

            # 选择下一代
            new_population = []

            # 精英保留：保留最优的 10%
            elite_count = max(2, population_size // 10)
            elite_indices = np.argsort(fitness_scores)[-elite_count:]
            for idx in elite_indices:
                new_population.append(population[idx].copy())

            # 填充剩余个体
            while len(new_population) < population_size:
                # 选择父母
                parent1 = self._select_parent(population, fitness_scores)
                parent2 = self._select_parent(population, fitness_scores)

                # 交叉
                if random.random() < crossover_rate:
                    child1, child2 = self._crossover(parent1, parent2)
                else:
                    child1 = parent1.copy()
                    child2 = parent2.copy()

                # 变异
                if random.random() < mutation_rate:
                    child1 = self._mutate(child1, param_options)
                if random.random() < mutation_rate:
                    child2 = self._mutate(child2, param_options)

                new_population.append(child1)
                if len(new_population) < population_size:
                    new_population.append(child2)

            population = new_population

        optimization_time = (datetime.now() - start_time).total_seconds()

        return OptimizationResult(
            best_params=best_params or {},
            best_score=best_score,
            all_results=all_results,
            optimization_method='genetic_algorithm',
            optimization_time=optimization_time
        )

    def _init_population(self, param_names: List[str],
                        param_options: Dict[str, List[Any]],
                        population_size: int) -> List[List[Any]]:
        """初始化种群"""
        population = []
        for _ in range(population_size):
            individual = []
            for name in param_names:
                options = param_options[name]
                individual.append(random.choice(options))
            population.append(individual)
        return population

    def _select_parent(self, population: List[List[Any]],
                      fitness_scores: List[float]) -> List[Any]:
        """轮盘赌选择"""
        total_fitness = sum(fitness_scores)
        if total_fitness <= 0:
            return random.choice(population)

        r = random.random() * total_fitness
        cumulative = 0.0
        for idx, score in enumerate(fitness_scores):
            cumulative += score
            if cumulative >= r:
                return population[idx]
        return population[-1]

    def _crossover(self, parent1: List[Any], parent2: List[Any]) -> Tuple[List[Any], List[Any]]:
        """单点交叉"""
        if len(parent1) <= 1:
            return parent1.copy(), parent2.copy()

        point = random.randint(1, len(parent1) - 1)
        child1 = parent1[:point] + parent2[point:]
        child2 = parent2[:point] + parent1[point:]
        return child1, child2

    def _mutate(self, individual: List[Any],
               param_options: Dict[str, List[Any]]) -> List[Any]:
        """随机变异一个参数"""
        param_names = list(param_options.keys())
        mutate_idx = random.randint(0, len(individual) - 1)
        param_name = param_names[mutate_idx]
        options = param_options[param_name]
        individual[mutate_idx] = random.choice(options)
        return individual

    def walk_forward_validation(self, params: Dict[str, Any],
                               initial_cash: float = 100000.0,
                               stock_code: str = 'STOCK',
                               stock_name: str = '股票',
                               train_period: int = 120,
                               test_period: int = 30,
                               verbose: bool = True) -> OptimizationResult:
        """
        Walk-Forward 验证

        滚动验证：用过去N天训练，接下来M天测试，不断滚动

        Args:
            params: 待验证参数
            initial_cash: 初始资金
            stock_code: 股票代码
            stock_name: 股票名称
            train_period: 训练期天数
            test_period: 测试期天数
            verbose: 是否打印进度

        Returns:
            验证结果
        """
        start_time = datetime.now()

        # 计算滚动窗口数量
        total_days = len(self.data)
        window_size = train_period + test_period

        if total_days < window_size:
            if verbose:
                print(f"数据不足，需要至少 {window_size} 天，当前 {total_days} 天")
            return OptimizationResult(
                best_params=params,
                best_score=0,
                all_results=[],
                optimization_method='walk_forward',
                optimization_time=0
            )

        walk_forward_results = []
        total_score = 0.0
        num_windows = 0

        start_idx = 0
        while start_idx + window_size <= total_days:
            train_end = start_idx + train_period
            test_end = start_idx + window_size

            # 训练期数据（用于参数验证，实际这里不再优化）
            train_data = self.data.iloc[start_idx:train_end]

            # 测试期数据
            test_data = self.data.iloc[train_end:test_end]

            # 在测试期运行回测
            try:
                strategy = self.strategy_class(params)
                engine = BacktestEngine(initial_cash=initial_cash)
                result = engine.run_single_stock(
                    test_data, strategy, stock_code, stock_name
                )

                score = self.calculate_objective_score(result)
                total_score += score
                num_windows += 1

                result_dict = {
                    'window': num_windows,
                    'start_date': str(test_data.index[0]) if hasattr(test_data.index[0], 'strftime') else test_data.index[0],
                    'end_date': str(test_data.index[-1]) if hasattr(test_data.index[-1], 'strftime') else test_data.index[-1],
                    'score': score,
                    'total_return': result.total_return,
                    'sharpe_ratio': result.sharpe_ratio,
                    'max_drawdown': result.max_drawdown,
                    'win_rate': result.win_rate,
                    'total_trades': result.total_trades
                }
                walk_forward_results.append(result_dict)

                if verbose:
                    print(f"窗口 {num_windows}: 评分 = {score:.4f}, 收益率 = {result.total_return:.2%}")

            except Exception as e:
                if verbose:
                    print(f"窗口 {num_windows+1} 失败: {e}")

            start_idx += test_period

        avg_score = total_score / num_windows if num_windows > 0 else 0.0
        optimization_time = (datetime.now() - start_time).total_seconds()

        return OptimizationResult(
            best_params=params,
            best_score=avg_score,
            all_results=walk_forward_results,
            optimization_method='walk_forward',
            optimization_time=optimization_time,
            walk_forward_results=walk_forward_results
        )

    def get_top_results(self, optimization_result: OptimizationResult,
                       top_n: int = 5) -> List[Dict[str, Any]]:
        """获取前N个最佳结果"""
        sorted_results = sorted(
            optimization_result.all_results,
            key=lambda x: x['score'],
            reverse=True
        )
        return sorted_results[:top_n]


# 便捷函数
def create_optimizer(strategy_class: Any, data: pd.DataFrame,
                     param_grid: Dict[str, List[Any]]) -> ParameterOptimizer:
    """创建参数优化器"""
    return ParameterOptimizer(strategy_class, data, param_grid)


def run_full_optimization(strategy_class: Any, data: pd.DataFrame,
                         param_grid: Dict[str, List[Any]],
                         method: str = 'genetic',
                         initial_cash: float = 100000.0,
                         stock_code: str = 'STOCK',
                         stock_name: str = '股票',
                         walk_forward: bool = True) -> Dict[str, Any]:
    """
    运行完整优化流程

    Args:
        strategy_class: 策略类
        data: 数据
        param_grid: 参数网格
        method: 优化方法 ('grid' 或 'genetic')
        initial_cash: 初始资金
        stock_code: 股票代码
        stock_name: 股票名称
        walk_forward: 是否进行Walk-Forward验证

    Returns:
        完整结果字典
    """
    optimizer = create_optimizer(strategy_class, data, param_grid)

    if method == 'grid':
        result = optimizer.grid_search(initial_cash, stock_code, stock_name)
    else:
        result = optimizer.genetic_algorithm(initial_cash, stock_code, stock_name)

    wf_result = None
    if walk_forward and result.best_params:
        wf_result = optimizer.walk_forward_validation(
            result.best_params, initial_cash, stock_code, stock_name
        )

    top5 = optimizer.get_top_results(result, 5)

    return {
        'optimization': result,
        'walk_forward': wf_result,
        'top5_results': top5
    }
