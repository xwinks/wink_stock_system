"""
技术指标计算器单元测试

测试各种技术指标的计算功能，包括：
- SMA (简单移动平均线)
- EMA (指数移动平均线)
- MACD (移动平均收敛散度)
- RSI (相对强弱指标)
- Bollinger Bands (布林带)
"""

import unittest
import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from stock_trading_system.indicators.calculator import IndicatorCalculator


class TestSMA(unittest.TestCase):
    """测试简单移动平均线"""

    def setUp(self):
        """测试数据准备"""
        # 创建简单的测试数据
        self.data = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
                             index=pd.date_range('2024-01-01', periods=10))

    def test_sma_basic_calculation(self):
        """测试SMA基本计算正确性"""
        result = IndicatorCalculator.sma(self.data, window=3)

        # 验证第一个有效值（索引2）
        expected_first_valid = (1 + 2 + 3) / 3
        self.assertAlmostEqual(result.iloc[2], expected_first_valid)

        # 验证最后一个值
        expected_last = (8 + 9 + 10) / 3
        self.assertAlmostEqual(result.iloc[-1], expected_last)

    def test_sma_window_5(self):
        """测试不同窗口期"""
        result = IndicatorCalculator.sma(self.data, window=5)

        # 验证第一个有效值（索引4）
        expected_first_valid = (1 + 2 + 3 + 4 + 5) / 5
        self.assertAlmostEqual(result.iloc[4], expected_first_valid)

        # 验证最后一个值
        expected_last = (6 + 7 + 8 + 9 + 10) / 5
        self.assertAlmostEqual(result.iloc[-1], expected_last)

    def test_sma_nan_handling(self):
        """测试空值处理（前window-1个值应为NaN）"""
        result = IndicatorCalculator.sma(self.data, window=3)

        # 前2个值应该是NaN
        self.assertTrue(pd.isna(result.iloc[0]))
        self.assertTrue(pd.isna(result.iloc[1]))

        # 第3个值开始应该有有效值
        self.assertFalse(pd.isna(result.iloc[2]))

    def test_sma_single_value_window(self):
        """测试窗口为1的情况"""
        result = IndicatorCalculator.sma(self.data, window=1)

        # 窗口为1时，SMA应该等于原数据（不考虑dtype差异）
        pd.testing.assert_series_equal(result, self.data, check_dtype=False)

    def test_sma_large_window(self):
        """测试窗口大于数据长度的情况"""
        result = IndicatorCalculator.sma(self.data, window=20)

        # 所有值都应该是NaN
        self.assertTrue(result.isna().all())

    def test_sma_with_real_data(self):
        """测试使用真实股票价格数据"""
        # 模拟真实股票价格数据
        prices = pd.Series([
            100.5, 101.2, 100.8, 102.1, 101.9,
            102.5, 103.0, 102.8, 103.5, 104.0
        ], index=pd.date_range('2024-01-01', periods=10))

        result = IndicatorCalculator.sma(prices, window=5)

        # 验证第一个有效值
        expected = (100.5 + 101.2 + 100.8 + 102.1 + 101.9) / 5
        self.assertAlmostEqual(result.iloc[4], expected, places=2)


