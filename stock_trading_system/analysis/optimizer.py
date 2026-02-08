"""
参数优化器模块

负责优化策略参数，寻找最优参数组合。

主要功能：
1. 网格搜索参数组合
2. 支持自定义优化目标指标（sharpe_ratio, total_return等）
3. 参数组合生成
4. 返回排序后的优化结果DataFrame
5. 支持并行优化（可选）
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Callable, Union
from pathlib import Path
from itertools import product
import warnings


class Optimizer:
    """
    参数优化器

    通过网格搜索优化策略参数，寻找最优参数组合。

    Attributes:
        strategy_class: 策略类（不是实例）
        data_file: 数据文件路径
        optimization_target: 优化目标指标，默认'sharpe_ratio'
        param_grids: 参数网格字典
        engine_params: 回测引擎参数

    Example:
        >>> optimizer = Optimizer(
        ...     strategy_class=MAStrategy,
        ...     data_file='data.csv',
        ...     optimization_target='sharpe_ratio'
        ... )
        >>> param_grid = {
        ...     'short_window': [5, 10, 15],
        ...     'long_window': [20, 30, 40]
        ... }
        >>> results = optimizer.grid_search(param_grid)
        >>> best_params = optimizer.get_best_params(results)
    """

    # 支持的优化目标
    VALID_TARGETS = [
        'sharpe_ratio',
        'total_return',
        'total_trades',
        'max_drawdown',
        'final_value'
    ]

    def __init__(
        self,
        strategy_class: type,
        data_file: Union[str, Path],
        optimization_target: str = 'sharpe_ratio',
        date_column: Optional[str] = None,
        **engine_params
    ):
        """
        初始化优化器

        Args:
            strategy_class: 策略类（继承自BaseStrategy）
            data_file: 数据文件路径
            optimization_target: 优化目标指标，默认'sharpe_ratio'
            date_column: 日期列名，用于数据加载
            **engine_params: 传递给回测引擎的额外参数

        Raises:
            ValueError: 当optimization_target无效时
        """
        from stock_trading_system.core.base_strategy import BaseStrategy

        # 验证策略类
        if not issubclass(strategy_class, BaseStrategy):
            raise ValueError(
                f"strategy_class必须是BaseStrategy的子类，"
                f"当前类型: {type(strategy_class)}"
            )

        # 验证优化目标
        if optimization_target not in self.VALID_TARGETS:
            raise ValueError(
                f"无效的优化目标: {optimization_target}。"
                f"支持的目标: {', '.join(self.VALID_TARGETS)}"
            )

        self.strategy_class = strategy_class
        self.data_file = Path(data_file) if data_file else None
        self.optimization_target = optimization_target
        self.date_column = date_column
        self.param_grids = {}
        self.engine_params = engine_params

    def set_param_grid(self, param_grid: Dict[str, List[Any]]) -> None:
        """
        设置参数网格

        Args:
            param_grid: 参数网格字典
                例如: {'param1': [1, 2, 3], 'param2': [4, 5]}

        Example:
            >>> optimizer.set_param_grid({
            ...     'short_window': [5, 10, 15],
            ...     'long_window': [20, 30]
            ... })
        """
        self.param_grids = param_grid.copy()

    def _generate_param_combinations(
        self,
        param_grid: Dict[str, List[Any]]
    ) -> List[Dict[str, Any]]:
        """
        生成所有参数组合

        Args:
            param_grid: 参数网格字典

        Returns:
            参数组合列表

        Example:
            >>> param_grid = {'a': [1, 2], 'b': [3, 4]}
            >>> combinations = optimizer._generate_param_combinations(param_grid)
            >>> # 结果: [{'a': 1, 'b': 3}, {'a': 1, 'b': 4},
            >>> #        {'a': 2, 'b': 3}, {'a': 2, 'b': 4}]
        """
        if not param_grid:
            return [{}]

        # 获取所有参数名和值
        param_names = list(param_grid.keys())
        param_values = [param_grid[name] for name in param_names]

        # 生成所有组合
        combinations = []
        for values in product(*param_values):
            combo = dict(zip(param_names, values))
            combinations.append(combo)

        return combinations

    def _evaluate_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        评估单个参数组合

        Args:
            params: 参数字典

        Returns:
            包含参数和性能指标的字典

        Example:
            >>> result = optimizer._evaluate_params({'short_window': 5, 'long_window': 20})
            >>> print(result)
            {'params': {...}, 'sharpe_ratio': 1.23, 'total_return': 0.15, ...}
        """
        from stock_trading_system.core.engine import BacktestEngine

        # 创建策略实例
        strategy = self.strategy_class(params=params)

        # 创建回测引擎
        engine = BacktestEngine(
            strategy=strategy,
            **self.engine_params
        )

        # 运行回测
        try:
            results = engine.run(self.data_file, date_column=self.date_column)

            # 提取性能指标
            evaluation = {
                'params': params.copy(),
                'sharpe_ratio': results.get('sharpe_ratio', np.nan),
                'total_return': results.get('total_return', np.nan),
                'total_trades': results.get('total_trades', 0),
                'max_drawdown': results.get('max_drawdown', np.nan),
                'final_value': results.get('final_value', np.nan)
            }

        except Exception as e:
            # 如果回测失败，返回包含NaN的结果
            warnings.warn(
                f"回测失败 - 参数: {params}, 错误: {str(e)}"
            )
            evaluation = {
                'params': params.copy(),
                'sharpe_ratio': np.nan,
                'total_return': np.nan,
                'total_trades': 0,
                'max_drawdown': np.nan,
                'final_value': np.nan
            }

        return evaluation

    def grid_search(
        self,
        param_grid: Optional[Dict[str, List[Any]]] = None,
        auto_generate: bool = False,
        n_jobs: int = 1
    ) -> pd.DataFrame:
        """
        执行网格搜索

        Args:
            param_grid: 参数网格字典。如果为None且auto_generate=True，
                       则从策略的get_param_space()方法自动生成
            auto_generate: 是否自动生成参数网格
            n_jobs: 并行任务数（可选，如果需要实现并行化）

        Returns:
            结果DataFrame，按optimization_target降序排列
            列包括: params, sharpe_ratio, total_return, total_trades,
                   max_drawdown, final_value

        Raises:
            ValueError: 当未提供param_grid且auto_generate=False时

        Example:
            >>> param_grid = {
            ...     'short_window': [5, 10],
            ...     'long_window': [20, 30]
            ... }
            >>> results = optimizer.grid_search(param_grid)
            >>> print(results.head())
        """
        # 处理参数网格
        if param_grid is None:
            if auto_generate:
                param_grid = self._auto_generate_param_grid()
            else:
                raise ValueError(
                    "必须提供param_grid或设置auto_generate=True"
                )

        # 生成参数组合
        combinations = self._generate_param_combinations(param_grid)

        # 评估所有组合
        if n_jobs == 1:
            # 串行执行
            results_data = []
            for combo in combinations:
                result = self._evaluate_params(combo)
                results_data.append(result)
        else:
            # 并行执行（如果实现）
            results_data = self._parallel_evaluate(combinations, n_jobs)

        # 转换为DataFrame
        results_df = pd.DataFrame(results_data)

        # 按优化目标排序（降序）
        # 对于max_drawdown，越小越好，所以需要特殊处理
        if self.optimization_target == 'max_drawdown':
            # 过滤掉NaN值，然后升序排列（最小的回撤排在前面）
            results_df = results_df.dropna(subset=[self.optimization_target])
            results_df = results_df.sort_values(
                by=self.optimization_target,
                ascending=True
            )
        else:
            # 其他指标都是越大越好，降序排列
            results_df = results_df.sort_values(
                by=self.optimization_target,
                ascending=False
            )

        # 重置索引
        results_df = results_df.reset_index(drop=True)

        return results_df

    def _auto_generate_param_grid(self) -> Dict[str, List[Any]]:
        """
        自动生成参数网格

        从策略的get_param_space()方法获取参数空间，
        然后生成网格。

        Returns:
            参数网格字典

        Example:
            >>> # 假设策略返回 {'short_window': (3, 20), 'long_window': (20, 100)}
            >>> param_grid = optimizer._auto_generate_param_grid()
            >>> # 可能返回: {'short_window': [3, 12, 20], 'long_window': [20, 60, 100]}
        """
        # 创建临时策略实例获取参数空间
        temp_strategy = self.strategy_class()
        param_space = temp_strategy.get_param_space()

        # 为每个参数生成网格点
        param_grid = {}
        for param_name, (min_val, max_val) in param_space.items():
            # 生成5个均匀分布的点
            grid_points = np.linspace(min_val, max_val, num=5, dtype=int)

            # 确保参数是整数类型
            if isinstance(min_val, int) and isinstance(max_val, int):
                grid_points = [int(p) for p in grid_points]

            param_grid[param_name] = grid_points

        return param_grid

    def _parallel_evaluate(
        self,
        combinations: List[Dict[str, Any]],
        n_jobs: int
    ) -> List[Dict[str, Any]]:
        """
        并行评估参数组合（可选实现）

        Args:
            combinations: 参数组合列表
            n_jobs: 并行任务数

        Returns:
            评估结果列表
        """
        # 这是一个可选功能的简单实现
        # 实际应用中可以使用joblib或multiprocessing

        if n_jobs <= 1:
            # 串行执行
            return [self._evaluate_params(combo) for combo in combinations]

        # 并行执行的简单实现（使用joblib，如果可用）
        try:
            from joblib import Parallel, delayed

            results = Parallel(n_jobs=n_jobs)(
                delayed(self._evaluate_params)(combo)
                for combo in combinations
            )
            return results

        except ImportError:
            # 如果没有joblib，回退到串行执行
            warnings.warn("joblib不可用，使用串行执行")
            return [self._evaluate_params(combo) for combo in combinations]

    def get_best_params(
        self,
        results: pd.DataFrame,
        target: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取最佳参数

        Args:
            results: grid_search返回的结果DataFrame
            target: 优化目标，如果为None则使用实例的optimization_target

        Returns:
            最佳参数字典

        Example:
            >>> best_params = optimizer.get_best_params(results)
            >>> print(best_params)
            {'short_window': 10, 'long_window': 30}
        """
        if target is None:
            target = self.optimization_target

        # 如果是max_drawdown，取最小值；否则取最大值
        if target == 'max_drawdown':
            best_idx = results[target].idxmin()
        else:
            # 过滤NaN值
            valid_results = results.dropna(subset=[target])
            if len(valid_results) == 0:
                raise ValueError(f"没有有效的{target}值")
            best_idx = valid_results[target].idxmax()

        best_params = results.loc[best_idx, 'params']
        return best_params.copy()

    def get_top_n_params(
        self,
        results: pd.DataFrame,
        n: int = 5,
        target: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取前N个最佳参数组合

        Args:
            results: grid_search返回的结果DataFrame
            n: 返回前N个参数
            target: 优化目标，如果为None则使用实例的optimization_target

        Returns:
            包含前N个参数和指标的字典列表

        Example:
            >>> top_5 = optimizer.get_top_n_params(results, n=5)
            >>> for i, params in enumerate(top_5):
            ...     print(f"{i+1}. {params['params']}")
        """
        if target is None:
            target = self.optimization_target

        # 过滤NaN值
        valid_results = results.dropna(subset=[target])

        # 如果是max_drawdown，取最小的n个；否则取最大的n个
        if target == 'max_drawdown':
            top_results = valid_results.nsmallest(n, target)
        else:
            top_results = valid_results.nlargest(n, target)

        # 转换为字典列表
        top_n = top_results.to_dict('records')

        return top_n

    def filter_results(
        self,
        results: pd.DataFrame,
        metric: str,
        min_value: Optional[float] = None,
        max_value: Optional[float] = None
    ) -> pd.DataFrame:
        """
        按指标筛选结果

        Args:
            results: grid_search返回的结果DataFrame
            metric: 筛选指标名
            min_value: 最小值（包含）
            max_value: 最大值（包含）

        Returns:
            筛选后的DataFrame

        Example:
            >>> # 筛选total_return > 0的结果
            >>> filtered = optimizer.filter_results(results, 'total_return', min_value=0)
            >>> # 筛选max_drawdown < 0.2的结果
            >>> filtered = optimizer.filter_results(results, 'max_drawdown', max_value=0.2)
        """
        filtered = results.copy()

        # 过滤NaN值
        filtered = filtered.dropna(subset=[metric])

        # 应用筛选条件
        if min_value is not None:
            filtered = filtered[filtered[metric] >= min_value]

        if max_value is not None:
            filtered = filtered[metric] <= max_value
            filtered = filtered[filtered[metric] <= max_value]

        return filtered

    def __repr__(self) -> str:
        """
        优化器的字符串表示

        Returns:
            优化器的字符串描述
        """
        return (
            f"Optimizer("
            f"strategy={self.strategy_class.__name__}, "
            f"target={self.optimization_target}, "
            f"data_file={self.data_file}"
            f")"
        )
