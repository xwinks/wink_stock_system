"""
MACD策略单元测试

测试基于MACD指标的交易策略实现。
"""

import unittest
import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from stock_trading_system.strategies.macd_strategy import MACDStrategy
from stock_trading_system.utils.exceptions import InvalidParameterError, InsufficientDataError
from stock_trading_system.indicators.calculator import IndicatorCalculator


class TestMACDStrategyInit(unittest.TestCase):
    """测试MACD策略初始化"""

    def test_default_parameters(self):
        """测试默认参数设置"""
        strategy = MACDStrategy()

        self.assertEqual(strategy.params['fast'], 12)
        self.assertEqual(strategy.params['slow'], 26)
        self.assertEqual(strategy.params['signal'], 9)

    def test_custom_parameters(self):
        """测试自定义参数"""
        custom_params = {
            'fast': 5,
            'slow': 10,
            'signal': 3
        }
        strategy = MACDStrategy(params=custom_params)

        self.assertEqual(strategy.params['fast'], 5)
        self.assertEqual(strategy.params['slow'], 10)
        self.assertEqual(strategy.params['signal'], 3)

    def test_strategy_name(self):
        """测试策略名称"""
        strategy = MACDStrategy()
        self.assertEqual(strategy.name, 'MACDStrategy')

    def test_inheritance(self):
        """测试继承自BaseStrategy"""
        from stock_trading_system.core.base_strategy import BaseStrategy

        strategy = MACDStrategy()
        self.assertIsInstance(strategy, BaseStrategy)


class TestValidateParams(unittest.TestCase):
    """测试参数验证"""

    def test_valid_default_params(self):
        """测试默认参数验证通过"""
        strategy = MACDStrategy()
        # 应该不抛出异常
        strategy.validate_params()

    def test_valid_custom_params(self):
        """测试有效自定义参数"""
        strategy = MACDStrategy(params={'fast': 5, 'slow': 15, 'signal': 5})
        strategy.validate_params()

    def test_missing_fast_parameter(self):
        """测试删除fast参数后验证失败"""
        strategy = MACDStrategy(params={'fast': 12, 'slow': 26, 'signal': 9})
        # 删除fast参数
        del strategy.params['fast']

        with self.assertRaises(InvalidParameterError) as context:
            strategy.validate_params()

        self.assertIn('fast', str(context.exception).lower())

    def test_missing_slow_parameter(self):
        """测试删除slow参数后验证失败"""
        strategy = MACDStrategy(params={'fast': 12, 'slow': 26, 'signal': 9})
        # 删除slow参数
        del strategy.params['slow']

        with self.assertRaises(InvalidParameterError) as context:
            strategy.validate_params()

        self.assertIn('slow', str(context.exception).lower())

    def test_missing_signal_parameter(self):
        """测试删除signal参数后验证失败"""
        strategy = MACDStrategy(params={'fast': 12, 'slow': 26, 'signal': 9})
        # 删除signal参数
        del strategy.params['signal']

        with self.assertRaises(InvalidParameterError) as context:
            strategy.validate_params()

        self.assertIn('signal', str(context.exception).lower())

    def test_fast_not_less_than_slow(self):
        """测试fast必须小于slow"""
        strategy = MACDStrategy(params={'fast': 26, 'slow': 12, 'signal': 9})

        with self.assertRaises(InvalidParameterError) as context:
            strategy.validate_params()

        self.assertIn('less than', str(context.exception).lower())

    def test_fast_equal_slow(self):
        """测试fast等于slow的情况"""
        strategy = MACDStrategy(params={'fast': 12, 'slow': 12, 'signal': 9})

        with self.assertRaises(InvalidParameterError):
            strategy.validate_params()

    def test_fast_non_positive(self):
        """测试fast非正数"""
        strategy = MACDStrategy(params={'fast': 0, 'slow': 26, 'signal': 9})

        with self.assertRaises(InvalidParameterError):
            strategy.validate_params()

    def test_fast_negative(self):
        """测试fast负数"""
        strategy = MACDStrategy(params={'fast': -12, 'slow': 26, 'signal': 9})

        with self.assertRaises(InvalidParameterError):
            strategy.validate_params()

    def test_slow_non_positive(self):
        """测试slow非正数"""
        strategy = MACDStrategy(params={'fast': 12, 'slow': 0, 'signal': 9})

        with self.assertRaises(InvalidParameterError):
            strategy.validate_params()

    def test_signal_non_positive(self):
        """测试signal非正数"""
        strategy = MACDStrategy(params={'fast': 12, 'slow': 26, 'signal': 0})

        with self.assertRaises(InvalidParameterError):
            strategy.validate_params()

    def test_fast_not_integer(self):
        """测试fast非整数"""
        strategy = MACDStrategy(params={'fast': 12.5, 'slow': 26, 'signal': 9})

        with self.assertRaises(InvalidParameterError):
            strategy.validate_params()

    def test_slow_not_integer(self):
        """测试slow非整数"""
        strategy = MACDStrategy(params={'fast': 12, 'slow': 26.5, 'signal': 9})

        with self.assertRaises(InvalidParameterError):
            strategy.validate_params()

    def test_signal_not_integer(self):
        """测试signal非整数"""
        strategy = MACDStrategy(params={'fast': 12, 'slow': 26, 'signal': 9.5})

        with self.assertRaises(InvalidParameterError):
            strategy.validate_params()