class TestEMA(unittest.TestCase):
    """测试指数移动平均线"""

    def setUp(self):
        """测试数据准备"""
        self.data = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
                             index=pd.date_range('2024-01-01', periods=10))

    def test_ema_basic_calculation(self):
        """测试EMA基本计算正确性"""
        result = IndicatorCalculator.ema(self.data, window=3)

        # 验证返回的是Series
        self.assertIsInstance(result, pd.Series)

        # 验证长度相同
        self.assertEqual(len(result), len(self.data))

        # EMA不应该有NaN（除了可能的第一个值）
        self.assertTrue(result.notna().sum() > 0)

    def test_ema_window_5(self):
        """测试不同窗口期"""
        result = IndicatorCalculator.ema(self.data, window=5)

        # 验证长度
        self.assertEqual(len(result), len(self.data))

        # 验证最后一个值不为NaN
        self.assertFalse(pd.isna(result.iloc[-1]))

    def test_ema_vs_sma_sensitivity(self):
        """测试EMA比SMA更敏感（反应更快）"""
        ema = IndicatorCalculator.ema(self.data, window=5)
        sma = IndicatorCalculator.sma(self.data, window=5)

        # 在上升趋势中，EMA应该高于SMA（因为给近期价格更高权重）
        # 比较最后几个值
        self.assertGreater(ema.iloc[-1], sma.iloc[-1])

    def test_ema_smoothing(self):
        """测试EMA平滑效果"""
        ema_short = IndicatorCalculator.ema(self.data, window=3)
        ema_long = IndicatorCalculator.ema(self.data, window=10)

        # 短期EMA应该比长期EMA更敏感，变化更大
        # 在上升趋势中，短期EMA应该更高
        self.assertGreater(ema_short.iloc[-1], ema_long.iloc[-1])

    def test_ema_with_constant_data(self):
        """测试常数数据的EMA"""
        constant_data = pd.Series([10] * 10)
        result = IndicatorCalculator.ema(constant_data, window=5)

        # 常数数据的EMA应该等于该常数
        self.assertTrue(all(result == 10))

    def test_ema_with_real_prices(self):
        """测试使用真实股票价格"""
        prices = pd.Series([
            100.0, 101.5, 100.8, 102.0, 103.5,
            102.8, 104.0, 103.5, 105.0, 106.0
        ], index=pd.date_range('2024-01-01', periods=10))

        ema = IndicatorCalculator.ema(prices, window=5)

        # 验证最后一个值不为NaN且在合理范围内
        self.assertFalse(pd.isna(ema.iloc[-1]))
        self.assertGreater(ema.iloc[-1], prices.mean())


class TestMACD(unittest.TestCase):
    """测试MACD指标"""

    def setUp(self):
        """测试数据准备"""
        # 创建有趋势的测试数据
        np.random.seed(42)
        trend = np.linspace(100, 120, 50)
        noise = np.random.randn(50) * 2
        self.data = pd.Series(
            trend + noise,
            index=pd.date_range('2024-01-01', periods=50)
        )

    def test_macd_return_structure(self):
        """测试MACD返回dict包含三个键"""
        result = IndicatorCalculator.macd(self.data)

        # 验证返回类型
        self.assertIsInstance(result, dict)

        # 验证包含三个键
        self.assertIn('macd', result)
        self.assertIn('signal', result)
        self.assertIn('histogram', result)

    def test_macd_components_are_series(self):
        """测试MACD各组件都是Series"""
        result = IndicatorCalculator.macd(self.data)

        self.assertIsInstance(result['macd'], pd.Series)
        self.assertIsInstance(result['signal'], pd.Series)
        self.assertIsInstance(result['histogram'], pd.Series)

    def test_macd_formula(self):
        """测试MACD = ema_fast - ema_slow"""
        fast, slow, signal_period = 12, 26, 9
        result = IndicatorCalculator.macd(self.data, fast=fast, slow=slow, signal=signal_period)

        # 手动计算EMA
        ema_fast = IndicatorCalculator.ema(self.data, window=fast)
        ema_slow = IndicatorCalculator.ema(self.data, window=slow)
        expected_macd = ema_fast - ema_slow

        # 验证MACD计算
        pd.testing.assert_series_equal(
            result['macd'],
            expected_macd,
            check_names=False
        )

    def test_macd_histogram_formula(self):
        """测试histogram = macd - signal"""
        result = IndicatorCalculator.macd(self.data)

        # 验证histogram计算
        expected_histogram = result['macd'] - result['signal']
        pd.testing.assert_series_equal(
            result['histogram'],
            expected_histogram,
            check_names=False
        )

    def test_macd_custom_parameters(self):
        """测试不同参数组合"""
        result = IndicatorCalculator.macd(self.data, fast=5, slow=10, signal=3)

        # 验证返回结构
        self.assertIn('macd', result)
        self.assertIn('signal', result)
        self.assertIn('histogram', result)

        # 验证数据长度
        self.assertEqual(len(result['macd']), len(self.data))

    def test_macd_with_trend_data(self):
        """测试使用趋势数据"""
        # 上升趋势数据
        uptrend = pd.Series(np.linspace(100, 150, 50))
        result = IndicatorCalculator.macd(uptrend)

        # 在上升趋势中，MACD应该主要是正值（快速EMA > 慢速EMA）
        positive_macd = (result['macd'] > 0).sum()
        self.assertGreater(positive_macd, len(result['macd']) / 2)

    def test_macd_signal_smoothness(self):
        """测试Signal线比MACD更平滑"""
        result = IndicatorCalculator.macd(self.data)

        # Signal线的波动应该小于MACD线
        macd_std = result['macd'].std()
        signal_std = result['signal'].std()

        self.assertLess(signal_std, macd_std)


