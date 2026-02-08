"""
订单执行器单元测试

测试订单执行器的功能，包括：
- 滑点计算
- 订单执行（买入/卖出）
- 手续费计算
- 投资组合状态更新
"""

import unittest
import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from stock_trading_system.core.executor import OrderExecutor
from stock_trading_system.core.portfolio import Portfolio


class TestCalculateSlippage(unittest.TestCase):
    """测试滑点计算功能"""

    def setUp(self):
        """测试准备"""
        self.executor = OrderExecutor()

    def test_buy_slippage_positive(self):
        """测试买入时的滑点（价格上涨）"""
        price = 100.0
        slippage = self.executor.calculate_slippage(price, 'buy', 0.001)

        # 买入时价格应该上涨（滑点为正）
        self.assertGreater(slippage, price)
        self.assertAlmostEqual(slippage, 100.1, places=1)

    def test_sell_slippage_negative(self):
        """测试卖出时的滑点（价格下跌）"""
        price = 100.0
        slippage = self.executor.calculate_slippage(price, 'sell', 0.001)

        # 卖出时价格应该下跌（滑点为负）
        self.assertLess(slippage, price)
        self.assertAlmostEqual(slippage, 99.9, places=1)

    def test_slippage_with_custom_rate(self):
        """测试自定义滑点率"""
        price = 100.0
        slippage = self.executor.calculate_slippage(price, 'buy', 0.005)

        self.assertAlmostEqual(slippage, 100.5, places=1)

    def test_invalid_side(self):
        """测试无效的交易方向"""
        with self.assertRaises(ValueError):
            self.executor.calculate_slippage(100.0, 'invalid', 0.001)


class TestCalculateCommission(unittest.TestCase):
    """测试手续费计算功能"""

    def setUp(self):
        """测试准备"""
        self.executor = OrderExecutor(commission_rate=0.0003, min_commission=5.0)

    def test_commission_normal_trade(self):
        """测试正常交易的手续费"""
        price = 100.0
        quantity = 1000
        commission = self.executor.calculate_commission(price, quantity)

        # 100 * 1000 * 0.0003 = 30
        self.assertAlmostEqual(commission, 30.0)

    def test_commission_minimum(self):
        """测试最小手续费"""
        price = 10.0
        quantity = 100
        commission = self.executor.calculate_commission(price, quantity)

        # 10 * 100 * 0.0003 = 0.3 < 5, 应该返回最小值5
        self.assertEqual(commission, 5.0)

    def test_commission_large_trade(self):
        """测试大额交易的手续费"""
        price = 100.0
        quantity = 10000
        commission = self.executor.calculate_commission(price, quantity)

        # 100 * 10000 * 0.0003 = 300
        self.assertAlmostEqual(commission, 300.0)


