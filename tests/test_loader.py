"""
数据加载器测试

测试数据加载功能，包括：
- CSV文件加载
- 日期范围过滤
- 技术指标自动添加
- 数据验证和错误处理
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import tempfile
import os

from stock_trading_system.data.loader import DataLoader
from stock_trading_system.indicators.calculator import IndicatorCalculator


class TestDataLoader:
    """测试DataLoader类"""

    @pytest.fixture
    def sample_csv_data(self):
        """创建示例CSV数据"""
        # 创建100天的示例数据
        dates = pd.date_range(start='2024-01-01', periods=100, freq='D')
        np.random.seed(42)

        data = pd.DataFrame({
            'date': dates,
            'open': np.random.uniform(100, 110, 100),
            'high': np.random.uniform(110, 120, 100),
            'low': np.random.uniform(90, 100, 100),
            'close': np.random.uniform(100, 110, 100),
            'volume': np.random.randint(1000000, 10000000, 100)
        })

        # 确保high >= close >= low
        data['high'] = data[['open', 'close']].max(axis=1) + np.random.uniform(0, 5, 100)
        data['low'] = data[['open', 'close']].min(axis=1) - np.random.uniform(0, 5, 100)

        return data

    @pytest.fixture
    def sample_csv_file(self, sample_csv_data, tmp_path):
        """创建临时CSV文件"""
        csv_file = tmp_path / "test_stock_data.csv"
        sample_csv_data.to_csv(csv_file, index=False)
        return csv_file

    @pytest.fixture
    def malformed_csv_file(self, tmp_path):
        """创建格式错误的CSV文件"""
        csv_file = tmp_path / "malformed_data.csv"
        with open(csv_file, 'w') as f:
            f.write("date,open,high,low,close,volume\n")
            f.write("2024-01-01,100,110,90,105,1000000\n")
            f.write("invalid, data, here\n")  # 无效行
        return csv_file

    @pytest.fixture
    def missing_columns_csv(self, tmp_path):
        """创建缺少必要列的CSV文件"""
        csv_file = tmp_path / "missing_columns.csv"
        with open(csv_file, 'w') as f:
            f.write("date,open,close\n")  # 缺少high, low, volume
            f.write("2024-01-01,100,105\n")
        return csv_file

    def test_load_csv_basic(self, sample_csv_file):
        """测试基本的CSV加载功能"""
        loader = DataLoader(str(sample_csv_file))
        df = loader.load()

        # 验证基本加载
        assert df is not None
        assert len(df) == 100
        assert 'date' in df.columns or df.index.name == 'date'

    def test_load_csv_with_date_index(self, sample_csv_file):
        """测试加载CSV并设置日期索引"""
        loader = DataLoader(str(sample_csv_file), date_column='date')
        df = loader.load()

        # 验证日期索引
        assert df.index.name == 'date'
        assert isinstance(df.index, pd.DatetimeIndex)

    def test_date_range_filter(self, sample_csv_file):
        """测试日期范围过滤"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            start_date='2024-01-10',
            end_date='2024-01-20'
        )
        df = loader.load()

        # 验证日期范围
        assert len(df) == 11  # 1月10日到1月20日（包含两端）
        assert df.index.min() == pd.Timestamp('2024-01-10')
        assert df.index.max() == pd.Timestamp('2024-01-20')

    def test_date_range_filter_single_day(self, sample_csv_file):
        """测试单日过滤"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            start_date='2024-01-15',
            end_date='2024-01-15'
        )
        df = loader.load()

        assert len(df) == 1
        assert df.index[0] == pd.Timestamp('2024-01-15')

    def test_add_indicators_sma(self, sample_csv_file):
        """测试添加SMA指标"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            indicators=[('sma', {'window': 5})]
        )
        df = loader.load()

        # 验证SMA列存在
        assert 'sma_5' in df.columns
        # 验证前4个值为NaN
        assert df['sma_5'].iloc[:4].isna().all()
        # 验证第5个值不为NaN
        assert not pd.isna(df['sma_5'].iloc[4])

    def test_add_indicators_ema(self, sample_csv_file):
        """测试添加EMA指标"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            indicators=[('ema', {'window': 12})]
        )
        df = loader.load()

        assert 'ema_12' in df.columns
        # EMA第一个值可能不是NaN（取决于实现）
        assert len(df['ema_12']) == len(df)

    def test_add_indicators_macd(self, sample_csv_file):
        """测试添加MACD指标"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            indicators=[('macd', {})]
        )
        df = loader.load()

        # 验证MACD组件存在
        assert 'macd' in df.columns
        assert 'macd_signal' in df.columns
        assert 'macd_histogram' in df.columns

    def test_add_indicators_rsi(self, sample_csv_file):
        """测试添加RSI指标"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            indicators=[('rsi', {'period': 14})]
        )
        df = loader.load()

        assert 'rsi_14' in df.columns
        # RSI值应该在0-100之间
        valid_rsi = df['rsi_14'].dropna()
        assert (valid_rsi >= 0).all()
        assert (valid_rsi <= 100).all()

    def test_add_indicators_bollinger_bands(self, sample_csv_file):
        """测试添加布林带指标"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            indicators=[('bollinger_bands', {'window': 20})]
        )
        df = loader.load()

        # 验证布林带组件存在
        assert 'bb_upper' in df.columns
        assert 'bb_middle' in df.columns
        assert 'bb_lower' in df.columns

        # 验证关系：upper >= middle >= lower
        valid_data = df[['bb_upper', 'bb_middle', 'bb_lower']].dropna()
        for _, row in valid_data.iterrows():
            assert row['bb_upper'] >= row['bb_middle']
            assert row['bb_middle'] >= row['bb_lower']

    def test_add_multiple_indicators(self, sample_csv_file):
        """测试添加多个指标"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            indicators=[
                ('sma', {'window': 5}),
                ('ema', {'window': 12}),
                ('rsi', {'period': 14})
            ]
        )
        df = loader.load()

        # 验证所有指标都存在
        assert 'sma_5' in df.columns
        assert 'ema_12' in df.columns
        assert 'rsi_14' in df.columns

    def test_file_not_found(self):
        """测试文件不存在的情况"""
        loader = DataLoader('/nonexistent/file.csv')

        with pytest.raises(FileNotFoundError):
            loader.load()

    def test_invalid_file_format(self, malformed_csv_file):
        """测试无效文件格式"""
        loader = DataLoader(str(malformed_csv_file))

        # 应该抛出异常（解析错误或验证错误）
        with pytest.raises((pd.errors.ParserError, ValueError, TypeError)):
            loader.load()

    def test_missing_required_columns(self, missing_columns_csv):
        """测试缺少必要列的情况"""
        loader = DataLoader(str(missing_columns_csv))

        with pytest.raises(ValueError, match="Required columns"):
            loader.load()

    def test_empty_dataframe(self, tmp_path):
        """测试空CSV文件"""
        csv_file = tmp_path / "empty.csv"
        csv_file.write_text("date,open,high,low,close,volume\n")

        loader = DataLoader(str(csv_file))

        with pytest.raises(ValueError, match="No data"):
            loader.load()

    def test_data_validation_positive_values(self, sample_csv_file):
        """测试数据验证：正值检查"""
        loader = DataLoader(str(sample_csv_file), date_column='date')
        df = loader.load()

        # 验证价格为正数
        assert (df['open'] > 0).all()
        assert (df['high'] > 0).all()
        assert (df['low'] > 0).all()
        assert (df['close'] > 0).all()
        assert (df['volume'] >= 0).all()

    def test_data_validation_high_low_relationship(self, sample_csv_file):
        """测试数据验证：高低价关系"""
        loader = DataLoader(str(sample_csv_file), date_column='date')
        df = loader.load()

        # 验证 high >= low
        assert (df['high'] >= df['low']).all()

    def test_data_validation_price_ranges(self, sample_csv_file):
        """测试数据验证：价格范围"""
        loader = DataLoader(str(sample_csv_file), date_column='date')
        df = loader.load()

        # 验证收盘价在最高价和最低价之间
        assert (df['close'] <= df['high']).all()
        assert (df['close'] >= df['low']).all()

    def test_date_column_not_exists(self, sample_csv_file):
        """测试指定不存在的日期列"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='nonexistent_column'
        )

        with pytest.raises(KeyError):
            loader.load()

    def test_invalid_date_format(self, tmp_path):
        """测试无效的日期格式"""
        csv_file = tmp_path / "invalid_dates.csv"
        with open(csv_file, 'w') as f:
            f.write("date,open,high,low,close,volume\n")
            f.write("invalid_date,100,110,90,105,1000000\n")

        loader = DataLoader(str(csv_file), date_column='date')

        with pytest.raises(ValueError):
            loader.load()

    def test_start_date_after_end_date(self, sample_csv_file):
        """测试开始日期晚于结束日期"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            start_date='2024-01-20',
            end_date='2024-01-10'
        )

        with pytest.raises(ValueError, match="Start date must be before end date"):
            loader.load()

    def test_custom_price_column(self, sample_csv_file):
        """测试自定义价格列（用于指标计算）"""
        # 创建包含'adj_close'列的CSV
        adj_close_data = sample_csv_file.parent / "adj_close_data.csv"
        df = pd.read_csv(sample_csv_file)
        df['adj_close'] = df['close'] * 0.95  # 复权收盘价
        df.to_csv(adj_close_data, index=False)

        loader = DataLoader(
            str(adj_close_data),
            date_column='date',
            price_column='adj_close',
            indicators=[('sma', {'window': 5})]
        )
        loaded_df = loader.load()

        assert 'sma_5' in loaded_df.columns
        # 验证SMA是基于adj_close计算的（需要考虑日期索引）
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        manual_sma = df['adj_close'].rolling(window=5).mean()
        pd.testing.assert_series_equal(
            loaded_df['sma_5'],
            manual_sma,
            check_names=False
        )

    def test_load_with_min_rows(self, sample_csv_file):
        """测试最小行数要求"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            min_rows=50
        )
        df = loader.load()

        # 100行数据应该通过50行的最小要求
        assert len(df) >= 50

    def test_load_with_min_rows_failure(self, sample_csv_file):
        """测试最小行数要求失败"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            start_date='2024-01-01',
            end_date='2024-01-02',  # 只有2天数据
            min_rows=10
        )

        with pytest.raises(ValueError, match="Insufficient data"):
            loader.load()

    def test_data_copy(self, sample_csv_file):
        """测试数据不被意外修改"""
        loader = DataLoader(str(sample_csv_file), date_column='date')
        df1 = loader.load()
        df2 = loader.load()

        # 两次加载应该是独立的副本
        assert df1 is not df2
        pd.testing.assert_frame_equal(df1, df2)

    def test_reproducibility(self, sample_csv_file):
        """测试结果可重现性"""
        loader1 = DataLoader(
            str(sample_csv_file),
            date_column='date',
            indicators=[('sma', {'window': 5})]
        )
        df1 = loader1.load()

        loader2 = DataLoader(
            str(sample_csv_file),
            date_column='date',
            indicators=[('sma', {'window': 5})]
        )
        df2 = loader2.load()

        pd.testing.assert_frame_equal(df1, df2)

    def test_empty_indicators_list(self, sample_csv_file):
        """测试空指标列表"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            indicators=[]
        )
        df = loader.load()

        # 应该只有原始列
        original_cols = {'date', 'open', 'high', 'low', 'close', 'volume'}
        if df.index.name == 'date':
            original_cols.remove('date')
        assert set(df.columns) == original_cols

    def test_invalid_indicator_name(self, sample_csv_file):
        """测试无效的指标名称"""
        loader = DataLoader(
            str(sample_csv_file),
            date_column='date',
            indicators=[('invalid_indicator', {})]
        )

        with pytest.raises(ValueError, match="Unknown indicator"):
            loader.load()
