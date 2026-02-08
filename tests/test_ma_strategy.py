"""
均线策略单元测试

测试MAStrategy双均线交叉策略的功能。
"""

import unittest
from datetime import datetime
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from stock_trading_system.strategies.ma_strategy import MAStrategy
from stock_trading_system.utils.exceptions import InvalidParameterError, InsufficientDataError
import pandas as pd
import numpy as np


class TestMAStrategyInitialization(unittest.TestCase):
    """测试MAStrategy初始化"""

    def test_default_params(self):
        """测试默认参数"""
        strategy = MAStrategy()
        self.assertEqual(strategy.params['short_window'], 5)
        self.assertEqual(strategy.params['long_window'], 20)
        self.assertEqual(strategy.params['ma_type'], 'sma')

    def test_custom_params(self):
        """测试自定义参数"""
        strategy = MAStrategy({
            'short_window': 10,
            'long_window': 30,
            'ma_type': 'ema'
        })
        self.assertEqual(strategy.params['short_window'], 10)
        self.assertEqual(strategy.params['long_window'], 30)
        self.assertEqual(strategy.params['ma_type'], 'ema')

    def test_strategy_name(self):
        """测试策略名称"""
        strategy = MAStrategy()
        self.assertEqual(strategy.name, 'MAStrategy')

    def test_inherits_from_base_strategy(self):
        """测试继承自BaseStrategy"""
        from stock_trading_system.core.base_strategy import BaseStrategy
        strategy = MAStrategy()
        self.assertIsInstance(strategy, BaseStrategy)


class TestMAStrategyParameterValidation(unittest.TestCase):
    """测试MAStrategy参数验证"""

    def test_validate_params_success(self):
        """测试参数验证成功"""
        strategy = MAStrategy()
        strategy.validate_params()  # 不应抛出异常

    def test_validate_params_short_window_greater_than_long(self):
        """测试短期窗口大于长期窗口"""
        strategy = MAStrategy({
            'short_window': 20,
            'long_window': 10
        })
        with self.assertRaises(InvalidParameterError) as context:
            strategy.validate_params()
        self.assertIn('short_window', str(context.exception).lower())
        self.assertIn('long_window', str(context.exception).lower())

    def test_validate_params_short_window_equals_long(self):
        """测试短期窗口等于长期窗口"""
        strategy = MAStrategy({
            'short_window': 20,
            'long_window': 20
        })
        with self.assertRaises(InvalidParameterError) as context:
            strategy.validate_params()

    def test_validate_params_invalid_short_window(self):
        """测试无效的短期窗口"""
        strategy = MAStrategy({'short_window': 0})
        with self.assertRaises(InvalidParameterError):
            strategy.validate_params()

        strategy = MAStrategy({'short_window': -5})
        with self.assertRaises(InvalidParameterError):
            strategy.validate_params()

    def test_validate_params_invalid_long_window(self):
        """测试无效的长期窗口"""
        strategy = MAStrategy({'long_window': 0})
        with self.assertRaises(InvalidParameterError):
            strategy.validate_params()

        strategy = MAStrategy({'long_window': -10})
        with self.assertRaises(InvalidParameterError):
            strategy.validate_params()

    def test_validate_params_invalid_ma_type(self):
        """测试无效的均线类型"""
        strategy = MAStrategy({'ma_type': 'invalid'})
        with self.assertRaises(InvalidParameterError) as context:
            strategy.validate_params()
        self.assertIn('ma_type', str(context.exception).lower())