class TestExecuteBuy(unittest.TestCase):
    """测试买入订单执行"""

    def setUp(self):
        """测试准备"""
        self.portfolio = Portfolio(initial_cash=100000.0)
        self.executor = OrderExecutor(commission_rate=0.0003, min_commission=5.0)

    def test_execute_buy_basic(self):
        """测试基本买入订单"""
        signal = pd.Series({
            'symbol': '000001.SZ',
            'price': 10.0,
            'action': 'buy',
            'confidence': 0.8
        })

        result = self.executor.execute(signal, self.portfolio)

        # 验证执行结果
        self.assertTrue(result['success'])
        self.assertEqual(result['symbol'], '000001.SZ')
        self.assertEqual(result['action'], 'buy')
        self.assertGreater(result['execution_price'], 10.0)  # 包含滑点
        self.assertGreater(result['commission'], 0)

        # 验证投资组合状态
        self.assertIn('000001.SZ', self.portfolio.positions)
        position_quantity = self.portfolio.positions['000001.SZ']
        self.assertGreater(position_quantity, 0)
        self.assertLess(self.portfolio.cash, 100000.0)

    def test_execute_buy_insufficient_funds(self):
        """测试资金不足时的买入"""
        # 设置较小的初始资金
        portfolio = Portfolio(initial_cash=1000.0)

        signal = pd.Series({
            'symbol': '000001.SZ',
            'price': 100.0,
            'action': 'buy',
            'confidence': 0.8
        })

        result = self.executor.execute(signal, portfolio, quantity=100)

        # 应该失败或部分成交
        self.assertFalse(result['success'])
        self.assertEqual(result['reason'], 'insufficient_funds')

    def test_execute_buy_with_quantity(self):
        """测试指定数量的买入"""
        signal = pd.Series({
            'symbol': '000001.SZ',
            'price': 10.0,
            'action': 'buy',
            'confidence': 0.8
        })

        result = self.executor.execute(signal, self.portfolio, quantity=100)

        self.assertTrue(result['success'])
        self.assertEqual(result['quantity'], 100)

        # 验证持仓
        position_quantity = self.portfolio.positions['000001.SZ']
        self.assertEqual(position_quantity, 100)

    def test_execute_buy_add_to_position(self):
        """测试加仓操作"""
        # 第一次买入
        signal = pd.Series({
            'symbol': '000001.SZ',
            'price': 10.0,
            'action': 'buy',
            'confidence': 0.8
        })
        self.executor.execute(signal, self.portfolio, quantity=100)

        first_quantity = self.portfolio.positions['000001.SZ']

        # 第二次买入（加仓）
        signal['price'] = 11.0
        result = self.executor.execute(signal, self.portfolio, quantity=50)

        self.assertTrue(result['success'])
        self.assertEqual(
            self.portfolio.positions['000001.SZ'],
            first_quantity + 50
        )


class TestExecuteSell(unittest.TestCase):
    """测试卖出订单执行"""

    def setUp(self):
        """测试准备"""
        self.portfolio = Portfolio(initial_cash=100000.0)
        self.executor = OrderExecutor(commission_rate=0.0003, min_commission=5.0)

        # 先建立持仓
        self.portfolio.positions['000001.SZ'] = 1000
        self.portfolio.avg_costs['000001.SZ'] = 10.0

    def test_execute_sell_basic(self):
        """测试基本卖出订单"""
        signal = pd.Series({
            'symbol': '000001.SZ',
            'price': 12.0,
            'action': 'sell',
            'confidence': 0.8
        })

        result = self.executor.execute(signal, self.portfolio, quantity=500)

        # 验证执行结果
        self.assertTrue(result['success'])
        self.assertEqual(result['symbol'], '000001.SZ')
        self.assertEqual(result['action'], 'sell')
        self.assertLess(result['execution_price'], 12.0)  # 包含滑点
        self.assertEqual(result['quantity'], 500)

        # 验证投资组合状态
        position_quantity = self.portfolio.positions['000001.SZ']
        self.assertEqual(position_quantity, 500)
        self.assertGreater(self.portfolio.cash, 100000.0)

    def test_execute_sell_full_position(self):
        """测试全部平仓"""
        signal = pd.Series({
            'symbol': '000001.SZ',
            'price': 12.0,
            'action': 'sell',
            'confidence': 0.8
        })

        result = self.executor.execute(signal, self.portfolio)

        self.assertTrue(result['success'])
        self.assertNotIn('000001.SZ', self.portfolio.positions)

    def test_execute_sell_insufficient_position(self):
        """测试持仓不足时的卖出"""
        signal = pd.Series({
            'symbol': '000001.SZ',
            'price': 12.0,
            'action': 'sell',
            'confidence': 0.8
        })

        result = self.executor.execute(signal, self.portfolio, quantity=2000)

        # 应该失败
        self.assertFalse(result['success'])
        self.assertEqual(result['reason'], 'insufficient_position')

    def test_execute_sell_nonexistent_position(self):
        """测试卖出不存在的持仓"""
        signal = pd.Series({
            'symbol': '000002.SZ',
            'price': 12.0,
            'action': 'sell',
            'confidence': 0.8
        })

        result = self.executor.execute(signal, self.portfolio)

        # 应该失败
        self.assertFalse(result['success'])
        self.assertEqual(result['reason'], 'no_position')


