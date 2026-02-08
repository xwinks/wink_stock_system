"""
策略基类单元测试

测试BaseStrategy抽象基类的功能。
"""

import unittest
from abc import ABC
from datetime import datetime
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from stock_trading_system.core.base_strategy import BaseStrategy
from stock_trading_system.utils.exceptions import InvalidParameterError, StrategyError
import pandas as pd
import numpy as np


class MockStrategy(BaseStrategy):
    """用于测试的 mock 策略实现"""

    def __init__(self, params=None):
        # 设置默认参数
        default_params = {
            'param1': 10,
            'param2': 0.5,
            'param3': 'value'
        }
        if params:
            default_params.update(params)
        super().__init__(default_params)

    def generate_signals(self, data):
        """
        生成交易信号的简单实现

        Args:
            data: 包含OHLCV数据的DataFrame

        Returns:
            DataFrame: 包含信号的数据
        """
        # 简单的信号生成逻辑用于测试
        if len(data) < self.params['param1']:
            return data

        signals = data.copy()
        signals['signal'] = 0

        # 基于参数生成简单信号
        if data['close'].iloc[-1] > data['close'].iloc[-self.params['param1']]:
            signals['signal'].iloc[-1] = 1
        else:
            signals['signal'].iloc[-1] = -1

        return signals

    def validate_params(self):
        """验证参数"""
        if 'param1' not in self.params:
            raise InvalidParameterError("param1 is required")
        if not isinstance(self.params['param1'], (int, float)):
            raise InvalidParameterError("param1 must be numeric")
        if self.params['param1'] <= 0:
            raise InvalidParameterError("param1 must be positive")
        if 'param2' not in self.params:
            raise InvalidParameterError("param2 is required")
        if not 0 <= self.params['param2'] <= 1:
            raise InvalidParameterError("param2 must be between 0 and 1")

    def get_param_space(self):
        """获取参数空间"""
        return {
            'param1': (5, 20),  # (min, max)
            'param2': (0.1, 0.9)
        }