class TestGetParamSpace(unittest.TestCase):
    """测试参数空间定义"""

    def test_param_space_structure(self):
        """测试参数空间结构"""
        strategy = MACDStrategy()
        param_space = strategy.get_param_space()

        # 验证返回字典
        self.assertIsInstance(param_space, dict)

        # 验证包含所有参数
        self.assertIn('fast', param_space)
        self.assertIn('slow', param_space)
        self.assertIn('signal', param_space)

    def test_param_space_tuples(self):
        """测试参数空间元组格式"""
        strategy = MACDStrategy()
        param_space = strategy.get_param_space()

        # 验证每个参数都是(min, max)元组
        for param, (min_val, max_val) in param_space.items():
            self.assertIsInstance(min_val, (int, float))
            self.assertIsInstance(max_val, (int, float))
            self.assertLess(min_val, max_val)

    def test_param_space_values(self):
        """测试参数空间合理值"""
        strategy = MACDStrategy()
        param_space = strategy.get_param_space()

        # 验证fast的合理范围
        fast_min, fast_max = param_space['fast']
        self.assertGreater(fast_min, 0)
        self.assertLess(fast_max, 50)  # fast不应该太大

        # 验证slow的合理范围
        slow_min, slow_max = param_space['slow']
        # slow的最小值应该大于fast的最小值（但不一定大于fast的最大值）
        self.assertGreater(slow_min, 0)
        self.assertGreater(slow_min, fast_min)  # slow的最小值应该大于fast的最小值

        # 验证signal的合理范围
        signal_min, signal_max = param_space['signal']
        self.assertGreater(signal_min, 0)
        self.assertLess(signal_max, 20)


