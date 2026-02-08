"""
策略注册中心单元测试

测试策略注册中心的注册、获取和列表功能。
"""

import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from stock_trading_system.strategies.registry import (
    STRATEGY_REGISTRY,
    register_strategy,
    get_strategy,
    list_strategies
)
from stock_trading_system.core.base_strategy import BaseStrategy
from stock_trading_system.utils.exceptions import StrategyError
import pandas as pd
import numpy as np


class DummyStrategy1(BaseStrategy):
    """用于测试的虚拟策略1"""

    def __init__(self, params=None):
        default_params = {'period': 10}
        if params:
            default_params.update(params)
        super().__init__(default_params)

    def generate_signals(self, data):
        signals = data.copy()
        signals['signal'] = 0
        return signals


class DummyStrategy2(BaseStrategy):
    """用于测试的虚拟策略2"""

    def __init__(self, params=None):
        default_params = {'threshold': 0.5}
        if params:
            default_params.update(params)
        super().__init__(default_params)

    def generate_signals(self, data):
        signals = data.copy()
        signals['signal'] = 0
        return signals


class TestStrategyRegistry(unittest.TestCase):
    """测试策略注册中心"""

    def setUp(self):
        """测试前准备"""
        # 保存原始注册表状态
        self.original_registry = STRATEGY_REGISTRY.copy()

        # 清空注册表以避免自动初始化的策略干扰测试
        STRATEGY_REGISTRY.clear()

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

    def tearDown(self):
        """测试后清理"""
        # 恢复原始注册表状态
        STRATEGY_REGISTRY.clear()
        STRATEGY_REGISTRY.update(self.original_registry)

    def test_registry_is_dictionary(self):
        """测试注册表是字典类型"""
        self.assertIsInstance(STRATEGY_REGISTRY, dict)

    def test_register_strategy_with_class(self):
        """测试注册策略类"""
        # 注册策略
        register_strategy('dummy1', DummyStrategy1)

        # 验证注册成功
        self.assertIn('dummy1', STRATEGY_REGISTRY)
        self.assertEqual(STRATEGY_REGISTRY['dummy1'], DummyStrategy1)

    def test_register_strategy_with_instance(self):
        """测试注册策略实例"""
        # 创建策略实例
        strategy_instance = DummyStrategy2({'threshold': 0.8})

        # 注册策略
        register_strategy('dummy2', strategy_instance)

        # 验证注册成功
        self.assertIn('dummy2', STRATEGY_REGISTRY)
        self.assertIsInstance(STRATEGY_REGISTRY['dummy2'], DummyStrategy2)

    def test_register_strategy_overwrite(self):
        """测试覆盖已注册的策略"""
        # 第一次注册
        register_strategy('overwrite_test', DummyStrategy1)

        # 覆盖注册
        register_strategy('overwrite_test', DummyStrategy2)

        # 验证已覆盖
        self.assertEqual(STRATEGY_REGISTRY['overwrite_test'], DummyStrategy2)

    def test_register_strategy_invalid_name(self):
        """测试注册无效名称的策略"""
        with self.assertRaises(StrategyError):
            register_strategy('', DummyStrategy1)

        with self.assertRaises(StrategyError):
            register_strategy(None, DummyStrategy1)

    def test_register_strategy_invalid_strategy(self):
        """测试注册无效策略"""
        with self.assertRaises(StrategyError):
            register_strategy('invalid', 'not_a_strategy')

        with self.assertRaises(StrategyError):
            register_strategy('invalid', None)

    def test_get_strategy_by_class(self):
        """测试获取策略类"""
        # 注册策略类
        register_strategy('get_test', DummyStrategy1)

        # 获取策略
        strategy = get_strategy('get_test')

        # 验证返回的是策略实例
        self.assertIsInstance(strategy, DummyStrategy1)
        self.assertIsInstance(strategy, BaseStrategy)

    def test_get_strategy_with_params(self):
        """测试获取策略并传递参数"""
        # 注册策略类
        register_strategy('param_test', DummyStrategy1)

        # 获取策略并传递参数
        strategy = get_strategy('param_test', params={'period': 20})

        # 验证参数已设置
        self.assertEqual(strategy.params['period'], 20)

    def test_get_strategy_already_instance(self):
        """测试获取已注册的策略实例"""
        # 创建并注册策略实例
        instance = DummyStrategy2({'threshold': 0.9})
        register_strategy('instance_test', instance)

        # 获取策略
        strategy = get_strategy('instance_test')

        # 验证返回的是同一个实例
        self.assertIs(strategy, instance)

    def test_get_strategy_not_found(self):
        """测试获取不存在的策略"""
        with self.assertRaises(StrategyError):
            get_strategy('nonexistent_strategy')

    def test_get_strategy_empty_name(self):
        """测试获取空名称的策略"""
        with self.assertRaises(StrategyError):
            get_strategy('')

        with self.assertRaises(StrategyError):
            get_strategy(None)

    def test_list_strategies_empty(self):
        """测试列出策略（空注册表）"""
        # 清空注册表
        STRATEGY_REGISTRY.clear()

        # 获取策略列表
        strategies = list_strategies()

        # 验证返回空列表
        self.assertEqual(len(strategies), 0)
        self.assertIsInstance(strategies, list)

    def test_list_strategies_with_items(self):
        """测试列出策略（有策略）"""
        # 注册多个策略
        register_strategy('strategy1', DummyStrategy1)
        register_strategy('strategy2', DummyStrategy2)

        # 获取策略列表
        strategies = list_strategies()

        # 验证列表内容
        self.assertEqual(len(strategies), 2)
        self.assertIn('strategy1', strategies)
        self.assertIn('strategy2', strategies)

    def test_list_strategies_returns_list(self):
        """测试list_strategies返回列表类型"""
        strategies = list_strategies()
        self.assertIsInstance(strategies, list)

    def test_list_strategies_returns_names(self):
        """测试list_strategies返回策略名称"""
        register_strategy('test_name', DummyStrategy1)

        strategies = list_strategies()

        # 验证返回的是字符串名称
        self.assertIsInstance(strategies[0], str)
        self.assertEqual(strategies[0], 'test_name')

    def test_multiple_registrations_and_retrievals(self):
        """测试多次注册和获取"""
        # 注册多个策略
        strategies_to_register = {
            'strat1': DummyStrategy1,
            'strat2': DummyStrategy2,
            'strat3': DummyStrategy1,
        }

        for name, strategy_class in strategies_to_register.items():
            register_strategy(name, strategy_class)

        # 验证所有策略都已注册
        listed = list_strategies()
        for name in strategies_to_register.keys():
            self.assertIn(name, listed)

        # 获取每个策略并验证类型
        for name, strategy_class in strategies_to_register.items():
            strategy = get_strategy(name)
            self.assertIsInstance(strategy, strategy_class)

    def test_strategy_persistence_across_calls(self):
        """测试策略在不同调用间保持一致"""
        # 注册策略
        register_strategy('persistence_test', DummyStrategy1)

        # 多次获取策略
        strategy1 = get_strategy('persistence_test')
        strategy2 = get_strategy('persistence_test')

        # 验证类型相同
        self.assertIsInstance(strategy1, DummyStrategy1)
        self.assertIsInstance(strategy2, DummyStrategy1)

    def test_strategy_registration_order(self):
        """测试策略注册顺序"""
        # 按特定顺序注册策略
        register_strategy('first', DummyStrategy1)
        register_strategy('second', DummyStrategy2)
        register_strategy('third', DummyStrategy1)

        # 获取列表
        strategies = list_strategies()

        # 验证顺序（Python 3.7+字典保持插入顺序）
        self.assertEqual(strategies[0], 'first')
        self.assertEqual(strategies[1], 'second')
        self.assertEqual(strategies[2], 'third')


if __name__ == '__main__':
    unittest.main()