class TestPortfolioUpdate(unittest.TestCase):
    """测试投资组合状态更新"""

    def setUp(self):
        """测试准备"""
        self.portfolio = Portfolio(initial_cash=100000.0)
        self.executor = OrderExecutor(commission_rate=0.0003, min_commission=5.0)

    def test_portfolio_value_after_buy(self):
        """测试买入后的投资组合价值"""
        initial_value = self.portfolio.current_value

        signal = pd.Series({
            'symbol': '000001.SZ',
            'price': 10.0,
            'action': 'buy',
            'confidence': 0.8
        })

        result = self.executor.execute(signal, self.portfolio, quantity=100)

        # 总价值应该减少（包含手续费和滑点）
        final_value = self.portfolio.current_value
        self.assertLess(final_value, initial_value)

    def test_portfolio_value_after_sell(self):
        """测试卖出后的投资组合价值"""
        # 先建立持仓
        self.portfolio.positions['000001.SZ'] = 1000
        self.portfolio.avg_costs['000001.SZ'] = 10.0
        initial_value = self.portfolio.current_value

        signal = pd.Series({
            'symbol': '000001.SZ',
            'price': 12.0,
            'action': 'sell',
            'confidence': 0.8
        })

        result = self.executor.execute(signal, self.portfolio, quantity=500)

        # 卖出盈利时，总价值应该增加
        final_value = self.portfolio.current_value
        self.assertGreater(final_value, initial_value)

    def test_cash_update_after_trade(self):
        """测试交易后的现金更新"""
        initial_cash = self.portfolio.cash

        # 买入
        signal = pd.Series({
            'symbol': '000001.SZ',
            'price': 10.0,
            'action': 'buy',
            'confidence': 0.8
        })

        buy_result = self.executor.execute(signal, self.portfolio, quantity=100)
        expected_cash_reduction = (
            buy_result['execution_price'] * 100 + buy_result['commission']
        )

        self.assertAlmostEqual(
            self.portfolio.cash,
            initial_cash - expected_cash_reduction,
            places=1
        )

        # 卖出
        cash_before_sell = self.portfolio.cash
        signal['action'] = 'sell'
        signal['price'] = 12.0

        sell_result = self.executor.execute(signal, self.portfolio, quantity=100)
        expected_cash_increase = (
            sell_result['execution_price'] * 100 - sell_result['commission']
        )

        self.assertAlmostEqual(
            self.portfolio.cash,
            cash_before_sell + expected_cash_increase,
            places=1
        )


class TestExecutionResult(unittest.TestCase):
    """测试执行结果的完整性"""

    def setUp(self):
        """测试准备"""
        self.portfolio = Portfolio(initial_cash=100000.0)
        self.executor = OrderExecutor(commission_rate=0.0003, min_commission=5.0)

    def test_execution_result_fields(self):
        """测试执行结果包含所有必要字段"""
        signal = pd.Series({
            'symbol': '000001.SZ',
            'price': 10.0,
            'action': 'buy',
            'confidence': 0.8
        })

        result = self.executor.execute(signal, self.portfolio, quantity=100)

        # 验证所有必要字段存在
        required_fields = [
            'success', 'symbol', 'action', 'quantity',
            'execution_price', 'commission', 'timestamp'
        ]

        for field in required_fields:
            self.assertIn(field, result)

    def test_execution_result_timestamp(self):
        """测试执行时间戳"""
        import time

        signal = pd.Series({
            'symbol': '000001.SZ',
            'price': 10.0,
            'action': 'buy',
            'confidence': 0.8
        })

        before_time = time.time()
        result = self.executor.execute(signal, self.portfolio, quantity=100)
        after_time = time.time()

        # 验证时间戳在合理范围内
        self.assertGreaterEqual(result['timestamp'], before_time)
        self.assertLessEqual(result['timestamp'], after_time)


if __name__ == '__main__':
    unittest.main()