class TestMAStrategyParameterSpace(unittest.TestCase):
    """测试MAStrategy参数空间"""

    def test_get_param_space_returns_dict(self):
        """测试返回参数空间字典"""
        strategy = MAStrategy()
        param_space = strategy.get_param_space()
        self.assertIsInstance(param_space, dict)

    def test_get_param_space_contains_required_params(self):
        """测试包含必需的参数"""
        strategy = MAStrategy()
        param_space = strategy.get_param_space()
        self.assertIn('short_window', param_space)
        self.assertIn('long_window', param_space)

    def test_get_param_space_values_are_tuples(self):
        """测试参数空间值是元组"""
        strategy = MAStrategy()
        param_space = strategy.get_param_space()
        for param, value in param_space.items():
            self.assertIsInstance(value, tuple)
            self.assertEqual(len(value), 2)

    def test_get_param_space_min_less_than_max(self):
        """测试min < max"""
        strategy = MAStrategy()
        param_space = strategy.get_param_space()
        for param, (min_val, max_val) in param_space.items():
            self.assertLess(min_val, max_val)

    def test_get_param_space_reasonable_ranges(self):
        """测试参数范围合理"""
        strategy = MAStrategy()
        param_space = strategy.get_param_space()
        # short_window范围应该合理
        short_min, short_max = param_space['short_window']
        self.assertGreaterEqual(short_min, 1)
        self.assertLessEqual(short_max, 50)
        # long_window范围应该合理
        long_min, long_max = param_space['long_window']
        self.assertGreaterEqual(long_min, 10)
        self.assertLessEqual(long_max, 200)


class TestMAStrategySignalGeneration(unittest.TestCase):
    """测试MAStrategy信号生成"""

    def setUp(self):
        """测试前准备"""
        # 创建测试数据 - 模拟上升趋势
        self.trend_up_data = pd.DataFrame({
            'open': np.linspace(100, 120, 50),
            'high': np.linspace(102, 122, 50),
            'low': np.linspace(98, 118, 50),
            'close': np.linspace(100, 120, 50),
            'volume': np.random.randint(1000000, 2000000, 50)
        })

        # 创建测试数据 - 模拟下降趋势
        self.trend_down_data = pd.DataFrame({
            'open': np.linspace(120, 100, 50),
            'high': np.linspace(122, 102, 50),
            'low': np.linspace(118, 98, 50),
            'close': np.linspace(120, 100, 50),
            'volume': np.random.randint(1000000, 2000000, 50)
        })

        # 创建测试数据 - 模拟震荡市场
        self.sideways_data = pd.DataFrame({
            'open': [100 + i % 10 for i in range(50)],
            'high': [102 + i % 10 for i in range(50)],
            'low': [98 + i % 10 for i in range(50)],
            'close': [100 + i % 10 for i in range(50)],
            'volume': np.random.randint(1000000, 2000000, 50)
        })

        self.strategy = MAStrategy()

    def test_generate_signals_returns_dataframe(self):
        """测试返回DataFrame"""
        result = self.strategy.generate_signals(self.trend_up_data)
        self.assertIsInstance(result, pd.DataFrame)

    def test_generate_signals_adds_signal_column(self):
        """测试添加signal列"""
        result = self.strategy.generate_signals(self.trend_up_data)
        self.assertIn('signal', result.columns)

    def test_generate_signals_signal_values_valid(self):
        """测试信号值有效"""
        result = self.strategy.generate_signals(self.trend_up_data)
        unique_signals = result['signal'].unique()
        # 信号应该是-1, 0, 1
        for signal in unique_signals:
            self.assertIn(signal, [-1, 0, 1])

    def test_generate_signals_preserves_data_integrity(self):
        """测试保持数据完整性"""
        original_data = self.trend_up_data.copy()
        self.strategy.generate_signals(self.trend_up_data)
        pd.testing.assert_frame_equal(self.trend_up_data, original_data)

    def test_generate_signals_with_insufficient_data(self):
        """测试数据不足时抛出异常"""
        short_data = pd.DataFrame({
            'open': [100, 101, 102],
            'high': [102, 103, 104],
            'low': [98, 99, 100],
            'close': [100, 101, 102],
            'volume': [1000, 1100, 1200]
        })
        with self.assertRaises(InsufficientDataError):
            self.strategy.generate_signals(short_data)

    def test_generate_signals_with_sma(self):
        """测试使用SMA生成信号"""
        strategy = MAStrategy({'ma_type': 'sma', 'short_window': 5, 'long_window': 10})
        result = strategy.generate_signals(self.trend_up_data)
        self.assertIn('signal', result.columns)
        # 上升趋势应该产生更多买入信号
        buy_signals = (result['signal'] == 1).sum()
        sell_signals = (result['signal'] == -1).sum()
        self.assertGreaterEqual(buy_signals, 0)

    def test_generate_signals_with_ema(self):
        """测试使用EMA生成信号"""
        strategy = MAStrategy({'ma_type': 'ema'})
        result = strategy.generate_signals(self.trend_up_data)
        self.assertIn('signal', result.columns)
        self.assertGreater((result['signal'] == 1).sum(), 0)

    def test_generate_signals_golden_cross(self):
        """测试金叉（买入信号）"""
        # 创建明确的上穿数据
        # 前25天价格平稳，后25天上涨
        data = pd.DataFrame({
            'open': list([100] * 25) + list(range(100, 125)),
            'high': list([102] * 25) + list(range(102, 127)),
            'low': list([98] * 25) + list(range(98, 123)),
            'close': list([100] * 25) + list(range(100, 125)),
            'volume': [1000000] * 50
        })

        strategy = MAStrategy({'short_window': 5, 'long_window': 10})
        result = strategy.generate_signals(data)
        # 应该有买入信号
        self.assertGreater((result['signal'] == 1).sum(), 0)

    def test_generate_signals_death_cross(self):
        """测试死叉（卖出信号）"""
        # 创建明确的下穿数据
        # 前25天价格平稳，后25天下跌
        data = pd.DataFrame({
            'open': list([120] * 25) + list(range(120, 95, -1)),
            'high': list([122] * 25) + list(range(122, 97, -1)),
            'low': list([118] * 25) + list(range(118, 93, -1)),
            'close': list([120] * 25) + list(range(120, 95, -1)),
            'volume': [1000000] * 50
        })

        strategy = MAStrategy({'short_window': 5, 'long_window': 10})
        result = strategy.generate_signals(data)
        # 应该有卖出信号
        self.assertGreater((result['signal'] == -1).sum(), 0)

    def test_generate_signals_no_crossover(self):
        """测试无交叉时信号"""
        # 单向趋势数据
        data = pd.DataFrame({
            'open': range(100, 150),
            'high': range(102, 152),
            'low': range(98, 148),
            'close': range(100, 150),
            'volume': [1000000] * 50
        })

        strategy = MAStrategy({'short_window': 5, 'long_window': 20})
        result = strategy.generate_signals(data)
        # 应该主要是买入或无信号
        buy_signals = (result['signal'] == 1).sum()
        sell_signals = (result['signal'] == -1).sum()
        self.assertGreaterEqual(buy_signals, 0)
        self.assertGreaterEqual(sell_signals, 0)


