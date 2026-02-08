"""
性能分析测试

测试PerformanceAnalyzer类的所有功能。
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path

from stock_trading_system.analysis.performance import PerformanceAnalyzer


class TestPerformanceAnalyzer:
    """测试PerformanceAnalyzer类"""

    @pytest.fixture
    def sample_equity_curve(self):
        """创建示例净值曲线"""
        dates = pd.date_range(start='2024-01-01', periods=100, freq='D')
        # 创建一个有波动的净值曲线
        np.random.seed(42)
        values = np.cumsum(np.random.randn(100) * 100) + 100000
        return pd.Series(values, index=dates, name='value')

    @pytest.fixture
    def sample_trades(self):
        """创建示例交易记录"""
        return [
            {
                'date': pd.Timestamp('2024-01-05'),
                'symbol': 'STOCK',
                'action': 'buy',
                'quantity': 100,
                'price': 100.0,
                'commission': 30.0
            },
            {
                'date': pd.Timestamp('2024-01-10'),
                'symbol': 'STOCK',
                'action': 'sell',
                'quantity': 100,
                'price': 110.0,
                'commission': 33.0
            },
            {
                'date': pd.Timestamp('2024-01-15'),
                'symbol': 'STOCK',
                'action': 'buy',
                'quantity': 100,
                'price': 105.0,
                'commission': 31.5
            },
            {
                'date': pd.Timestamp('2024-01-20'),
                'symbol': 'STOCK',
                'action': 'sell',
                'quantity': 100,
                'price': 95.0,
                'commission': 28.5
            },
            {
                'date': pd.Timestamp('2024-01-25'),
                'symbol': 'STOCK',
                'action': 'buy',
                'quantity': 100,
                'price': 98.0,
                'commission': 29.4
            },
            {
                'date': pd.Timestamp('2024-01-30'),
                'symbol': 'STOCK',
                'action': 'sell',
                'quantity': 100,
                'price': 115.0,
                'commission': 34.5
            }
        ]

    @pytest.fixture
    def analyzer(self):
        """创建PerformanceAnalyzer实例"""
        return PerformanceAnalyzer()

    def test_initialization(self, analyzer):
        """测试初始化"""
        assert analyzer is not None
        assert hasattr(analyzer, 'calculate_metrics')
        assert hasattr(analyzer, 'calculate_drawdowns')
        assert hasattr(analyzer, 'calculate_trade_metrics')

    def test_calculate_metrics_basic(self, analyzer, sample_equity_curve):
        """测试基本性能指标计算"""
        metrics = analyzer.calculate_metrics(
            equity_curve=sample_equity_curve,
            initial_capital=100000.0
        )

        # 检查基本指标存在
        assert 'total_return' in metrics
        assert 'annualized_return' in metrics
        assert 'cagr' in metrics
        assert 'volatility' in metrics
        assert 'max_drawdown' in metrics
        assert 'sharpe_ratio' in metrics
        assert 'calmar_ratio' in metrics
        assert 'sortino_ratio' in metrics

        # 检查数据类型
        assert isinstance(metrics['total_return'], float)
        assert isinstance(metrics['annualized_return'], float)
        assert isinstance(metrics['cagr'], float)
        assert isinstance(metrics['volatility'], float)
        assert isinstance(metrics['max_drawdown'], float)
        assert isinstance(metrics['sharpe_ratio'], (float, type(None)))

    def test_calculate_metrics_values(self, analyzer, sample_equity_curve):
        """测试性能指标的计算值"""
        metrics = analyzer.calculate_metrics(
            equity_curve=sample_equity_curve,
            initial_capital=100000.0
        )

        # 总收益率应该是正值或负值
        assert -1 < metrics['total_return'] < 10

        # 波动率应该是非负数
        assert metrics['volatility'] >= 0

        # 最大回撤应该是负数或0
        assert metrics['max_drawdown'] <= 0

    def test_calculate_drawdowns(self, analyzer, sample_equity_curve):
        """测试回撤序列计算"""
        drawdowns = analyzer.calculate_drawdowns(sample_equity_curve)

        # 检查返回类型
        assert isinstance(drawdowns, pd.Series)

        # 检查长度
        assert len(drawdowns) == len(sample_equity_curve)

        # 检查所有回撤都是非正数
        assert (drawdowns <= 0).all()

        # 第一个值应该是0
        assert drawdowns.iloc[0] == 0

    def test_calculate_drawdowns_extreme(self, analyzer):
        """测试极端情况下的回撤计算"""
        # 单点净值曲线
        single_point = pd.Series([100000], index=[pd.Timestamp('2024-01-01')])
        drawdowns = analyzer.calculate_drawdowns(single_point)
        assert len(drawdowns) == 1
        assert drawdowns.iloc[0] == 0

        # 递增序列
        dates = pd.date_range('2024-01-01', periods=10)
        increasing = pd.Series(range(100000, 110000, 1000), index=dates)
        drawdowns = analyzer.calculate_drawdowns(increasing)
        assert (drawdowns == 0).all()

    def test_calculate_trade_metrics(self, analyzer, sample_trades):
        """测试交易指标计算"""
        metrics = analyzer.calculate_trade_metrics(sample_trades)

        # 检查基本指标
        assert 'total_trades' in metrics
        assert 'winning_trades' in metrics
        assert 'losing_trades' in metrics
        assert 'win_rate' in metrics
        assert 'profit_loss_ratio' in metrics
        assert 'avg_profit' in metrics
        assert 'avg_loss' in metrics
        assert 'avg_holding_days' in metrics

        # 检查值
        assert metrics['total_trades'] == 3  # 3对买卖
        assert metrics['winning_trades'] == 2  # 第1和第3笔盈利
        assert metrics['losing_trades'] == 1  # 第2笔亏损
        assert 0 <= metrics['win_rate'] <= 1
        assert metrics['avg_profit'] > 0
        assert metrics['avg_loss'] < 0

    def test_calculate_trade_metrics_empty(self, analyzer):
        """测试空交易列表"""
        metrics = analyzer.calculate_trade_metrics([])

        assert metrics['total_trades'] == 0
        assert metrics['winning_trades'] == 0
        assert metrics['losing_trades'] == 0
        assert metrics['win_rate'] == 0.0
        assert metrics['profit_loss_ratio'] == 0.0

    def test_calculate_trade_metrics_all_winning(self, analyzer):
        """测试全部盈利的交易"""
        trades = [
            {
                'date': pd.Timestamp('2024-01-05'),
                'symbol': 'STOCK',
                'action': 'buy',
                'quantity': 100,
                'price': 100.0,
                'commission': 30.0
            },
            {
                'date': pd.Timestamp('2024-01-10'),
                'symbol': 'STOCK',
                'action': 'sell',
                'quantity': 100,
                'price': 110.0,
                'commission': 33.0
            }
        ]

        metrics = analyzer.calculate_trade_metrics(trades)
        assert metrics['win_rate'] == 1.0
        assert metrics['losing_trades'] == 0

    def test_calculate_trade_metrics_all_losing(self, analyzer):
        """测试全部亏损的交易"""
        trades = [
            {
                'date': pd.Timestamp('2024-01-05'),
                'symbol': 'STOCK',
                'action': 'buy',
                'quantity': 100,
                'price': 100.0,
                'commission': 30.0
            },
            {
                'date': pd.Timestamp('2024-01-10'),
                'symbol': 'STOCK',
                'action': 'sell',
                'quantity': 100,
                'price': 90.0,
                'commission': 27.0
            }
        ]

        metrics = analyzer.calculate_trade_metrics(trades)
        assert metrics['win_rate'] == 0.0
        assert metrics['winning_trades'] == 0

    def test_calculate_metrics_with_risk_free_rate(self, analyzer, sample_equity_curve):
        """测试带无风险利率的夏普比率计算"""
        metrics_no_rf = analyzer.calculate_metrics(
            equity_curve=sample_equity_curve,
            initial_capital=100000.0,
            risk_free_rate=0.0
        )

        metrics_with_rf = analyzer.calculate_metrics(
            equity_curve=sample_equity_curve,
            initial_capital=100000.0,
            risk_free_rate=0.03
        )

        # 有无风险利率时夏普比率应该更低
        assert metrics_with_rf['sharpe_ratio'] <= metrics_no_rf['sharpe_ratio']

    def test_calculate_metrics_advanced(self, analyzer, sample_equity_curve):
        """测试高级性能指标"""
        metrics = analyzer.calculate_metrics(
            equity_curve=sample_equity_curve,
            initial_capital=100000.0
        )

        # 检查高级指标
        assert 'skewness' in metrics
        assert 'kurtosis' in metrics
        assert 'var_95' in metrics  # 95% VaR
        assert 'cvar_95' in metrics  # 95% CVaR
        assert 'best_day' in metrics
        assert 'worst_day' in metrics
        assert 'avg_daily_return' in metrics
        assert 'median_daily_return' in metrics

    def test_calculate_metrics_short_equity_curve(self, analyzer):
        """测试短期净值曲线"""
        dates = pd.date_range('2024-01-01', periods=5, freq='D')
        values = [100000, 101000, 100500, 102000, 101500]
        equity_curve = pd.Series(values, index=dates)

        metrics = analyzer.calculate_metrics(
            equity_curve=equity_curve,
            initial_capital=100000.0
        )

        # 应该能处理短期数据
        assert metrics['total_return'] == pytest.approx(0.015, rel=0.01)

    def test_calculate_metrics_constant_value(self, analyzer):
        """测试恒定净值曲线"""
        dates = pd.date_range('2024-01-01', periods=100, freq='D')
        values = [100000] * 100
        equity_curve = pd.Series(values, index=dates)

        metrics = analyzer.calculate_metrics(
            equity_curve=equity_curve,
            initial_capital=100000.0
        )

        # 恒定净值应该返回0
        assert metrics['total_return'] == 0.0
        assert metrics['volatility'] == 0.0
        assert metrics['max_drawdown'] == 0.0

    def test_calculate_trade_metrics_pairing(self, analyzer):
        """测试买卖配对逻辑"""
        # 创建买卖配对的交易
        trades = [
            {'date': pd.Timestamp('2024-01-01'), 'action': 'buy', 'price': 100, 'quantity': 100, 'commission': 30},
            {'date': pd.Timestamp('2024-01-02'), 'action': 'buy', 'price': 110, 'quantity': 100, 'commission': 33},
            {'date': pd.Timestamp('2024-01-03'), 'action': 'sell', 'price': 120, 'quantity': 100, 'commission': 36},
            {'date': pd.Timestamp('2024-01-04'), 'action': 'sell', 'price': 105, 'quantity': 100, 'commission': 31.5},
        ]

        metrics = analyzer.calculate_trade_metrics(trades)

        # 应该正确配对买卖（FIFO）
        assert metrics['total_trades'] == 2

    def test_calculate_all_metrics_together(self, analyzer, sample_equity_curve, sample_trades):
        """测试综合计算所有指标"""
        # 计算净值指标
        equity_metrics = analyzer.calculate_metrics(
            equity_curve=sample_equity_curve,
            initial_capital=100000.0
        )

        # 计算回撤
        drawdowns = analyzer.calculate_drawdowns(sample_equity_curve)

        # 计算交易指标
        trade_metrics = analyzer.calculate_trade_metrics(sample_trades)

        # 验证指标之间的关联性
        assert equity_metrics['max_drawdown'] <= 0
        assert drawdowns.min() == equity_metrics['max_drawdown']
        assert trade_metrics['win_rate'] >= 0 and trade_metrics['win_rate'] <= 1

    def test_edge_case_single_trade(self, analyzer):
        """测试单笔交易"""
        trades = [
            {'date': pd.Timestamp('2024-01-01'), 'action': 'buy', 'price': 100, 'quantity': 100, 'commission': 30},
            {'date': pd.Timestamp('2024-01-02'), 'action': 'sell', 'price': 110, 'quantity': 100, 'commission': 33},
        ]

        metrics = analyzer.calculate_trade_metrics(trades)
        assert metrics['total_trades'] == 1
        assert metrics['win_rate'] == 1.0

    def test_edge_case_very_short_equity_curve(self, analyzer):
        """测试非常短的净值曲线（2个点）"""
        dates = pd.date_range('2024-01-01', periods=2, freq='D')
        values = [100000, 101000]
        equity_curve = pd.Series(values, index=dates)

        metrics = analyzer.calculate_metrics(
            equity_curve=equity_curve,
            initial_capital=100000.0
        )

        # 应该能处理最小数据
        assert 'total_return' in metrics
        assert 'volatility' in metrics

    def test_information_ratio(self, analyzer, sample_equity_curve):
        """测试信息比率计算"""
        # 创建基准曲线
        benchmark = sample_equity_curve * 0.95  # 简单基准

        metrics = analyzer.calculate_metrics(
            equity_curve=sample_equity_curve,
            initial_capital=100000.0,
            benchmark_returns=benchmark.pct_change().fillna(0)
        )

        assert 'information_ratio' in metrics

    def test_calculate_metrics_20_plus_indicators(self, analyzer, sample_equity_curve):
        """测试确保有20+个指标"""
        metrics = analyzer.calculate_metrics(
            equity_curve=sample_equity_curve,
            initial_capital=100000.0
        )

        # 统计指标数量
        indicator_count = len(metrics)
        assert indicator_count >= 20, f"Expected at least 20 indicators, got {indicator_count}"

        # 验证关键指标存在
        required_indicators = [
            'total_return',
            'annualized_return',
            'cagr',
            'volatility',
            'max_drawdown',
            'sharpe_ratio',
            'calmar_ratio',
            'sortino_ratio',
            'skewness',
            'kurtosis',
            'var_95',
            'cvar_95',
            'best_day',
            'worst_day',
            'avg_daily_return',
            'median_daily_return'
        ]

        for indicator in required_indicators:
            assert indicator in metrics, f"Missing required indicator: {indicator}"