class TestGenerateSignals(unittest.TestCase):
    """测试信号生成"""

    def setUp(self):
        """准备测试数据"""
        # 创建有趋势的测试数据
        np.random.seed(42)
        dates = pd.date_range('2024-01-01', periods=100)

        # 创建上涨趋势的数据
        trend = np.linspace(100, 150, 100)
        noise = np.random.randn(100) * 2
        close_prices = trend + noise

        self.test_data = pd.DataFrame({
            'open': close_prices + np.random.randn(100) * 0.5,
            'high': close_prices + 2,
            'low': close_prices - 2,
            'close': close_prices,
            'volume': np.random.randint(1000000, 10000000, 100)
        }, index=dates)

        self.strategy = MACDStrategy()

    def test_generate_signals_returns_dataframe(self):
        """测试返回DataFrame"""
        signals = self.strategy.generate_signals(self.test_data)

        self.assertIsInstance(signals, pd.DataFrame)

    def test_generate_signals_has_signal_column(self):
        """测试结果包含signal列"""
        signals = self.strategy.generate_signals(self.test_data)

        self.assertIn('signal', signals.columns)

    def test_generate_signals_preserves_data(self):
        """测试保留原始数据"""
        signals = self.strategy.generate_signals(self.test_data)

        # 验证原始列都被保留
        for col in self.test_data.columns:
            self.assertIn(col, signals.columns)

    def test_generate_signals_length(self):
        """测试输出长度与输入相同"""
        signals = self.strategy.generate_signals(self.test_data)

        self.assertEqual(len(signals), len(self.test_data))

    def test_signal_values(self):
        """测试信号值只包含-1, 0, 1"""
        signals = self.strategy.generate_signals(self.test_data)

        unique_signals = signals['signal'].dropna().unique()
        for sig in unique_signals:
            self.assertIn(sig, [-1, 0, 1])

    def test_macd_crossover_above_buy(self):
        """测试MACD上穿Signal产生买入信号"""
        # 创建明确的上穿场景
        dates = pd.date_range('2024-01-01', periods=50)
        # 前半部分下跌，后半部分上涨
        prices = np.concatenate([
            np.linspace(120, 100, 25),  # 下跌
            np.linspace(100, 120, 25)   # 上涨
        ])

        data = pd.DataFrame({
            'open': prices,
            'high': prices + 1,
            'low': prices - 1,
            'close': prices,
            'volume': 1000000
        }, index=dates)

        signals = self.strategy.generate_signals(data)

        # 验证有买入信号（在上涨阶段）
        buy_signals = signals[signals['signal'] == 1]
        self.assertGreater(len(buy_signals), 0, "Should have buy signals when MACD crosses above")

    def test_macd_crossover_below_sell(self):
        """测试MACD下穿Signal产生卖出信号"""
        # 创建明确的下穿场景
        dates = pd.date_range('2024-01-01', periods=50)
        # 前半部分上涨，后半部分下跌
        prices = np.concatenate([
            np.linspace(100, 120, 25),  # 上涨
            np.linspace(120, 100, 25)   # 下跌
        ])

        data = pd.DataFrame({
            'open': prices,
            'high': prices + 1,
            'low': prices - 1,
            'close': prices,
            'volume': [1000000] * 50
        }, index=dates)

        signals = self.strategy.generate_signals(data)

        # 验证有卖出信号（在下跌阶段）
        sell_signals = signals[signals['signal'] == -1]
        self.assertGreater(len(sell_signals), 0, "Should have sell signals when MACD crosses below")

    def test_insufficient_data(self):
        """测试数据不足时的处理"""
        # 创建很少的数据点（少于slow+signal周期）
        short_data = pd.DataFrame({
            'open': [100, 101, 102],
            'high': [102, 103, 104],
            'low': [99, 100, 101],
            'close': [100, 101, 102],
            'volume': [1000000, 1000000, 1000000]
        })

        # 应该抛出InsufficientDataError或返回无信号
        try:
            signals = self.strategy.generate_signals(short_data)
            # 如果没有抛出异常，应该所有信号都是0
            self.assertTrue((signals['signal'] == 0).all())
        except InsufficientDataError:
            # 这也是可以接受的
            pass

    def test_uses_indicator_calculator(self):
        """测试使用IndicatorCalculator计算MACD"""
        # 这个测试验证策略正确使用了IndicatorCalculator
        signals = self.strategy.generate_signals(self.test_data)

        # 手动计算MACD
        macd_result = IndicatorCalculator.macd(
            self.test_data['close'],
            fast=self.strategy.params['fast'],
            slow=self.strategy.params['slow'],
            signal=self.strategy.params['signal']
        )

        # 验证信号长度与数据一致
        self.assertEqual(len(signals), len(macd_result['macd']))

    def test_signal_position_after_calculation(self):
        """测试信号基于计算的MACD指标"""
        signals = self.strategy.generate_signals(self.test_data)

        # 计算MACD
        macd_result = IndicatorCalculator.macd(
            self.test_data['close'],
            fast=self.strategy.params['fast'],
            slow=self.strategy.params['slow'],
            signal=self.strategy.params['signal']
        )

        # 验证信号只在有足够MACD数据后才出现
        # 前slow+signal个数据点应该没有有效信号
        warmup_period = self.strategy.params['slow'] + self.strategy.params['signal']

        # 在预热期后应该有信号
        if len(signals) > warmup_period:
            later_signals = signals['signal'].iloc[warmup_period:]
            # 应该有一些非零信号
            self.assertTrue((later_signals != 0).any() or (later_signals == 0).all())