class TestRSI(unittest.TestCase):
    """测试RSI相对强弱指标"""

    def setUp(self):
        """测试数据准备"""
        # 创建有涨跌的测试数据
        self.data = pd.Series([
            100, 102, 101, 103, 105, 104, 106, 108, 107, 109,
            111, 110, 112, 114, 113, 115, 117, 116, 118, 120
        ], index=pd.date_range('2024-01-01', periods=20))

    def test_rsi_range(self):
        """测试RSI值在0-100之间"""
        result = IndicatorCalculator.rsi(self.data, period=14)

        # 验证RSI值在0-100之间
        valid_values = result.dropna()
        self.assertTrue((valid_values >= 0).all())
        self.assertTrue((valid_values <= 100).all())

    def test_rsi_basic_calculation(self):
        """测试RSI基本计算"""
        result = IndicatorCalculator.rsi(self.data, period=14)

        # 验证返回类型
        self.assertIsInstance(result, pd.Series)

        # 验证长度
        self.assertEqual(len(result), len(self.data))

    def test_rsi_overbought_oversold(self):
        """测试超买超卖区域"""
        # 创建持续上涨的数据（应该产生高RSI）
        uptrend_data = pd.Series(np.linspace(100, 200, 30))
        rsi = IndicatorCalculator.rsi(uptrend_data, period=14)

        # 在持续上涨趋势中，RSI应该较高
        valid_rsi = rsi.dropna()
        if len(valid_rsi) > 0:
            self.assertGreater(valid_rsi.iloc[-1], 50)

        # 创建持续下跌的数据（应该产生低RSI）
        downtrend_data = pd.Series(np.linspace(200, 100, 30))
        rsi = IndicatorCalculator.rsi(downtrend_data, period=14)

        # 在持续下跌趋势中，RSI应该较低
        valid_rsi = rsi.dropna()
        if len(valid_rsi) > 0:
            self.assertLess(valid_rsi.iloc[-1], 50)

    def test_rsi_different_periods(self):
        """测试不同周期"""
        rsi_14 = IndicatorCalculator.rsi(self.data, period=14)
        rsi_7 = IndicatorCalculator.rsi(self.data, period=7)

        # 验证都是Series
        self.assertIsInstance(rsi_14, pd.Series)
        self.assertIsInstance(rsi_7, pd.Series)

        # 短周期RSI通常波动更大
        self.assertEqual(len(rsi_14), len(self.data))
        self.assertEqual(len(rsi_7), len(self.data))

    def test_rsi_with_constant_data(self):
        """测试常数数据的RSI"""
        # RSI对常数数据的处理
        constant_data = pd.Series([100] * 30)

        # 这可能产生NaN或特定值，取决于实现
        result = IndicatorCalculator.rsi(constant_data, period=14)

        # 至少应该返回Series
        self.assertIsInstance(result, pd.Series)

    def test_rsi_nan_handling(self):
        """测试RSI对NaN的处理"""
        # 前period个数据点应该产生NaN
        result = IndicatorCalculator.rsi(self.data, period=14)

        # 至少前几个值应该是NaN
        self.assertTrue(pd.isna(result.iloc[0]))

    def test_rsi_formula_components(self):
        """测试RSI公式组件"""
        # 创建简单的可验证数据
        data = pd.Series([100, 102, 104, 106, 108, 110, 112, 114, 116, 118,
                         120, 122, 124, 126, 128, 130, 132, 134, 136, 138])

        result = IndicatorCalculator.rsi(data, period=14)

        # 在持续上涨的情况下，RSI应该接近100（或至少大于50）
        valid_values = result.dropna()
        if len(valid_values) > 0:
            # 持续上涨应该产生高RSI
            self.assertGreater(valid_values.iloc[-1], 70)