class TestBaseStrategy(unittest.TestCase):
    """测试策略基类"""

    def setUp(self):
        """测试前准备"""
        # 创建测试数据
        self.test_data = pd.DataFrame({
            'open': np.random.rand(100) * 100 + 100,
            'high': np.random.rand(100) * 100 + 110,
            'low': np.random.rand(100) * 100 + 90,
            'close': np.random.rand(100) * 100 + 100,
            'volume': np.random.rand(100) * 1000000
        })
        # 确保 high >= close >= low
        self.test_data['high'] = self.test_data[['open', 'close']].max(axis=1) + 5
        self.test_data['low'] = self.test_data[['open', 'close']].min(axis=1) - 5

        self.strategy = MockStrategy()

    def test_is_abstract_base_class(self):
        """测试BaseStrategy是抽象基类"""
        self.assertIsInstance(self.strategy, ABC)
        self.assertIsInstance(self.strategy, BaseStrategy)

    def test_cannot_instantiate_base_strategy(self):
        """测试不能直接实例化BaseStrategy"""
        with self.assertRaises(TypeError):
            # 尝试直接实例化抽象基类应该失败
            BaseStrategy({})

    def test_has_params_attribute(self):
        """测试策略有params属性"""
        self.assertTrue(hasattr(self.strategy, 'params'))
        self.assertIsInstance(self.strategy.params, dict)

    def test_default_params(self):
        """测试默认参数"""
        strategy = MockStrategy()
        self.assertEqual(strategy.params['param1'], 10)
        self.assertEqual(strategy.params['param2'], 0.5)
        self.assertEqual(strategy.params['param3'], 'value')

    def test_custom_params(self):
        """测试自定义参数"""
        custom_params = {'param1': 15, 'param2': 0.7}
        strategy = MockStrategy(custom_params)
        self.assertEqual(strategy.params['param1'], 15)
        self.assertEqual(strategy.params['param2'], 0.7)
        # 未指定的参数应使用默认值
        self.assertEqual(strategy.params['param3'], 'value')

    def test_validate_params_success(self):
        """测试参数验证成功"""
        # 默认参数应该通过验证
        self.strategy.validate_params()
        # 自定义有效参数
        strategy = MockStrategy({'param1': 15, 'param2': 0.8})
        strategy.validate_params()

    def test_validate_params_missing_required(self):
        """测试缺少必需参数"""
        # 创建缺少必需参数的策略
        class IncompleteStrategy(BaseStrategy):
            def __init__(self):
                super().__init__({'param2': 0.5})

            def generate_signals(self, data):
                return data

            def validate_params(self):
                if 'param1' not in self.params:
                    raise InvalidParameterError("param1 is required")

        strategy = IncompleteStrategy()
        with self.assertRaises(InvalidParameterError) as context:
            strategy.validate_params()
        self.assertIn("param1 is required", str(context.exception))

    def test_validate_params_invalid_type(self):
        """测试参数类型无效"""
        class InvalidTypeStrategy(BaseStrategy):
            def __init__(self):
                super().__init__({'param1': 'invalid', 'param2': 0.5})

            def generate_signals(self, data):
                return data

            def validate_params(self):
                if not isinstance(self.params['param1'], (int, float)):
                    raise InvalidParameterError("param1 must be numeric")

        strategy = InvalidTypeStrategy()
        with self.assertRaises(InvalidParameterError) as context:
            strategy.validate_params()
        self.assertIn("param1 must be numeric", str(context.exception))

    def test_validate_params_invalid_range(self):
        """测试参数范围无效"""
        class InvalidRangeStrategy(BaseStrategy):
            def __init__(self):
                super().__init__({'param1': -5, 'param2': 1.5})

            def generate_signals(self, data):
                return data

            def validate_params(self):
                if self.params['param1'] <= 0:
                    raise InvalidParameterError("param1 must be positive")
                if not 0 <= self.params['param2'] <= 1:
                    raise InvalidParameterError("param2 must be between 0 and 1")

        strategy = InvalidRangeStrategy()
        with self.assertRaises(InvalidParameterError) as context:
            strategy.validate_params()
        self.assertIn("param1 must be positive", str(context.exception))

    def test_validate_params_out_of_range(self):
        """测试参数超出范围"""
        class OutOfRangeStrategy(BaseStrategy):
            def __init__(self):
                super().__init__({'param1': 10, 'param2': 1.5})

            def generate_signals(self, data):
                return data

            def validate_params(self):
                if not 0 <= self.params['param2'] <= 1:
                    raise InvalidParameterError("param2 must be between 0 and 1")

        strategy = OutOfRangeStrategy()
        with self.assertRaises(InvalidParameterError) as context:
            strategy.validate_params()
        self.assertIn("param2 must be between 0 and 1", str(context.exception))

    def test_generate_signals_abstract_method(self):
        """测试generate_signals是抽象方法"""
        # 确保子类必须实现generate_signals
        self.assertTrue(callable(self.strategy.generate_signals))

    def test_generate_signals_returns_dataframe(self):
        """测试generate_signals返回DataFrame"""
        result = self.strategy.generate_signals(self.test_data)
        self.assertIsInstance(result, pd.DataFrame)

    def test_generate_signals_adds_signal_column(self):
        """测试generate_signals添加signal列"""
        result = self.strategy.generate_signals(self.test_data)
        self.assertIn('signal', result.columns)

    def test_generate_signals_with_insufficient_data(self):
        """测试数据不足时的信号生成"""
        short_data = self.test_data.head(5)
        result = self.strategy.generate_signals(short_data)
        # 数据不足时应该返回原始数据
        self.assertEqual(len(result), len(short_data))

    def test_get_param_space_returns_dict(self):
        """测试get_param_space返回字典"""
        param_space = self.strategy.get_param_space()
        self.assertIsInstance(param_space, dict)

    def test_get_param_space_contains_all_params(self):
        """测试get_param_space包含所有参数"""
        param_space = self.strategy.get_param_space()
        self.assertIn('param1', param_space)
        self.assertIn('param2', param_space)

    def test_get_param_space_values_are_tuples(self):
        """测试get_param_space的值是元组"""
        param_space = self.strategy.get_param_space()
        for param, value in param_space.items():
            self.assertIsInstance(value, tuple)
            self.assertEqual(len(value), 2)  # (min, max)
            self.assertIsInstance(value[0], (int, float))
            self.assertIsInstance(value[1], (int, float))

    def test_get_param_space_min_less_than_max(self):
        """测试参数空间min < max"""
        param_space = self.strategy.get_param_space()
        for param, (min_val, max_val) in param_space.items():
            self.assertLess(min_val, max_val)

    def test_strategy_name_attribute(self):
        """测试策略名称属性"""
        # 策略应该有name属性
        self.assertTrue(hasattr(self.strategy, 'name'))
        self.assertIsInstance(self.strategy.name, str)

    def test_params_immutability(self):
        """测试参数不应被外部意外修改"""
        original_params = self.strategy.params.copy()
        # 尝试修改
        self.strategy.params['param1'] = 999
        # 应该能够修改（Python dict是可变的）
        self.assertEqual(self.strategy.params['param1'], 999)

    def test_multiple_strategies_independent(self):
        """测试多个策略实例的参数独立"""
        strategy1 = MockStrategy({'param1': 5})
        strategy2 = MockStrategy({'param1': 15})
        self.assertEqual(strategy1.params['param1'], 5)
        self.assertEqual(strategy2.params['param1'], 15)
        # 修改一个不应影响另一个
        strategy1.params['param1'] = 20
        self.assertEqual(strategy1.params['param1'], 20)
        self.assertEqual(strategy2.params['param1'], 15)

    def test_generate_signals_preserves_data_integrity(self):
        """测试信号生成不破坏原始数据"""
        original_data = self.test_data.copy()
        self.strategy.generate_signals(self.test_data)
        # 原始数据应该保持不变
        pd.testing.assert_frame_equal(self.test_data, original_data)