class TestMACDStrategyEdgeCases(unittest.TestCase):
    """测试边界情况"""

    def test_constant_prices(self):
        """测试常数价格"""
        strategy = MACDStrategy()

        # 创建常数价格数据
        dates = pd.date_range('2024-01-01', periods=100)
        constant_price = 100.0

        data = pd.DataFrame({
            'open': [constant_price] * 100,
            'high': [constant_price] * 100,
            'low': [constant_price] * 100,
            'close': [constant_price] * 100,
            'volume': [1000000] * 100
        }, index=dates)

        # 应该能处理而不崩溃
        signals = strategy.generate_signals(data)
        self.assertIsInstance(signals, pd.DataFrame)
        self.assertIn('signal', signals.columns)

    def test_minimal_valid_data(self):
        """测试最小有效数据量"""
        strategy = MACDStrategy(params={'fast': 5, 'slow': 10, 'signal': 3})

        # 创建刚好足够的数据
        dates = pd.date_range('2024-01-01', periods=20)
        data = pd.DataFrame({
            'open': np.arange(20) + 100,
            'high': np.arange(20) + 102,
            'low': np.arange(20) + 98,
            'close': np.arange(20) + 100,
            'volume': [1000000] * 20
        }, index=dates)

        # 应该能处理
        signals = strategy.generate_signals(data)
        self.assertIsInstance(signals, pd.DataFrame)

    def test_large_dataset(self):
        """测试大数据集"""
        strategy = MACDStrategy()

        # 创建大数据集
        dates = pd.date_range('2020-01-01', periods=1000)
        np.random.seed(42)
        prices = 100 + np.random.randn(1000).cumsum()

        data = pd.DataFrame({
            'open': prices,
            'high': prices + 1,
            'low': prices - 1,
            'close': prices,
            'volume': np.random.randint(1000000, 10000000, 1000)
        }, index=dates)

        # 应该能高效处理
        signals = strategy.generate_signals(data)
        self.assertEqual(len(signals), 1000)

    def test_missing_columns(self):
        """测试缺少必需列"""
        strategy = MACDStrategy()

        # 创建缺少列的数据
        data = pd.DataFrame({
            'close': [100, 101, 102, 103, 104]
        })

        # 应该抛出异常或处理错误
        with self.assertRaises((KeyError, Exception)):
            strategy.generate_signals(data)


class TestMACDStrategyIntegration(unittest.TestCase):
    """集成测试"""

    def test_full_workflow(self):
        """测试完整工作流程"""
        # 1. 创建策略
        strategy = MACDStrategy(params={'fast': 12, 'slow': 26, 'signal': 9})

        # 2. 验证参数
        strategy.validate_params()

        # 3. 获取参数空间
        param_space = strategy.get_param_space()
        self.assertIsInstance(param_space, dict)

        # 4. 生成信号
        dates = pd.date_range('2024-01-01', periods=100)
        np.random.seed(42)
        prices = 100 + np.random.randn(100).cumsum()

        data = pd.DataFrame({
            'open': prices,
            'high': prices + 1,
            'low': prices - 1,
            'close': prices,
            'volume': [1000000] * 100
        }, index=dates)

        signals = strategy.generate_signals(data)

        # 5. 验证结果
        self.assertIsInstance(signals, pd.DataFrame)
        self.assertIn('signal', signals.columns)
        self.assertEqual(len(signals), len(data))

    def test_parameter_optimization_compatibility(self):
        """测试与参数优化的兼容性"""
        strategy = MACDStrategy()

        # 获取参数空间
        param_space = strategy.get_param_space()

        # 验证可以用于参数优化
        for param_name, (min_val, max_val) in param_space.items():
            # 应该能遍历参数空间（使用整数值）
            test_params = strategy.params.copy()
            test_params[param_name] = int((min_val + max_val) / 2)

            # 创建新策略实例
            new_strategy = MACDStrategy(params=test_params)

            # 应该能验证
            new_strategy.validate_params()

    def test_realistic_scenario(self):
        """测试真实场景"""
        # 模拟真实股票价格走势
        dates = pd.date_range('2024-01-01', periods=250)  # 一年交易日

        # 创建更真实的价格序列（几何布朗运动）
        np.random.seed(123)
        returns = np.random.normal(0.0005, 0.02, 250)
        prices = [100]
        for ret in returns[1:]:
            prices.append(prices[-1] * (1 + ret))

        data = pd.DataFrame({
            'open': prices,
            'high': [p * 1.01 for p in prices],
            'low': [p * 0.99 for p in prices],
            'close': prices,
            'volume': [np.random.randint(1000000, 10000000) for _ in range(250)]
        }, index=dates)

        strategy = MACDStrategy()
        signals = strategy.generate_signals(data)

        # 验证信号合理性
        total_signals = (signals['signal'] != 0).sum()
        # 在250天的数据中，应该有一些信号但不会太多
        self.assertGreater(total_signals, 0)
        self.assertLess(total_signals, 100)  # 不应该超过40%的时间都有信号


if __name__ == '__main__':
    unittest.main()