class TestBollingerBands(unittest.TestCase):
    """测试布林带指标"""

    def setUp(self):
        """测试数据准备"""
        np.random.seed(42)
        # 创建波动数据
        self.data = pd.Series(
            100 + np.random.randn(50) * 5,
            index=pd.date_range('2024-01-01', periods=50)
        )

    def test_bollinger_bands_return_structure(self):
        """测试布林带返回dict包含三个键"""
        result = IndicatorCalculator.bollinger_bands(self.data)

        # 验证返回类型和结构
        self.assertIsInstance(result, dict)
        self.assertIn('upper', result)
        self.assertIn('middle', result)
        self.assertIn('lower', result)

    def test_bollinger_bands_components_are_series(self):
        """测试布林带各组件都是Series"""
        result = IndicatorCalculator.bollinger_bands(self.data)

        self.assertIsInstance(result['upper'], pd.Series)
        self.assertIsInstance(result['middle'], pd.Series)
        self.assertIsInstance(result['lower'], pd.Series)

    def test_bollinger_middle_is_sma(self):
        """测试middle = SMA"""
        window = 20
        result = IndicatorCalculator.bollinger_bands(self.data, window=window)

        # 计算SMA
        expected_sma = IndicatorCalculator.sma(self.data, window=window)

        # 验证middle等于SMA
        pd.testing.assert_series_equal(
            result['middle'],
            expected_sma,
            check_names=False
        )

    def test_bollinger_upper_formula(self):
        """测试upper = middle + num_std * std"""
        window = 20
        num_std = 2
        result = IndicatorCalculator.bollinger_bands(self.data, window=window, num_std=num_std)

        # 手动计算upper band
        rolling_std = self.data.rolling(window=window).std()
        expected_upper = result['middle'] + num_std * rolling_std

        # 验证upper band计算
        pd.testing.assert_series_equal(
            result['upper'],
            expected_upper,
            check_names=False
        )

    def test_bollinger_lower_formula(self):
        """测试lower = middle - num_std * std"""
        window = 20
        num_std = 2
        result = IndicatorCalculator.bollinger_bands(self.data, window=window, num_std=num_std)

        # 手动计算lower band
        rolling_std = self.data.rolling(window=window).std()
        expected_lower = result['middle'] - num_std * rolling_std

        # 验证lower band计算
        pd.testing.assert_series_equal(
            result['lower'],
            expected_lower,
            check_names=False
        )

    def test_bollinger_band_relationship(self):
        """测试上轨 > 中轨 > 下轨"""
        result = IndicatorCalculator.bollinger_bands(self.data, window=20, num_std=2)

        # 验证上轨 >= 中轨 >= 下轨
        valid_data = pd.DataFrame({
            'upper': result['upper'],
            'middle': result['middle'],
            'lower': result['lower']
        }).dropna()

        for idx, row in valid_data.iterrows():
            self.assertGreaterEqual(row['upper'], row['middle'])
            self.assertGreaterEqual(row['middle'], row['lower'])

    def test_bollinger_band_width(self):
        """测试带宽计算"""
        num_std = 2
        result = IndicatorCalculator.bollinger_bands(self.data, window=20, num_std=num_std)

        # 带宽应该是 2 * num_std * std * 2 = 4 * num_std * std
        # 但实际是 upper - lower = 2 * num_std * std
        expected_width = 2 * num_std * self.data.rolling(window=20).std()
        actual_width = result['upper'] - result['lower']

        pd.testing.assert_series_equal(
            actual_width,
            expected_width,
            check_names=False
        )

    def test_bollinger_custom_parameters(self):
        """测试自定义参数"""
        result = IndicatorCalculator.bollinger_bands(self.data, window=10, num_std=1.5)

        # 验证返回结构
        self.assertIn('upper', result)
        self.assertIn('middle', result)
        self.assertIn('lower', result)

        # 验证数据长度
        self.assertEqual(len(result['upper']), len(self.data))

    def test_bollinger_price_containment(self):
        """测试价格大部分时间在布林带内"""
        result = IndicatorCalculator.bollinger_bands(self.data, window=20, num_std=2)

        # 创建验证DataFrame
        df = pd.DataFrame({
            'price': self.data,
            'upper': result['upper'],
            'lower': result['lower']
        }).dropna()

        # 统计价格超出布林带的次数（理论上应该约5%）
        outside_bands = ((df['price'] > df['upper']) | (df['price'] < df['lower'])).sum()

        # 大部分价格应该在布林带内
        containment_ratio = 1 - (outside_bands / len(df))
        self.assertGreater(containment_ratio, 0.8)  # 至少80%在带内


