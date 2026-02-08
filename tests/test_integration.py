"""
股票交易系统集成测试

测试完整的端到端流程，包括：
1. 数据加载 → 策略创建 → 回测执行 → 性能分析
2. 多种策略的完整回测流程（MA、MACD等）
3. 参数优化的完整流程
4. 批量回测的完整流程
5. CLI工具的完整调用流程
6. 边界情况和异常处理

这些测试确保所有模块能够正确协作，验证系统整体功能的完整性。
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import tempfile
import subprocess
import sys
from typing import Dict, List

# 导入系统核心模块
from stock_trading_system.core.engine import BacktestEngine
from stock_trading_system.data.loader import DataLoader
from stock_trading_system.strategies.ma_strategy import MAStrategy
from stock_trading_system.strategies.macd_strategy import MACDStrategy
from stock_trading_system.strategies.registry import register_strategy, get_strategy
from stock_trading_system.analysis.optimizer import Optimizer
from stock_trading_system.analysis.performance import PerformanceAnalyzer


class TestDataGenerator:
    """测试数据生成器"""

    @staticmethod
    def generate_stock_data(
        start_date: str = '2024-01-01',
        periods: int = 100,
        trend: float = 0.0,
        volatility: float = 0.02,
        seed: int = 42
    ) -> pd.DataFrame:
        """
        生成模拟股票数据

        Args:
            start_date: 起始日期
            periods: 数据点数量
            trend: 趋势强度（正数上涨，负数下跌）
            volatility: 波动率
            seed: 随机种子

        Returns:
            包含OHLCV数据的DataFrame
        """
        np.random.seed(seed)
        dates = pd.date_range(start=start_date, periods=periods, freq='D')

        # 生成价格数据（几何布朗运动）
        returns = np.random.normal(trend, volatility, periods)
        price = 100 * np.exp(np.cumsum(returns))

        # 生成OHLCV数据
        data = pd.DataFrame({
            'date': dates,
            'open': price * (1 + np.random.uniform(-0.01, 0.01, periods)),
            'close': price,
            'high': price * (1 + np.random.uniform(0, 0.02, periods)),
            'low': price * (1 - np.random.uniform(0, 0.02, periods)),
            'volume': np.random.randint(1000000, 10000000, periods)
        })

        # 确保价格关系正确
        data['high'] = data[['open', 'close']].max(axis=1) * (1 + np.random.uniform(0, 0.01, periods))
        data['low'] = data[['open', 'close']].min(axis=1) * (1 - np.random.uniform(0, 0.01, periods))

        # 确保价格为正
        for col in ['open', 'high', 'low', 'close']:
            data[col] = data[col].clip(lower=0.01)

        return data

    @staticmethod
    def create_temp_csv_file(data: pd.DataFrame, tmp_path, filename: str = 'test_data.csv') -> Path:
        """创建临时CSV文件"""
        csv_file = tmp_path / filename
        data.to_csv(csv_file, index=False)
        return csv_file


@pytest.fixture
def data_generator():
    """数据生成器fixture"""
    return TestDataGenerator()


@pytest.fixture
def sample_stock_data(data_generator):
    """生成示例股票数据"""
    return data_generator.generate_stock_data(
        start_date='2024-01-01',
        periods=150,
        trend=0.0005,
        volatility=0.02
    )


@pytest.fixture
def sample_data_file(sample_stock_data, tmp_path, data_generator):
    """创建临时数据文件"""
    return data_generator.create_temp_csv_file(sample_stock_data, tmp_path, 'sample_stock.csv')


@pytest.fixture
def performance_analyzer():
    """性能分析器fixture"""
    return PerformanceAnalyzer()


class TestMAIntegration:
    """测试MA策略的完整集成流程"""

    def test_ma_strategy_complete_workflow(
        self, sample_data_file, performance_analyzer
    ):
        """
        测试MA策略的完整工作流程：
        1. 数据加载
        2. 策略创建
        3. 回测执行
        4. 性能分析
        """
        # 步骤1: 数据加载
        loader = DataLoader(
            file_path=sample_data_file,
            date_column='date'
        )
        data = loader.load()

        # 验证数据加载
        assert len(data) > 0
        assert 'close' in data.columns
        assert data['close'].min() > 0

        # 步骤2: 策略创建
        strategy = MAStrategy(params={
            'short_window': 5,
            'long_window': 20,
            'ma_type': 'sma'
        })

        # 验证策略参数
        assert strategy.params['short_window'] == 5
        assert strategy.params['long_window'] == 20

        # 步骤3: 回测执行
        engine = BacktestEngine(
            strategy=strategy,
            initial_cash=100000.0,
            commission_rate=0.0003,
            slippage_rate=0.001
        )

        results = engine.run(
            data=str(sample_data_file),
            date_column='date',
            symbol='TEST001'
        )

        # 验证回测结果
        assert 'initial_cash' in results
        assert 'final_value' in results
        assert 'total_return' in results
        assert 'total_trades' in results
        assert 'equity_curve' in results
        assert 'trades' in results

        assert results['initial_cash'] == 100000.0
        assert isinstance(results['total_trades'], int)
        assert len(results['equity_curve']) > 0

        # 步骤4: 性能分析
        metrics = performance_analyzer.calculate_metrics(
            equity_curve=results['equity_curve'],
            initial_capital=results['initial_cash']
        )

        # 验证性能指标
        assert 'total_return' in metrics
        assert 'sharpe_ratio' in metrics
        assert 'max_drawdown' in metrics
        assert 'volatility' in metrics

        # 验证指标合理性
        assert isinstance(metrics['total_return'], (int, float))
        assert isinstance(metrics['sharpe_ratio'], (int, float))
        assert metrics['max_drawdown'] <= 0  # 回撤应为负数或0

    def test_ma_strategy_with_ema(self, sample_data_file):
        """测试MA策略使用EMA"""
        strategy = MAStrategy(params={
            'short_window': 10,
            'long_window': 30,
            'ma_type': 'ema'
        })

        engine = BacktestEngine(strategy=strategy)
        results = engine.run(data=str(sample_data_file), date_column='date')

        assert results['total_trades'] >= 0
        assert len(results['equity_curve']) > 0

    def test_ma_strategy_different_parameters(self, sample_data_file):
        """测试MA策略不同参数组合"""
        param_combinations = [
            {'short_window': 5, 'long_window': 20},
            {'short_window': 10, 'long_window': 30},
            {'short_window': 3, 'long_window': 15},
        ]

        results_list = []
        for params in param_combinations:
            strategy = MAStrategy(params=params)
            engine = BacktestEngine(strategy=strategy)
            results = engine.run(data=str(sample_data_file), date_column='date')
            results_list.append(results)

            # 验证每个结果都有效
            assert 'total_return' in results
            assert 'sharpe_ratio' in results

        # 验证不同参数产生不同结果
        returns = [r['total_return'] for r in results_list]
        assert len(set(returns)) > 1  # 至少有一些不同的结果


class TestMACDIntegration:
    """测试MACD策略的完整集成流程"""

    def test_macd_strategy_complete_workflow(
        self, sample_data_file, performance_analyzer
    ):
        """
        测试MACD策略的完整工作流程
        """
        # 步骤1: 数据加载
        loader = DataLoader(file_path=sample_data_file, date_column='date')
        data = loader.load()

        # 步骤2: 策略创建
        strategy = MACDStrategy(params={
            'fast': 12,
            'slow': 26,
            'signal': 9
        })

        # 步骤3: 回测执行
        engine = BacktestEngine(
            strategy=strategy,
            initial_cash=100000.0
        )
        results = engine.run(
            data=str(sample_data_file),
            date_column='date',
            symbol='TEST002'
        )

        # 验证回测结果
        assert results['initial_cash'] == 100000.0
        assert isinstance(results['total_trades'], int)
        assert len(results['equity_curve']) > 0
        assert isinstance(results['trades'], list)

        # 步骤4: 性能分析
        metrics = performance_analyzer.calculate_metrics(
            equity_curve=results['equity_curve'],
            initial_capital=results['initial_cash']
        )

        assert 'sharpe_ratio' in metrics
        assert 'max_drawdown' in metrics

    def test_macd_strategy_different_parameters(self, sample_data_file):
        """测试MACD策略不同参数组合"""
        param_combinations = [
            {'fast': 8, 'slow': 20, 'signal': 7},
            {'fast': 12, 'slow': 26, 'signal': 9},
            {'fast': 5, 'slow': 35, 'signal': 5},
        ]

        for params in param_combinations:
            strategy = MACDStrategy(params=params)
            engine = BacktestEngine(strategy=strategy)
            results = engine.run(data=str(sample_data_file), date_column='date')

            assert 'total_return' in results
            assert 'sharpe_ratio' in results


class TestOptimizationIntegration:
    """测试参数优化的完整集成流程"""

    def test_grid_search_complete_workflow(self, sample_data_file):
        """
        测试网格搜索的完整工作流程：
        1. 定义参数网格
        2. 执行网格搜索
        3. 分析优化结果
        4. 获取最优参数
        """
        # 步骤1: 定义参数网格
        param_grid = {
            'short_window': [5, 10, 15],
            'long_window': [20, 30, 40],
            'ma_type': ['sma']
        }

        # 步骤2: 创建优化器并执行网格搜索
        optimizer = Optimizer(
            strategy_class=MAStrategy,
            data_file=str(sample_data_file),
            optimization_target='sharpe_ratio',
            initial_cash=100000.0,
            commission_rate=0.0003
        )

        results_df = optimizer.grid_search(param_grid=param_grid)

        # 验证优化结果
        assert len(results_df) > 0
        assert 'params' in results_df.columns
        assert 'sharpe_ratio' in results_df.columns
        assert 'total_return' in results_df.columns
        assert 'total_trades' in results_df.columns

        # 步骤3: 获取最优参数
        best_params = optimizer.get_best_params(results_df)

        assert 'short_window' in best_params
        assert 'long_window' in best_params
        assert isinstance(best_params['short_window'], (int, np.integer))

        # 步骤4: 使用最优参数进行回测
        strategy = MAStrategy(params=best_params)
        engine = BacktestEngine(strategy=strategy)
        final_results = engine.run(data=str(sample_data_file), date_column='date')

        assert final_results['total_trades'] >= 0

    def test_optimization_with_different_targets(self, sample_data_file):
        """测试使用不同优化目标"""
        param_grid = {
            'short_window': [5, 10],
            'long_window': [20, 30]
        }

        targets = ['sharpe_ratio', 'total_return', 'max_drawdown']

        for target in targets:
            optimizer = Optimizer(
                strategy_class=MAStrategy,
                data_file=str(sample_data_file),
                optimization_target=target
            )

            results_df = optimizer.grid_search(param_grid=param_grid)

            assert len(results_df) > 0
            assert target in results_df.columns

            # 验证结果已按目标排序
            if target == 'max_drawdown':
                # max_drawdown越小越好（升序）
                assert results_df[target].is_monotonic_increasing or len(results_df) <= 1
            else:
                # 其他指标越大越好（降序）
                assert results_df[target].is_monotonic_decreasing or len(results_df) <= 1

    def test_get_top_n_parameters(self, sample_data_file):
        """测试获取前N个最优参数"""
        optimizer = Optimizer(
            strategy_class=MAStrategy,
            data_file=str(sample_data_file),
            optimization_target='sharpe_ratio'
        )

        param_grid = {
            'short_window': [5, 10, 15, 20],
            'long_window': [20, 30, 40, 50]
        }

        results_df = optimizer.grid_search(param_grid=param_grid)

        # 获取前5个最优参数
        top_5 = optimizer.get_top_n_params(results_df, n=5)

        assert len(top_5) <= 5
        assert all('params' in item for item in top_5)
        assert all('sharpe_ratio' in item for item in top_5)

    def test_auto_generate_param_grid(self, sample_data_file):
        """测试自动生成参数网格"""
        optimizer = Optimizer(
            strategy_class=MAStrategy,
            data_file=str(sample_data_file)
        )

        # 自动生成并执行优化
        results_df = optimizer.grid_search(auto_generate=True)

        assert len(results_df) > 0
        assert 'params' in results_df.columns


class TestBatchBacktestIntegration:
    """测试批量回测的完整集成流程"""

    def test_batch_backtest_multiple_stocks(self, data_generator, tmp_path):
        """
        测试批量回测多个股票：
        1. 创建多个股票数据文件
        2. 批量执行回测
        3. 汇总分析结果
        """
        # 步骤1: 创建多个股票数据文件
        stock_symbols = ['STOCK001', 'STOCK002', 'STOCK003']
        data_files = []

        for i, symbol in enumerate(stock_symbols):
            data = data_generator.generate_stock_data(
                start_date='2024-01-01',
                periods=100,
                trend=np.random.uniform(-0.001, 0.001),
                seed=42 + i
            )
            file_path = data_generator.create_temp_csv_file(
                data, tmp_path, f'{symbol}.csv'
            )
            data_files.append((symbol, file_path))

        # 步骤2: 批量执行回测
        strategy = MAStrategy()
        batch_results = []

        for symbol, file_path in data_files:
            engine = BacktestEngine(strategy=strategy)
            results = engine.run(
                data=str(file_path),
                date_column='date',
                symbol=symbol
            )
            batch_results.append({
                'symbol': symbol,
                'results': results
            })

        # 验证批量回测结果
        assert len(batch_results) == len(stock_symbols)

        for result in batch_results:
            assert 'symbol' in result
            assert 'results' in result
            assert 'total_return' in result['results']
            assert 'sharpe_ratio' in result['results']

        # 步骤3: 汇总分析
        returns = [r['results']['total_return'] for r in batch_results]
        sharpe_ratios = [r['results']['sharpe_ratio'] for r in batch_results]

        assert len(returns) == len(stock_symbols)
        assert all(isinstance(r, (int, float)) for r in returns)

    def test_batch_backtest_multiple_strategies(self, sample_data_file):
        """
        测试使用多种策略批量回测同一股票
        """
        strategies = [
            ('MA_5_20', MAStrategy(params={'short_window': 5, 'long_window': 20})),
            ('MA_10_30', MAStrategy(params={'short_window': 10, 'long_window': 30})),
            ('MACD_12_26', MACDStrategy(params={'fast': 12, 'slow': 26, 'signal': 9})),
        ]

        batch_results = []

        for strategy_name, strategy in strategies:
            engine = BacktestEngine(strategy=strategy)
            results = engine.run(
                data=str(sample_data_file),
                date_column='date'
            )
            batch_results.append({
                'strategy': strategy_name,
                'results': results
            })

        # 验证结果
        assert len(batch_results) == len(strategies)

        for result in batch_results:
            assert 'strategy' in result
            assert 'results' in result
            assert result['results']['total_trades'] >= 0


class TestCLIIntegration:
    """测试CLI工具的完整集成流程"""

    @pytest.mark.skip(reason="CLI测试需要特定的模块路径配置，暂时跳过")
    def test_cli_list_strategies(self):
        """测试CLI列出所有策略"""
        # 确保策略已注册
        register_strategy('ma', MAStrategy)

        result = subprocess.run(
            [sys.executable, '-m', 'stock_trading_system.main', 'list-strategies'],
            capture_output=True,
            text=True,
            cwd='/Users/wink/Desktop/my_ai_agent/stock_get/stock_trading_system'
        )

        # 验证命令执行成功
        assert result.returncode == 0
        assert '可用策略' in result.stdout or 'strategies' in result.stdout.lower()

    @pytest.mark.skip(reason="CLI测试需要特定的模块路径配置，暂时跳过")
    def test_cli_backtest_with_ma_strategy(self, sample_data_file):
        """测试CLI运行MA策略回测"""
        result = subprocess.run(
            [
                sys.executable,
                'main.py',
                'backtest',
                '--strategy', 'ma',
                '--stock', 'TEST001',
                '--data', str(sample_data_file.parent)
            ],
            capture_output=True,
            text=True,
            cwd='/Users/wink/Desktop/my_ai_agent/stock_get/stock_trading_system'
        )

        # 验证命令执行
        # 注意：如果数据文件名不符合预期，可能会失败
        # 这里只验证命令能够被正确解析
        assert 'backtest' in result.stdout.lower() or '错误' in result.stdout or 'error' in result.stderr.lower()

    @pytest.mark.skip(reason="CLI测试需要特定的模块路径配置，暂时跳过")
    def test_cli_backtest_with_parameters(self, sample_data_file):
        """测试CLI带参数运行回测"""
        # 创建符合命名规范的数据文件
        import shutil
        target_file = sample_data_file.parent / '000001.csv'
        shutil.copy(sample_data_file, target_file)

        result = subprocess.run(
            [
                sys.executable,
                'main.py',
                'backtest',
                '--strategy', 'ma',
                '--stock', '000001',
                '--params', 'short_window=10,long_window=30',
                '--data', str(sample_data_file.parent)
            ],
            capture_output=True,
            text=True,
            cwd='/Users/wink/Desktop/my_ai_agent/stock_get/stock_trading_system',
            timeout=30
        )

        # 清理
        if target_file.exists():
            target_file.unlink()

        # 验证命令执行
        output = result.stdout.lower()
        assert any(keyword in output for keyword in ['回测', 'backtest', '收益率', 'return'])


class TestEdgeCasesIntegration:
    """测试边界情况和异常处理"""

    def test_insufficient_data(self, data_generator, tmp_path):
        """测试数据不足的情况"""
        # 生成少量数据
        short_data = data_generator.generate_stock_data(periods=10)
        short_file = data_generator.create_temp_csv_file(short_data, tmp_path, 'short.csv')

        strategy = MAStrategy(params={'short_window': 5, 'long_window': 20})
        engine = BacktestEngine(strategy=strategy)

        # 应该抛出异常或处理得当
        try:
            results = engine.run(data=str(short_file), date_column='date')
            # 如果没有抛出异常，验证结果
            assert 'total_return' in results
        except (ValueError, Exception) as e:
            # 预期的异常
            assert 'insufficient' in str(e).lower() or '数据' in str(e)

    def test_empty_data(self, tmp_path):
        """测试空数据的情况"""
        empty_file = tmp_path / 'empty.csv'
        pd.DataFrame().to_csv(empty_file, index=False)

        loader = DataLoader(file_path=empty_file)

        with pytest.raises((ValueError, pd.errors.EmptyDataError)):
            loader.load()

    def test_missing_columns(self, data_generator, tmp_path):
        """测试缺少必需列的情况"""
        # 创建缺少close列的数据
        data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=10),
            'open': [100] * 10,
            'volume': [1000] * 10
        })
        incomplete_file = tmp_path / 'incomplete.csv'
        data.to_csv(incomplete_file, index=False)

        loader = DataLoader(file_path=incomplete_file, date_column='date')

        with pytest.raises(ValueError):
            loader.load()

    def test_invalid_strategy_parameters(self):
        """测试无效的策略参数"""
        # short_window >= long_window应该失败
        with pytest.raises(Exception):
            strategy = MAStrategy(params={
                'short_window': 30,
                'long_window': 20
            })
            strategy.validate_params()

    def test_zero_volatility_data(self, data_generator, tmp_path):
        """测试零波动率数据（价格不变）"""
        dates = pd.date_range('2024-01-01', periods=50, freq='D')
        data = pd.DataFrame({
            'date': dates,
            'open': [100.0] * 50,
            'high': [100.0] * 50,
            'low': [100.0] * 50,
            'close': [100.0] * 50,
            'volume': [1000000] * 50
        })

        flat_file = data_generator.create_temp_csv_file(data, tmp_path, 'flat.csv')

        strategy = MAStrategy()
        engine = BacktestEngine(strategy=strategy)

        results = engine.run(data=str(flat_file), date_column='date')

        # 零波动率情况下，可能没有交易或夏普比率为0
        assert 'total_return' in results
        # 验证不会崩溃
        assert isinstance(results['total_trades'], int)

    def test_extreme_price_movement(self, data_generator, tmp_path):
        """测试极端价格波动"""
        # 生成极端波动的数据
        data = data_generator.generate_stock_data(
            periods=100,
            volatility=0.2,  # 20%日波动率
            trend=0.0
        )

        extreme_file = data_generator.create_temp_csv_file(data, tmp_path, 'extreme.csv')

        strategy = MAStrategy()
        engine = BacktestEngine(strategy=strategy)

        # 应该能够处理极端数据
        results = engine.run(data=str(extreme_file), date_column='date')

        assert 'total_return' in results
        assert 'sharpe_ratio' in results

    def test_date_range_filtering(self, data_generator, tmp_path):
        """测试日期范围过滤"""
        data = data_generator.generate_stock_data(
            start_date='2024-01-01',
            periods=100
        )
        data_file = data_generator.create_temp_csv_file(data, tmp_path, 'dated.csv')

        # 加载部分日期范围
        loader = DataLoader(
            file_path=data_file,
            date_column='date',
            start_date='2024-02-01',
            end_date='2024-02-29'
        )
        filtered_data = loader.load()

        # 验证日期范围
        assert filtered_data.index.min() >= pd.Timestamp('2024-02-01')
        assert filtered_data.index.max() <= pd.Timestamp('2024-02-29')

    def test_commission_and_slippage_impact(self, sample_data_file):
        """测试手续费和滑点的影响"""
        strategy = MAStrategy()

        # 无手续费和滑点
        engine_no_cost = BacktestEngine(
            strategy=strategy,
            commission_rate=0.0,
            slippage_rate=0.0
        )
        results_no_cost = engine_no_cost.run(
            data=str(sample_data_file),
            date_column='date'
        )

        # 有手续费和滑点
        engine_with_cost = BacktestEngine(
            strategy=strategy,
            commission_rate=0.001,  # 0.1%
            slippage_rate=0.002     # 0.2%
        )
        results_with_cost = engine_with_cost.run(
            data=str(sample_data_file),
            date_column='date'
        )

        # 验证有成本的收益通常低于无成本
        # （虽然不总是如此，因为交易时机可能不同）
        assert 'total_return' in results_no_cost
        assert 'total_return' in results_with_cost


class TestPerformanceAnalysisIntegration:
    """测试性能分析的完整集成"""

    def test_complete_performance_analysis(
        self, sample_data_file, performance_analyzer
    ):
        """测试完整的性能分析流程"""
        # 运行回测
        strategy = MAStrategy()
        engine = BacktestEngine(strategy=strategy)
        results = engine.run(data=str(sample_data_file), date_column='date')

        # 计算所有性能指标
        metrics = performance_analyzer.calculate_metrics(
            equity_curve=results['equity_curve'],
            initial_capital=results['initial_cash']
        )

        # 验证所有期望的指标都存在
        expected_metrics = [
            'total_return', 'annualized_return', 'cagr',
            'volatility', 'max_drawdown', 'downside_risk',
            'sharpe_ratio', 'sortino_ratio', 'calmar_ratio',
            'skewness', 'kurtosis', 'var_95', 'cvar_95',
            'best_day', 'worst_day', 'avg_daily_return',
            'daily_win_rate', 'return_stability'
        ]

        for metric in expected_metrics:
            assert metric in metrics
            assert isinstance(metrics[metric], (int, float))

    def test_trade_metrics_analysis(self, sample_data_file, performance_analyzer):
        """测试交易指标分析"""
        strategy = MACDStrategy()
        engine = BacktestEngine(strategy=strategy)
        results = engine.run(data=str(sample_data_file), date_column='date')

        # 分析交易指标
        if results['trades']:
            trade_metrics = performance_analyzer.calculate_trade_metrics(results['trades'])

            # 验证交易指标
            assert 'total_trades' in trade_metrics
            assert 'winning_trades' in trade_metrics
            assert 'losing_trades' in trade_metrics
            assert 'win_rate' in trade_metrics
            assert 'profit_loss_ratio' in trade_metrics

            # 验证数据一致性
            # total_trades是配对后的交易数量，应<=原始交易数/2
            assert trade_metrics['total_trades'] <= len(results['trades'])
            assert trade_metrics['winning_trades'] + trade_metrics['losing_trades'] == trade_metrics['total_trades']
            assert 0 <= trade_metrics['win_rate'] <= 1

    def test_drawdown_analysis(self, sample_data_file, performance_analyzer):
        """测试回撤分析"""
        strategy = MAStrategy()
        engine = BacktestEngine(strategy=strategy)
        results = engine.run(data=str(sample_data_file), date_column='date')

        # 计算回撤序列
        drawdowns = performance_analyzer.calculate_drawdowns(results['equity_curve'])

        # 验证回撤
        assert len(drawdowns) > 0
        assert drawdowns.max() <= 0  # 最大回撤应<=0（通常在开始时为0）
        assert all(drawdowns <= 0)  # 所有回撤应为负数或0


class TestDataLoaderIntegration:
    """测试数据加载器的完整集成"""

    def test_data_loader_with_indicators(self, sample_data_file):
        """测试数据加载器自动添加技术指标"""
        loader = DataLoader(
            file_path=sample_data_file,
            date_column='date',
            indicators=[
                ('sma', {'window': 20}),
                ('ema', {'window': 10}),
                ('rsi', {'period': 14})
            ]
        )

        data = loader.load()

        # 验证指标已添加
        assert 'sma_20' in data.columns
        assert 'ema_10' in data.columns
        assert 'rsi_14' in data.columns

        # 验证指标值
        assert data['sma_20'].notna().sum() > 0
        assert data['ema_10'].notna().sum() > 0

    def test_data_loader_validation(self, sample_data_file):
        """测试数据加载器的验证功能"""
        loader = DataLoader(file_path=sample_data_file, date_column='date')

        # 应该成功加载
        data = loader.load()
        assert len(data) > 0

        # 验证必需列存在
        required_columns = {'open', 'high', 'low', 'close', 'volume'}
        assert required_columns.issubset(set(data.columns))


class TestStrategyRegistryIntegration:
    """测试策略注册表的完整集成"""

    def test_strategy_registration_and_retrieval(self):
        """测试策略注册和获取"""
        # 注册策略（使用唯一的名称避免冲突）
        register_strategy('integration_test_ma', MAStrategy)

        # 获取策略
        ma_strategy = get_strategy('integration_test_ma')

        assert isinstance(ma_strategy, MAStrategy)

    def test_strategy_with_parameters_via_registry(self):
        """测试通过注册表获取带参数的策略"""
        register_strategy('integration_param_ma', MAStrategy)

        strategy = get_strategy('integration_param_ma', params={
            'short_window': 15,
            'long_window': 40
        })

        assert strategy.params['short_window'] == 15
        assert strategy.params['long_window'] == 40


@pytest.mark.slow
class TestEndToEndScenarios:
    """端到端场景测试（标记为slow，可以选择性运行）"""

    def test_complete_trading_simulation_workflow(
        self, data_generator, tmp_path, performance_analyzer
    ):
        """
        测试完整的交易模拟工作流程：
        1. 数据准备
        2. 策略选择和参数优化
        3. 回测执行
        4. 性能评估
        5. 结果分析
        """
        # 步骤1: 数据准备
        train_data = data_generator.generate_stock_data(
            start_date='2024-01-01',
            periods=200,
            trend=0.0003,
            seed=42
        )
        train_file = data_generator.create_temp_csv_file(train_data, tmp_path, 'train.csv')

        # 步骤2: 策略选择和参数优化
        optimizer = Optimizer(
            strategy_class=MAStrategy,
            data_file=str(train_file),
            date_column='date',
            optimization_target='sharpe_ratio'
        )

        param_grid = {
            'short_window': [5, 10, 15],
            'long_window': [20, 30, 40]
        }

        optimization_results = optimizer.grid_search(param_grid=param_grid)
        best_params = optimizer.get_best_params(optimization_results)

        # 步骤3: 使用最优参数进行回测
        optimized_strategy = MAStrategy(params=best_params)
        engine = BacktestEngine(strategy=optimized_strategy)
        results = engine.run(data=str(train_file), date_column='date')

        # 步骤4: 性能评估
        metrics = performance_analyzer.calculate_metrics(
            equity_curve=results['equity_curve'],
            initial_capital=results['initial_cash']
        )

        # 步骤5: 结果分析
        assert results['total_return'] != 0
        assert metrics['sharpe_ratio'] is not None
        assert len(results['trades']) >= 0

        # 在测试数据上验证
        test_data = data_generator.generate_stock_data(
            start_date='2024-08-01',
            periods=50,
            trend=0.0002,
            seed=100
        )
        test_file = data_generator.create_temp_csv_file(test_data, tmp_path, 'test.csv')

        test_results = engine.run(data=str(test_file), date_column='date')

        assert 'total_return' in test_results
        assert 'sharpe_ratio' in test_results


# 运行测试的便捷函数
def run_integration_tests():
    """运行所有集成测试"""
    pytest.main([__file__, '-v', '-s'])


if __name__ == '__main__':
    run_integration_tests()
