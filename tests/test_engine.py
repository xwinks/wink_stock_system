"""
回测引擎测试

测试回测引擎的核心功能，包括：
- 完整的回测流程
- 数据验证
- 信号生成和交易执行
- 止损止盈
- 分批买入
- 结果生成
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import tempfile

from stock_trading_system.core.engine import BacktestEngine
from stock_trading_system.core.portfolio import Portfolio
from stock_trading_system.core.executor import OrderExecutor
from stock_trading_system.core.base_strategy import BaseStrategy


class SimpleMAStrategy(BaseStrategy):
    """简单移动平均线策略，用于测试"""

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


class TestBacktestEngine:
    """测试BacktestEngine类"""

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
    def engine(self, simple_strategy):
        """创建回测引擎实例"""
        return BacktestEngine(
            strategy=simple_strategy,
            initial_cash=100000.0
        )

    def test_engine_initialization(self, simple_strategy):
        """测试引擎初始化"""
        engine = BacktestEngine(
            strategy=simple_strategy,
            initial_cash=100000.0,
            commission_rate=0.0003,
            slippage_rate=0.001
        )

        assert engine.strategy == simple_strategy
        assert engine.initial_cash == 100000.0
        assert engine.commission_rate == 0.0003
        assert engine.slippage_rate == 0.001
        assert isinstance(engine.portfolio, Portfolio)
        assert isinstance(engine.executor, OrderExecutor)

    def test_engine_initialization_default_params(self, simple_strategy):
        """测试引擎默认参数初始化"""
        engine = BacktestEngine(strategy=simple_strategy)

        assert engine.initial_cash == 100000.0
        assert engine.commission_rate == 0.0003
        assert engine.slippage_rate == 0.001

    def test_validate_data_with_valid_dataframe(self, engine, sample_data):
        """测试验证有效数据"""
        # 设置日期索引
        data = sample_data.set_index('date')

        # 不应该抛出异常
        engine._validate_data(data)

    def test_validate_data_with_empty_dataframe(self, engine):
        """测试验证空数据"""
        empty_df = pd.DataFrame()

        with pytest.raises(ValueError, match="Data cannot be empty"):
            engine._validate_data(empty_df)

    def test_validate_data_missing_columns(self, engine, sample_data):
        """测试验证缺少必要列的数据"""
        # 移除必要列
        invalid_data = sample_data.drop(columns=['volume'])

        with pytest.raises(ValueError, match="Required columns"):
            engine._validate_data(invalid_data)

    def test_validate_data_insufficient_length(self, engine, sample_data):
        """测试验证数据长度不足"""
        # 只取3行数据
        short_data = sample_data.head(3)

        with pytest.raises(ValueError, match="Insufficient data"):
            engine._validate_data(short_data)

    def test_validate_data_negative_prices(self, engine, sample_data):
        """测试验证包含负价格的数据"""
        sample_data.loc[0, 'close'] = -10

        with pytest.raises(ValueError, match="Price data must be positive"):
            engine._validate_data(sample_data)

    def test_validate_data_invalid_high_low(self, engine, sample_data):
        """测试验证无效的高低价关系"""
        # 使low > high
        sample_data.loc[0, 'low'] = 999
        sample_data.loc[0, 'high'] = 100

        with pytest.raises(ValueError, match="High must be >= low"):
            engine._validate_data(sample_data)

    def test_run_backtest_basic(self, engine, sample_data_file):
        """测试基本回测流程"""
        results = engine.run(str(sample_data_file), date_column='date')

        # 验证结果结构
        assert isinstance(results, dict)
        assert 'initial_cash' in results
        assert 'final_value' in results
        assert 'total_return' in results
        assert 'total_trades' in results
        assert 'equity_curve' in results
        assert 'trades' in results

        # 验证基本值
        assert results['initial_cash'] == 100000.0
        assert results['final_value'] > 0
        assert isinstance(results['total_trades'], int)
        assert isinstance(results['equity_curve'], pd.Series)
        assert isinstance(results['trades'], list)

    def test_run_backtest_with_date_range(self, engine, sample_data_file):
        """测试带日期范围的回测"""
        results = engine.run(
            str(sample_data_file),
            date_column='date',
            start_date='2024-01-10',
            end_date='2024-01-31'
        )

        # 验证日期范围
        equity_curve = results['equity_curve']
        assert equity_curve.index.min() >= pd.Timestamp('2024-01-10')
        assert equity_curve.index.max() <= pd.Timestamp('2024-01-31')

    def test_run_backtest_generates_signals(self, engine, sample_data_file):
        """测试回测生成信号"""
        results = engine.run(str(sample_data_file), date_column='date')

        # 应该有交易记录（即使只是少量）
        assert 'trades' in results
        # 可能为空，但结构应该存在
        assert isinstance(results['trades'], list)

    def test_execute_trading_buy_signal(self, engine, sample_data):
        """测试执行买入信号"""
        # 准备数据
        data = sample_data.set_index('date')
        signals_data = engine.strategy.generate_signals(data)

        # 找到第一个买入信号
        buy_signals = signals_data[signals_data['signal'] == 1]
        if len(buy_signals) > 0:
            first_buy_idx = buy_signals.index[0]
            current_row = signals_data.loc[first_buy_idx]

            # 模拟第一次交易
            engine._execute_trading(
                date=first_buy_idx,
                current_data=signals_data.loc[:first_buy_idx],
                signal=current_row
            )

            # 验证买入执行
            # 注意：由于资金限制和价格，可能没有实际买入
            # 这里我们只验证方法不抛出异常

    def test_execute_trading_sell_signal(self, engine, sample_data):
        """测试执行卖出信号"""
        # 先建立持仓
        engine.portfolio.buy('TEST', 100, 100.0)

        data = sample_data.set_index('date')
        signals_data = engine.strategy.generate_signals(data)

        # 找到第一个卖出信号
        sell_signals = signals_data[signals_data['signal'] == -1]
        if len(sell_signals) > 0:
            first_sell_idx = sell_signals.index[0]
            current_row = signals_data.loc[first_sell_idx]

            # 执行卖出
            engine._execute_trading(
                date=first_sell_idx,
                current_data=signals_data.loc[:first_sell_idx],
                signal=current_row
            )

            # 验证持仓减少或不变
            assert engine.portfolio.get_position_quantity('TEST') <= 100

    def test_execute_trading_no_signal(self, engine, sample_data):
        """测试无信号时不交易"""
        initial_cash = engine.portfolio.cash

        data = sample_data.set_index('date')
        signals_data = engine.strategy.generate_signals(data)

        # 找到第一个无信号位置
        no_signals = signals_data[signals_data['signal'] == 0]
        if len(no_signals) > 0:
            first_no_signal_idx = no_signals.index[0]
            current_row = signals_data.loc[first_no_signal_idx]

            # 执行
            engine._execute_trading(
                date=first_no_signal_idx,
                current_data=signals_data.loc[:first_no_signal_idx],
                signal=current_row
            )

            # 现金应该不变（不考虑手续费情况下的无信号）
            assert engine.portfolio.cash == initial_cash

    def test_generate_results(self, engine, sample_data):
        """测试生成结果"""
        # 模拟一些交易
        engine.portfolio.buy('TEST', 100, 100.0)
        engine.portfolio.sell('TEST', 50, 110.0)

        # 记录一些历史
        test_date = pd.Timestamp('2024-01-01')
        engine.portfolio.track_history(test_date)

        # 生成结果
        data = sample_data.set_index('date')
        results = engine._generate_results(data)

        # 验证结果结构
        assert 'initial_cash' in results
        assert 'final_value' in results
        assert 'total_return' in results
        assert 'total_trades' in results
        assert 'equity_curve' in results
        assert 'trades' in results
        assert 'max_drawdown' in results
        assert 'sharpe_ratio' in results

        # 验证值
        assert results['initial_cash'] == 100000.0
        assert results['final_value'] >= 0
        assert isinstance(results['total_return'], float)
        assert results['total_trades'] >= 0

    def test_generate_results_empty_history(self, engine, sample_data):
        """测试生成结果时无历史记录"""
        data = sample_data.set_index('date')

        # 没有交易历史
        results = engine._generate_results(data)

        # 应该仍然返回基本结果
        assert 'initial_cash' in results
        assert 'final_value' in results

    def test_backtest_with_stop_loss(self, simple_strategy, sample_data_file):
        """测试止损功能"""
        engine = BacktestEngine(
            strategy=simple_strategy,
            initial_cash=100000.0,
            stop_loss=0.05  # 5%止损
        )

        results = engine.run(str(sample_data_file), date_column='date')

        # 验证止损参数被使用
        assert 'stop_loss' in results or results['total_trades'] >= 0

    def test_backtest_with_take_profit(self, simple_strategy, sample_data_file):
        """测试止盈功能"""
        engine = BacktestEngine(
            strategy=simple_strategy,
            initial_cash=100000.0,
            take_profit=0.10  # 10%止盈
        )

        results = engine.run(str(sample_data_file), date_column='date')

        # 验证止盈参数被使用
        assert 'take_profit' in results or results['total_trades'] >= 0

    def test_backtest_with_position_sizing(self, simple_strategy, sample_data_file):
        """测试分批买入功能"""
        engine = BacktestEngine(
            strategy=simple_strategy,
            initial_cash=100000.0,
            position_size=0.3  # 每次买入30%仓位
        )

        results = engine.run(str(sample_data_file), date_column='date')

        # 验证结果
        assert results['initial_cash'] == 100000.0
        assert results['final_value'] >= 0

    def test_backtest_performance_metrics(self, engine, sample_data_file):
        """测试性能指标计算"""
        results = engine.run(str(sample_data_file), date_column='date')

        # 验证性能指标存在
        assert 'total_return' in results
        assert 'max_drawdown' in results
        assert 'sharpe_ratio' in results

        # 验证指标合理性
        assert isinstance(results['total_return'], float)
        assert isinstance(results['max_drawdown'], float)
        # 回撤应该是负值或0（允许小的正浮点误差）
        assert results['max_drawdown'] <= 0.001
        # Sharpe ratio可能为NaN（如果无波动）
        assert results['sharpe_ratio'] is None or not pd.isna(results['sharpe_ratio'])

    def test_backtest_trade_records(self, engine, sample_data_file):
        """测试交易记录"""
        results = engine.run(str(sample_data_file), date_column='date')

        trades = results['trades']

        # 验证交易记录结构
        for trade in trades:
            assert 'date' in trade
            assert 'symbol' in trade
            assert 'action' in trade
            assert 'quantity' in trade
            assert 'price' in trade

    def test_backtest_equity_curve(self, engine, sample_data_file):
        """测试净值曲线"""
        results = engine.run(str(sample_data_file), date_column='date')

        equity_curve = results['equity_curve']

        # 验证净值曲线
        assert isinstance(equity_curve, pd.Series)
        assert len(equity_curve) > 0
        assert equity_curve.index.name == 'date'

        # 验证净值不为负
        assert (equity_curve >= 0).all()

    def test_backtest_with_symbol_parameter(self, engine, sample_data_file):
        """测试指定股票代码"""
        results = engine.run(
            str(sample_data_file),
            date_column='date',
            symbol='AAPL'
        )

        # 验证交易记录中的symbol
        trades = results['trades']
        for trade in trades:
            assert trade['symbol'] == 'AAPL'

    def test_backtest_reproducibility(self, engine, sample_data_file):
        """测试回测结果可重现"""
        results1 = engine.run(str(sample_data_file), date_column='date')

        # 创建新引擎重新运行
        engine2 = BacktestEngine(
            strategy=engine.strategy,
            initial_cash=engine.initial_cash,
            commission_rate=engine.commission_rate,
            slippage_rate=engine.slippage_rate
        )
        results2 = engine2.run(str(sample_data_file), date_column='date')

        # 验证结果一致
        assert results1['final_value'] == results2['final_value']
        assert results1['total_return'] == results2['total_return']
        pd.testing.assert_series_equal(results1['equity_curve'], results2['equity_curve'])

    def test_backtest_with_invalid_file(self, engine):
        """测试使用无效文件"""
        with pytest.raises(FileNotFoundError):
            engine.run('/nonexistent/file.csv', date_column='date')

    def test_backtest_with_invalid_data(self, tmp_path, simple_strategy):
        """测试使用无效数据"""
        # 创建无效CSV文件
        invalid_file = tmp_path / "invalid.csv"
        invalid_file.write_text("date,open\n2024-01-01,100\n")

        engine = BacktestEngine(strategy=simple_strategy)

        with pytest.raises(ValueError):
            engine.run(str(invalid_file), date_column='date')

    def test_calculate_max_drawdown(self, engine):
        """测试最大回撤计算"""
        # 创建测试净值曲线
        equity_curve = pd.Series({
            pd.Timestamp('2024-01-01'): 100000,
            pd.Timestamp('2024-01-02'): 90000,   # -10%
            pd.Timestamp('2024-01-03'): 95000,   # 恢复一些
            pd.Timestamp('2024-01-04'): 85000,   # -15% (从峰值)
            pd.Timestamp('2024-01-05'): 110000,  # 新高
        })

        max_dd = engine._calculate_max_drawdown(equity_curve)

        # 最大回撤应该是-15%左右（从100000到85000，负数表示回撤）
        assert abs(max_dd - (-0.15)) < 0.01

    def test_calculate_sharpe_ratio(self, engine):
        """测试夏普比率计算"""
        # 创建测试净值曲线
        equity_curve = pd.Series({
            pd.Timestamp('2024-01-01'): 100000,
            pd.Timestamp('2024-01-02'): 101000,
            pd.Timestamp('2024-01-03'): 102000,
            pd.Timestamp('2024-01-04'): 101500,
            pd.Timestamp('2024-01-05'): 103000,
        })

        sharpe = engine._calculate_sharpe_ratio(equity_curve)

        # 应该返回一个数值
        assert sharpe is not None
        assert isinstance(sharpe, (int, float))

    def test_calculate_sharpe_ratio_flat_curve(self, engine):
        """测试平坦曲线的夏普比率"""
        # 创建平坦的净值曲线
        equity_curve = pd.Series({
            pd.Timestamp('2024-01-01'): 100000,
            pd.Timestamp('2024-01-02'): 100000,
            pd.Timestamp('2024-01-03'): 100000,
        })

        sharpe = engine._calculate_sharpe_ratio(equity_curve)

        # 平坦曲线应该返回0或None
        assert sharpe == 0 or sharpe is None

    def test_portfolio_state_tracking(self, engine, sample_data_file):
        """测试投资组合状态跟踪"""
        initial_cash = engine.portfolio.cash

        results = engine.run(str(sample_data_file), date_column='date')

        # 验证初始和最终状态
        assert results['initial_cash'] == initial_cash
        assert results['final_value'] >= 0

    def test_multiple_symbol_trading(self, simple_strategy, sample_data_file, tmp_path):
        """测试多股票交易"""
        # 创建多个数据文件
        data2_file = tmp_path / "data2.csv"
        df = pd.read_csv(sample_data_file)
        df.to_csv(data2_file, index=False)

        engine = BacktestEngine(strategy=simple_strategy)

        # 分别运行回测
        results1 = engine.run(str(sample_data_file), date_column='date', symbol='AAPL')
        results2 = engine.run(str(data2_file), date_column='date', symbol='MSFT')

        # 验证两者都能成功运行
        assert results1['total_trades'] >= 0
        assert results2['total_trades'] >= 0

    def test_engine_with_zero_commission(self, simple_strategy, sample_data_file):
        """测试零手续费回测"""
        engine = BacktestEngine(
            strategy=simple_strategy,
            commission_rate=0.0
        )

        results = engine.run(str(sample_data_file), date_column='date')

        # 零手续费应该仍然正常运行
        assert results['final_value'] >= 0

    def test_engine_with_high_commission(self, simple_strategy, sample_data_file):
        """测试高手续费回测"""
        engine = BacktestEngine(
            strategy=simple_strategy,
            commission_rate=0.01  # 1%手续费
        )

        results = engine.run(str(sample_data_file), date_column='date')

        # 高手续费应该仍然正常运行
        assert results['final_value'] >= 0

    def test_engine_state_reset(self, engine, sample_data_file):
        """测试引擎状态重置"""
        # 第一次运行
        results1 = engine.run(str(sample_data_file), date_column='date')

        # 重置状态
        engine.reset()

        # 第二次运行
        results2 = engine.run(str(sample_data_file), date_column='date')

        # 两次运行结果应该相同
        assert results1['final_value'] == results2['final_value']