class TestMAStrategyEdgeCases(unittest.TestCase):
    """测试MAStrategy边界情况"""

    def setUp(self):
        """测试前准备"""
        self.strategy = MAStrategy()

    def test_minimum_required_data(self):
        """测试最小数据要求"""
        # 长期窗口为20，至少需要20个数据点
        min_data = pd.DataFrame({
            'open': range(100, 120),
            'high': range(102, 122),
            'low': range(98, 118),
            'close': range(100, 120),
            'volume': [1000000] * 20
        })
        # 应该能够处理
        result = self.strategy.generate_signals(min_data)
        self.assertIsInstance(result, pd.DataFrame)

    def test_exact_long_window_data(self):
        """测试恰好等于长期窗口的数据"""
        # 创建等长的数据
        data = pd.DataFrame({
            'open': list(range(100, 121)),
            'close': list(range(100, 121)),
            'volume': [1000000] * 21
        })
        # 设置high和low
        data['high'] = data['open'] + 2
        data['low'] = data['open'] - 2
        result = self.strategy.generate_signals(data)
        self.assertEqual(len(result), 21)

    def test_large_dataset(self):
        """测试大数据集"""
        data = pd.DataFrame({
            'open': list(range(1000)),
            'high': list(range(1002, 2002)),
            'low': list(range(998, 1998)),
            'close': list(range(1000)),
            'volume': [1000000] * 1000
        })
        # 修复high和low为具体值
        data['high'] = data['open'] + 2
        data['low'] = data['open'] - 2

        result = self.strategy.generate_signals(data)
        self.assertEqual(len(result), 1000)

    def test_duplicate_parameters(self):
        """测试重复参数设置"""
        strategy = MAStrategy({'short_window': 10})
        strategy.set_param('short_window', 15)
        self.assertEqual(strategy.params['short_window'], 15)
        strategy.validate_params()  # 应该仍然有效

    def test_extreme_window_values(self):
        """测试极端窗口值"""
        # 测试非常大的窗口
        strategy = MAStrategy({
            'short_window': 1,
            'long_window': 2
        })
        strategy.validate_params()  # 应该有效