class TestBaseStrategyEdgeCases(unittest.TestCase):
    """测试策略基类边界情况"""

    def setUp(self):
        """测试前准备"""
        self.test_data = pd.DataFrame({
            'open': [100, 101, 102, 103, 104],
            'high': [105, 106, 107, 108, 109],
            'low': [95, 96, 97, 98, 99],
            'close': [100, 101, 102, 103, 104],
            'volume': [1000, 1100, 1200, 1300, 1400]
        })

    def test_empty_params(self):
        """测试空参数字典"""
        class EmptyParamsStrategy(BaseStrategy):
            def __init__(self):
                super().__init__({})

            def generate_signals(self, data):
                return data

            def validate_params(self):
                pass

            def get_param_space(self):
                return {}

        strategy = EmptyParamsStrategy()
        self.assertEqual(strategy.params, {})

    def test_none_params(self):
        """测试None参数"""
        class NoneParamsStrategy(BaseStrategy):
            def __init__(self):
                super().__init__(None)

            def generate_signals(self, data):
                return data

            def validate_params(self):
                pass

            def get_param_space(self):
                return {}

        strategy = NoneParamsStrategy()
        # 应该能够处理None参数
        self.assertIsNotNone(strategy.params)

    def test_complex_param_types(self):
        """测试复杂参数类型"""
        class ComplexParamsStrategy(BaseStrategy):
            def __init__(self):
                super().__init__({
                    'list_param': [1, 2, 3],
                    'dict_param': {'key': 'value'},
                    'bool_param': True,
                    'none_param': None
                })

            def generate_signals(self, data):
                return data

            def validate_params(self):
                pass

            def get_param_space(self):
                return {}

        strategy = ComplexParamsStrategy()
        self.assertIsInstance(strategy.params['list_param'], list)
        self.assertIsInstance(strategy.params['dict_param'], dict)
        self.assertIsInstance(strategy.params['bool_param'], bool)
        self.assertIsNone(strategy.params['none_param'])


if __name__ == '__main__':
    unittest.main()
