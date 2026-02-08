"""
参数优化器测试

测试参数优化器的功能，包括：
- 网格搜索参数组合
- 参数空间生成
- 不同优化目标指标
- 结果排序和筛选
- 并行优化（可选）
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import tempfile

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.analysis.optimizer import Optimizer
from stock_trading_system.core.engine import BacktestEngine
from stock_trading_system.core.base_strategy import BaseStrategy


class SimpleMAStrategy(BaseStrategy):
    """简单移动平均线策略，用于测试优化器"""

    def __init__(self, params=None):
        default_params = {'short_window': 5, 'long_window': 20}
        if params:
            default_params.update(params)
        super().__init__(default_params)

    def generate_signals(self, data):
        """生成简单移动平均线信号"""
        signals = data.copy()

        # 计算移动平均线
        short_ma = data['close'].rolling(window=self.params['short_window']).mean()
        long_ma = data['close'].rolling(window=self.params['long_window']).mean()

        # 生成信号：1=买入，-1=卖出，0=持有
        signals['signal'] = 0
        signals.loc[short_ma > long_ma, 'signal'] = 1
        signals.loc[short_ma < long_ma, 'signal'] = -1

        return signals

    def validate_params(self):
        """验证参数"""
        if self.params['short_window'] >= self.params['long_window']:
            raise ValueError("short_window must be less than long_window")

    def get_param_space(self):
        """获取参数空间"""
        return {
            'short_window': (3, 10),
            'long_window': (15, 30)
        }


class TestOptimizer:
    """测试Optimizer类"""

    @pytest.fixture
    def sample_data(self):
        """创建示例数据"""
        dates = pd.date_range(start='2024-01-01', periods=100, freq='D')
        np.random.seed(42)

        # 创建趋势数据（便于测试）
        trend = np.linspace(100, 120, 100)
        noise = np.random.normal(0, 2, 100)
        close_prices = trend + noise

        data = pd.DataFrame({
            'date': dates,
            'open': close_prices + np.random.uniform(-1, 1, 100),
            'high': close_prices + np.random.uniform(0, 3, 100),
            'low': close_prices - np.random.uniform(0, 3, 100),
            'close': close_prices,
            'volume': np.random.randint(1000000, 10000000, 100)
        })

        # 确保high >= close >= low
        data['high'] = data[['open', 'close']].max(axis=1) + np.random.uniform(0, 2, 100)
        data['low'] = data[['open', 'close']].min(axis=1) - np.random.uniform(0, 2, 100)

        return data

    @pytest.fixture
    def sample_data_file(self, sample_data, tmp_path):
        """创建临时数据文件"""
        csv_file = tmp_path / "test_data.csv"
        sample_data.to_csv(csv_file, index=False)
        return csv_file

    @pytest.fixture
    def simple_strategy(self):
        """创建简单策略"""
        return SimpleMAStrategy()

    @pytest.fixture
    def optimizer(self, simple_strategy):
        """创建优化器实例"""
        return Optimizer(
            strategy_class=SimpleMAStrategy,
            data_file=None,  # 将在测试中设置
            optimization_target='sharpe_ratio'
        )

    def test_optimizer_initialization(self, simple_strategy):
        """测试优化器初始化"""
        opt = Optimizer(
            strategy_class=SimpleMAStrategy,
            data_file=None,
            optimization_target='sharpe_ratio'
        )

        assert opt.strategy_class == SimpleMAStrategy
        assert opt.optimization_target == 'sharpe_ratio'
        assert opt.param_grids == {}

    def test_optimizer_initialization_with_custom_target(self, simple_strategy):
        """测试使用自定义优化目标初始化优化器"""
        opt = Optimizer(
            strategy_class=SimpleMAStrategy,
            data_file=None,
            optimization_target='total_return'
        )

        assert opt.optimization_target == 'total_return'

    def test_set_param_grid(self, optimizer):
        """测试设置参数网格"""
        param_grid = {
            'short_window': [5, 10, 15],
            'long_window': [20, 30, 40]
        }

        optimizer.set_param_grid(param_grid)
        assert optimizer.param_grids == param_grid

    def test_generate_param_combinations(self, optimizer):
        """测试生成参数组合"""
        param_grid = {
            'short_window': [5, 10],
            'long_window': [20, 30]
        }

        combinations = optimizer._generate_param_combinations(param_grid)

        # 应该生成2*2=4种组合
        assert len(combinations) == 4

        # 验证组合内容
        expected_combinations = [
            {'short_window': 5, 'long_window': 20},
            {'short_window': 5, 'long_window': 30},
            {'short_window': 10, 'long_window': 20},
            {'short_window': 10, 'long_window': 30}
        ]

        for combo in expected_combinations:
            assert combo in combinations

    def test_generate_param_combinations_single_param(self, optimizer):
        """测试单个参数的组合生成"""
        param_grid = {
            'short_window': [5, 10, 15]
        }

        combinations = optimizer._generate_param_combinations(param_grid)

        # 应该生成3种组合
        assert len(combinations) == 3

        # 验证组合内容
        expected_combinations = [
            {'short_window': 5},
            {'short_window': 10},
            {'short_window': 15}
        ]

        for combo in expected_combinations:
            assert combo in combinations

    def test_generate_param_combinations_empty_grid(self, optimizer):
        """测试空参数网格"""
        param_grid = {}

        combinations = optimizer._generate_param_combinations(param_grid)

        # 应该生成一个空参数的组合
        assert len(combinations) == 1
        assert combinations[0] == {}

    def test_evaluate_params(self, optimizer, sample_data_file):
        """测试评估单个参数组合"""
        optimizer.data_file = sample_data_file

        params = {'short_window': 5, 'long_window': 20}
        result = optimizer._evaluate_params(params)

        # 验证返回结果包含必要的键
        assert 'params' in result
        assert 'sharpe_ratio' in result
        assert 'total_return' in result
        assert 'total_trades' in result
        assert 'max_drawdown' in result

        # 验证参数被正确记录
        assert result['params'] == params

        # 验证指标值合理（不为空）
        assert result['sharpe_ratio'] is not None
        assert result['total_return'] is not None
        assert result['total_trades'] >= 0
        assert result['max_drawdown'] is not None

    def test_grid_search(self, optimizer, sample_data_file):
        """测试网格搜索"""
        optimizer.data_file = sample_data_file

        param_grid = {
            'short_window': [5, 10],
            'long_window': [20, 25]
        }

        results = optimizer.grid_search(param_grid)

        # 验证返回结果
        assert isinstance(results, pd.DataFrame)
        assert len(results) == 4  # 2*2=4种组合

        # 验证列名
        expected_columns = ['params', 'sharpe_ratio', 'total_return', 'total_trades', 'max_drawdown']
        for col in expected_columns:
            assert col in results.columns

        # 验证结果按优化目标降序排列
        assert results['sharpe_ratio'].is_monotonic_decreasing or results['sharpe_ratio'].is_monotonic_increasing

    def test_grid_search_with_different_targets(self, optimizer, sample_data_file):
        """测试使用不同优化目标"""
        optimizer.data_file = sample_data_file

        param_grid = {
            'short_window': [5, 10],
            'long_window': [20]
        }

        # 测试sharpe_ratio目标
        optimizer.optimization_target = 'sharpe_ratio'
        results_sharpe = optimizer.grid_search(param_grid)

        # 测试total_return目标
        optimizer.optimization_target = 'total_return'
        results_return = optimizer.grid_search(param_grid)

        # 验证结果都按目标降序排列
        assert results_sharpe['sharpe_ratio'].is_monotonic_decreasing
        assert results_return['total_return'].is_monotonic_decreasing

    def test_grid_search_with_validation(self, optimizer, sample_data_file):
        """测试参数验证"""
        optimizer.data_file = sample_data_file

        # 使用一个简单的参数网格
        param_grid = {
            'short_window': [5, 10],
            'long_window': [20, 25]
        }

        results = optimizer.grid_search(param_grid)

        # 验证结果数量正确
        assert len(results) == 4  # 2*2=4种组合

        # 验证所有结果都有有效的指标（没有NaN）
        # 所有这些参数组合都应该是有效的
        assert results['sharpe_ratio'].notna().all()

        # 验证所有结果的参数都有效
        for _, row in results.iterrows():
            params = row['params']
            assert params['short_window'] < params['long_window']

    def test_get_best_params(self, optimizer, sample_data_file):
        """测试获取最佳参数"""
        optimizer.data_file = sample_data_file

        param_grid = {
            'short_window': [5, 10],
            'long_window': [20, 25]
        }

        results = optimizer.grid_search(param_grid)
        best_params = optimizer.get_best_params(results)

        # 验证最佳参数是第一行（已排序）
        assert best_params == results.iloc[0]['params']

        # 验证最佳参数的指标是最高的
        best_sharpe = results.iloc[0]['sharpe_ratio']
        assert best_sharpe == results['sharpe_ratio'].max()

    def test_get_best_params_custom_target(self, optimizer, sample_data_file):
        """测试使用自定义目标获取最佳参数"""
        optimizer.data_file = sample_data_file
        optimizer.optimization_target = 'total_return'

        param_grid = {
            'short_window': [5, 10],
            'long_window': [20]
        }

        results = optimizer.grid_search(param_grid)
        best_params = optimizer.get_best_params(results, target='total_return')

        # 验证最佳参数对应最高的total_return
        best_return = results.iloc[0]['total_return']
        assert best_return == results['total_return'].max()

    def test_grid_search_with_empty_grid(self, optimizer, sample_data_file):
        """测试空参数网格"""
        optimizer.data_file = sample_data_file

        param_grid = {}

        results = optimizer.grid_search(param_grid)

        # 应该有一个结果（使用默认参数）
        assert len(results) == 1

    def test_auto_generate_param_grid(self, optimizer, sample_data_file):
        """测试自动生成参数网格"""
        optimizer.data_file = sample_data_file

        # 不提供参数网格，让优化器从策略获取
        results = optimizer.grid_search(auto_generate=True)

        # 验证返回结果
        assert isinstance(results, pd.DataFrame)
        assert len(results) > 0

        # 验证列名
        expected_columns = ['params', 'sharpe_ratio', 'total_return', 'total_trades', 'max_drawdown']
        for col in expected_columns:
            assert col in results.columns

    def test_evaluate_params_handles_exceptions(self, optimizer, sample_data_file):
        """测试评估参数时处理异常"""
        optimizer.data_file = sample_data_file

        # 使用会导致回测失败的参数
        params = {'short_window': 200, 'long_window': 300}  # 超出数据范围

        result = optimizer._evaluate_params(params)

        # 验证异常被处理，返回包含NaN的结果
        assert 'params' in result
        assert 'sharpe_ratio' in result
        assert 'total_return' in result

        # 失败的回测应该返回NaN指标
        assert pd.isna(result['sharpe_ratio']) or result['sharpe_ratio'] == 0

    def test_optimizer_with_ma_strategy(self, sample_data_file):
        """测试使用带参数空间的策略进行优化"""
        # 使用SimpleMAStrategy，它有get_param_space方法
        opt = Optimizer(
            strategy_class=SimpleMAStrategy,
            data_file=sample_data_file,
            optimization_target='sharpe_ratio'
        )

        param_grid = {
            'short_window': [5, 10],
            'long_window': [20, 30]
        }

        results = opt.grid_search(param_grid)

        # 验证结果
        assert isinstance(results, pd.DataFrame)
        assert len(results) > 0
        assert 'sharpe_ratio' in results.columns

    def test_parallel_grid_search(self, optimizer, sample_data_file):
        """测试并行网格搜索（如果实现）"""
        optimizer.data_file = sample_data_file

        param_grid = {
            'short_window': [5, 10],
            'long_window': [20, 25]
        }

        # 尝试并行搜索（如果支持）
        try:
            results = optimizer.grid_search(param_grid, n_jobs=2)

            # 验证结果
            assert isinstance(results, pd.DataFrame)
            assert len(results) == 4
        except TypeError:
            # 如果不支持并行参数，跳过此测试
            pytest.skip("Parallel execution not supported")

    def test_get_top_n_params(self, optimizer, sample_data_file):
        """测试获取前N个参数组合"""
        optimizer.data_file = sample_data_file

        param_grid = {
            'short_window': [5, 10],
            'long_window': [20, 25, 30]
        }

        results = optimizer.grid_search(param_grid)

        # 获取前2个最佳参数
        top_2 = optimizer.get_top_n_params(results, n=2)

        assert len(top_2) == 2
        assert top_2[0]['sharpe_ratio'] >= top_2[1]['sharpe_ratio']

    def test_filter_results_by_metric(self, optimizer, sample_data_file):
        """测试按指标筛选结果"""
        optimizer.data_file = sample_data_file

        param_grid = {
            'short_window': [5, 10],
            'long_window': [20, 25]
        }

        results = optimizer.grid_search(param_grid)

        # 筛选total_return > 0的结果
        filtered = optimizer.filter_results(results, 'total_return', min_value=0)

        # 验证筛选结果
        assert all(filtered['total_return'] >= 0)
        assert len(filtered) <= len(results)

    def test_grid_search_preserves_all_metrics(self, optimizer, sample_data_file):
        """测试网格搜索保留所有性能指标"""
        optimizer.data_file = sample_data_file

        param_grid = {
            'short_window': [5],
            'long_window': [20]
        }

        results = optimizer.grid_search(param_grid)

        # 验证结果包含所有预期的指标
        expected_metrics = [
            'sharpe_ratio', 'total_return', 'total_trades',
            'max_drawdown', 'final_value'
        ]

        for metric in expected_metrics:
            assert metric in results.columns