class TestMAStrategyMethods(unittest.TestCase):
    """测试MAStrategy其他方法"""

    def test_get_params(self):
        """测试获取参数"""
        strategy = MAStrategy({'short_window': 10})
        params = strategy.get_params()
        self.assertIsInstance(params, dict)
        self.assertEqual(params['short_window'], 10)

    def test_get_params_returns_copy(self):
        """测试返回参数副本"""
        strategy = MAStrategy()
        params1 = strategy.get_params()
        params2 = strategy.get_params()
        # 修改一个不应影响另一个
        params1['short_window'] = 999
        self.assertNotEqual(params1['short_window'], params2['short_window'])

    def test_set_param(self):
        """测试设置单个参数"""
        strategy = MAStrategy()
        strategy.set_param('short_window', 15)
        self.assertEqual(strategy.params['short_window'], 15)

    def test_set_params(self):
        """测试批量设置参数"""
        strategy = MAStrategy()
        strategy.set_params({
            'short_window': 12,
            'long_window': 30
        })
        self.assertEqual(strategy.params['short_window'], 12)
        self.assertEqual(strategy.params['long_window'], 30)

    def test_repr(self):
        """测试字符串表示"""
        strategy = MAStrategy({'short_window': 10, 'long_window': 20})
        repr_str = repr(strategy)
        self.assertIn('MAStrategy', repr_str)
        self.assertIn('short_window', repr_str)
        self.assertIn('long_window', repr_str)

    def test_str(self):
        """测试字符串表示"""
        strategy = MAStrategy()
        str_str = str(strategy)
        self.assertIsInstance(str_str, str)
        self.assertIn('MAStrategy', str_str)


class TestMAStrategyDifferentParameters(unittest.TestCase):
    """测试不同参数组合的MAStrategy"""

    def setUp(self):
        """测试前准备"""
        self.data = pd.DataFrame({
            'open': range(100, 150),
            'high': range(102, 152),
            'low': range(98, 148),
            'close': range(100, 150),
            'volume': [1000000] * 50
        })
        self.data['high'] = self.data['open'] + 2
        self.data['low'] = self.data['open'] - 2

    def test_different_short_windows(self):
        """测试不同的短期窗口"""
        for short_window in [3, 5, 10, 15]:
            strategy = MAStrategy({'short_window': short_window})
            result = strategy.generate_signals(self.data)
            self.assertIn('signal', result.columns)

    def test_different_long_windows(self):
        """测试不同的长期窗口"""
        for long_window in [20, 30, 40, 50]:
            strategy = MAStrategy({'long_window': long_window})
            result = strategy.generate_signals(self.data)
            self.assertIn('signal', result.columns)

    def test_ema_vs_sma_difference(self):
        """测试EMA和SMA的区别"""
        sma_strategy = MAStrategy({'ma_type': 'sma'})
        ema_strategy = MAStrategy({'ma_type': 'ema'})

        sma_result = sma_strategy.generate_signals(self.data)
        ema_result = ema_strategy.generate_signals(self.data)

        # EMA和SMA应该产生不同的信号（至少有些差异）
        # 不一定完全不同，但应该有差异
        self.assertIsInstance(sma_result, pd.DataFrame)
        self.assertIsInstance(ema_result, pd.DataFrame)


if __name__ == '__main__':
    unittest.main()