class TestEdgeCases(unittest.TestCase):
    """测试边界情况和异常处理"""

    def test_sma_invalid_window(self):
        """测试SMA无效窗口期"""
        data = pd.Series([1, 2, 3, 4, 5])

        with self.assertRaises(ValueError):
            IndicatorCalculator.sma(data, window=0)

        with self.assertRaises(ValueError):
            IndicatorCalculator.sma(data, window=-1)

    def test_ema_invalid_window(self):
        """测试EMA无效窗口期"""
        data = pd.Series([1, 2, 3, 4, 5])

        with self.assertRaises(ValueError):
            IndicatorCalculator.ema(data, window=0)

        with self.assertRaises(ValueError):
            IndicatorCalculator.ema(data, window=-1)

    def test_macd_invalid_parameters(self):
        """测试MACD无效参数"""
        data = pd.Series([1, 2, 3, 4, 5])

        # fast >= slow
        with self.assertRaises(ValueError):
            IndicatorCalculator.macd(data, fast=26, slow=12)

        # fast <= 0
        with self.assertRaises(ValueError):
            IndicatorCalculator.macd(data, fast=0, slow=26)

        # slow <= 0
        with self.assertRaises(ValueError):
            IndicatorCalculator.macd(data, fast=12, slow=0)

        # signal <= 0
        with self.assertRaises(ValueError):
            IndicatorCalculator.macd(data, fast=12, slow=26, signal=0)

    def test_rsi_invalid_period(self):
        """测试RSI无效周期"""
        data = pd.Series([1, 2, 3, 4, 5])

        with self.assertRaises(ValueError):
            IndicatorCalculator.rsi(data, period=0)

        with self.assertRaises(ValueError):
            IndicatorCalculator.rsi(data, period=-1)

    def test_bollinger_bands_invalid_parameters(self):
        """测试布林带无效参数"""
        data = pd.Series([1, 2, 3, 4, 5])

        # window <= 0
        with self.assertRaises(ValueError):
            IndicatorCalculator.bollinger_bands(data, window=0)

        # num_std <= 0
        with self.assertRaises(ValueError):
            IndicatorCalculator.bollinger_bands(data, window=20, num_std=0)


class TestIntegration(unittest.TestCase):
    """集成测试：使用真实数据测试所有指标"""

    def setUp(self):
        """准备真实股票价格数据"""
        # 模拟真实的股票价格走势
        np.random.seed(123)
        dates = pd.date_range('2024-01-01', periods=100)

        # 创建更真实的价格序列（随机游走）
        returns = np.random.normal(0.001, 0.02, 100)
        price_path = [100]
        for ret in returns[1:]:
            price_path.append(price_path[-1] * (1 + ret))

        self.prices = pd.Series(price_path, index=dates)

    def test_all_indicators_work_together(self):
        """测试所有指标可以一起工作"""
        # 计算所有指标
        sma = IndicatorCalculator.sma(self.prices, window=20)
        ema = IndicatorCalculator.ema(self.prices, window=20)
        macd = IndicatorCalculator.macd(self.prices)
        rsi = IndicatorCalculator.rsi(self.prices, period=14)
        bb = IndicatorCalculator.bollinger_bands(self.prices, window=20)

        # 验证所有指标都返回了数据
        self.assertIsNotNone(sma)
        self.assertIsNotNone(ema)
        self.assertIsNotNone(macd)
        self.assertIsNotNone(rsi)
        self.assertIsNotNone(bb)

    def test_indicator_alignment(self):
        """测试指标之间的对齐"""
        sma = IndicatorCalculator.sma(self.prices, window=20)
        ema = IndicatorCalculator.ema(self.prices, window=20)
        bb = IndicatorCalculator.bollinger_bands(self.prices, window=20)

        # 验证所有指标有相同的索引
        pd.testing.assert_index_equal(sma.index, self.prices.index)
        pd.testing.assert_index_equal(ema.index, self.prices.index)
        pd.testing.assert_index_equal(bb['upper'].index, self.prices.index)

    def test_edge_case_small_data(self):
        """测试小数据集的边界情况"""
        small_data = pd.Series([100, 101, 102, 103, 104])

        # SMA和EMA应该能处理
        sma = IndicatorCalculator.sma(small_data, window=3)
        ema = IndicatorCalculator.ema(small_data, window=3)

        self.assertEqual(len(sma), len(small_data))
        self.assertEqual(len(ema), len(small_data))

    def test_edge_case_single_value(self):
        """测试单个值的边界情况"""
        single_value = pd.Series([100.0])

        # 应该不会崩溃
        sma = IndicatorCalculator.sma(single_value, window=1)
        ema = IndicatorCalculator.ema(single_value, window=1)

        self.assertEqual(len(sma), 1)
        self.assertEqual(len(ema), 1)

    def test_indicator_consistency(self):
        """测试指标的一致性"""
        # 相同参数多次计算应该得到相同结果
        sma1 = IndicatorCalculator.sma(self.prices, window=20)
        sma2 = IndicatorCalculator.sma(self.prices, window=20)

        pd.testing.assert_series_equal(sma1, sma2)

        ema1 = IndicatorCalculator.ema(self.prices, window=20)
        ema2 = IndicatorCalculator.ema(self.prices, window=20)

        pd.testing.assert_series_equal(ema1, ema2)

    def test_realistic_values(self):
        """测试指标返回的值在合理范围内"""
        sma = IndicatorCalculator.sma(self.prices, window=20)
        ema = IndicatorCalculator.ema(self.prices, window=20)
        rsi = IndicatorCalculator.rsi(self.prices, period=14)
        bb = IndicatorCalculator.bollinger_bands(self.prices, window=20)

        # SMA和EMA应该在价格范围内
        self.assertGreater(sma.dropna().min(), self.prices.min() * 0.9)
        self.assertLess(sma.dropna().max(), self.prices.max() * 1.1)

        self.assertGreater(ema.dropna().min(), self.prices.min() * 0.9)
        self.assertLess(ema.dropna().max(), self.prices.max() * 1.1)

        # RSI应该在0-100之间
        rsi_valid = rsi.dropna()
        self.assertTrue((rsi_valid >= 0).all())
        self.assertTrue((rsi_valid <= 100).all())


if __name__ == '__main__':
    unittest.main()
