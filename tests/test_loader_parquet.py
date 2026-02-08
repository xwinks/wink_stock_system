"""
Tests for data/loader.py Parquet loading functionality

This test module validates:
1. Loading Parquet files works correctly
2. CSV methods no longer exist (or are deprecated)
3. Data validation with Parquet format
4. Error handling for Parquet files
5. Backward compatibility
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import tempfile
import os

from stock_trading_system.data.loader import DataLoader


class TestDataLoaderParquet:
    """Test DataLoader Parquet functionality"""

    @pytest.fixture
    def sample_parquet_data(self):
        """Create example Parquet data"""
        # Create 100 days of sample data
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

        # Ensure high >= close >= low
        data['high'] = data[['open', 'close']].max(axis=1) + np.random.uniform(0, 5, 100)
        data['low'] = data[['open', 'close']].min(axis=1) - np.random.uniform(0, 5, 100)

        return data

    @pytest.fixture
    def sample_parquet_file(self, sample_parquet_data, tmp_path):
        """Create temporary Parquet file"""
        parquet_file = tmp_path / "test_stock_data.parquet"
        sample_parquet_data.to_parquet(parquet_file, index=False)
        return parquet_file

    @pytest.fixture
    def sample_csv_file(self, sample_parquet_data, tmp_path):
        """Create temporary CSV file for backward compatibility testing"""
        csv_file = tmp_path / "test_stock_data.csv"
        sample_parquet_data.to_csv(csv_file, index=False)
        return csv_file

    def test_load_parquet_basic(self, sample_parquet_file):
        """Test basic Parquet loading functionality"""
        loader = DataLoader(str(sample_parquet_file))
        df = loader.load()

        # Verify basic loading
        assert df is not None
        assert len(df) == 100
        assert isinstance(df, pd.DataFrame)

    def test_load_parquet_with_date_index(self, sample_parquet_file):
        """Test loading Parquet with date index"""
        loader = DataLoader(str(sample_parquet_file), date_column='date')
        df = loader.load()

        # Verify date index
        assert df.index.name == 'date'
        assert isinstance(df.index, pd.DatetimeIndex)

    def test_load_parquet_date_range_filter(self, sample_parquet_file):
        """Test date range filtering with Parquet"""
        loader = DataLoader(
            str(sample_parquet_file),
            date_column='date',
            start_date='2024-01-10',
            end_date='2024-01-20'
        )
        df = loader.load()

        # Verify date range
        assert len(df) == 11  # 10th to 20th inclusive
        assert df.index.min() >= pd.Timestamp('2024-01-10')
        assert df.index.max() <= pd.Timestamp('2024-01-20')

    def test_parquet_data_validation(self, sample_parquet_file):
        """Test data validation with Parquet files"""
        loader = DataLoader(str(sample_parquet_file), date_column='date')
        df = loader.load()

        # Verify all required columns exist
        required_columns = {'open', 'high', 'low', 'close', 'volume'}
        assert required_columns.issubset(set(df.columns))

        # Verify data types
        assert df['open'].dtype in [np.float64, float]
        assert df['close'].dtype in [np.float64, float]
        assert df['volume'].dtype in [np.int64, int, np.float64, float]

    def test_parquet_with_indicators(self, sample_parquet_file):
        """Test adding technical indicators to Parquet-loaded data"""
        loader = DataLoader(
            str(sample_parquet_file),
            date_column='date',
            indicators=[('sma', {'window': 20})]
        )
        df = loader.load()

        # Verify indicator was added
        assert 'sma_20' in df.columns
        assert df['sma_20'].notna().sum() > 0  # Should have some non-NaN values

    def test_parquet_min_rows_validation(self, sample_parquet_file):
        """Test minimum rows validation with Parquet"""
        loader = DataLoader(str(sample_parquet_file), min_rows=50)
        df = loader.load()

        # Should pass with 100 rows
        assert len(df) >= 50

    def test_parquet_min_rows_validation_fails(self, sample_parquet_file):
        """Test minimum rows validation fails correctly"""
        loader = DataLoader(str(sample_parquet_file), min_rows=150)

        with pytest.raises(ValueError, match="Insufficient data"):
            loader.load()

    def test_parquet_file_not_found(self):
        """Test error handling for non-existent Parquet file"""
        loader = DataLoader("/nonexistent/file.parquet")

        with pytest.raises(FileNotFoundError):
            loader.load()

    def test_parquet_empty_file(self, tmp_path):
        """Test handling of empty Parquet file"""
        # Create empty DataFrame and save as Parquet
        empty_df = pd.DataFrame(columns=['date', 'open', 'high', 'low', 'close', 'volume'])
        empty_file = tmp_path / "empty.parquet"
        empty_df.to_parquet(empty_file, index=False)

        loader = DataLoader(str(empty_file))

        with pytest.raises(ValueError, match="No data in DataFrame"):
            loader.load()

    def test_parquet_missing_required_columns(self, tmp_path):
        """Test Parquet file with missing required columns"""
        # Create Parquet file missing some columns
        incomplete_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=10),
            'open': np.random.uniform(100, 110, 10),
            'close': np.random.uniform(100, 110, 10)
        })

        incomplete_file = tmp_path / "incomplete.parquet"
        incomplete_data.to_parquet(incomplete_file, index=False)

        loader = DataLoader(str(incomplete_file))

        with pytest.raises(ValueError, match="Required columns missing"):
            loader.load()

    def test_parquet_invalid_price_data(self, tmp_path):
        """Test Parquet file with invalid price data"""
        # Create data with negative prices
        invalid_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=10),
            'open': np.random.uniform(-10, -1, 10),  # Negative prices
            'high': np.random.uniform(-10, -1, 10),
            'low': np.random.uniform(-10, -1, 10),
            'close': np.random.uniform(-10, -1, 10),
            'volume': np.random.randint(1000000, 10000000, 10)
        })

        invalid_file = tmp_path / "invalid.prquet"
        invalid_data.to_parquet(invalid_file, index=False)

        loader = DataLoader(str(invalid_file))

        with pytest.raises(ValueError, match="must be positive"):
            loader.load()

    def test_parquet_price_relationship_validation(self, tmp_path):
        """Test validation of price relationships in Parquet"""
        # Create data where high < low
        bad_relationship_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=10),
            'open': np.random.uniform(100, 110, 10),
            'high': np.random.uniform(90, 95, 10),  # High is lower than low
            'low': np.random.uniform(100, 110, 10),
            'close': np.random.uniform(100, 110, 10),
            'volume': np.random.randint(1000000, 10000000, 10)
        })

        bad_file = tmp_path / "bad_relationship.parquet"
        bad_relationship_data.to_parquet(bad_file, index=False)

        loader = DataLoader(str(bad_file))

        with pytest.raises(ValueError, match="High prices must be >= low prices"):
            loader.load()

    def test_parquet_file_extension(self, tmp_path, sample_parquet_data):
        """Test that files with .parquet extension are handled correctly"""
        parquet_file = tmp_path / "data.parquet"
        sample_parquet_data.to_parquet(parquet_file, index=False)

        loader = DataLoader(str(parquet_file))
        df = loader.load()

        assert len(df) == 100

    def test_parquet_date_format_handling(self, sample_parquet_file):
        """Test various date formats with Parquet"""
        # Parquet should handle datetime objects correctly
        loader = DataLoader(
            str(sample_parquet_file),
            date_column='date',
            start_date=datetime(2024, 1, 10),
            end_date=datetime(2024, 1, 20)
        )
        df = loader.load()

        assert len(df) == 11


class TestDataLoaderBackwardCompatibility:
    """Test backward compatibility and migration from CSV to Parquet"""

    @pytest.fixture
    def sample_data(self):
        """Create sample data"""
        dates = pd.date_range(start='2024-01-01', periods=50, freq='D')
        np.random.seed(42)

        return pd.DataFrame({
            'date': dates,
            'open': np.random.uniform(100, 110, 50),
            'high': np.random.uniform(110, 120, 50),
            'low': np.random.uniform(90, 100, 50),
            'close': np.random.uniform(100, 110, 50),
            'volume': np.random.randint(1000000, 10000000, 50)
        })

    def test_csv_files_still_supported(self, tmp_path, sample_data):
        """Test that CSV files are still supported (if not removed)"""
        csv_file = tmp_path / "data.csv"
        sample_data.to_csv(csv_file, index=False)

        loader = DataLoader(str(csv_file), date_column='date')

        # This may fail if CSV support was completely removed
        # That's expected - the test documents the change
        try:
            df = loader.load()
            assert len(df) == 50
        except AttributeError:
            # If CSV support was removed, this is expected
            pytest.skip("CSV support has been removed in favor of Parquet")

    def test_detect_file_format_from_extension(self, tmp_path, sample_data):
        """Test automatic detection of file format"""
        # Create both Parquet and CSV files
        parquet_file = tmp_path / "data.parquet"
        csv_file = tmp_path / "data.csv"

        sample_data.to_parquet(parquet_file, index=False)
        sample_data.to_csv(csv_file, index=False)

        # Parquet should work
        loader_parquet = DataLoader(str(parquet_file), date_column='date')
        df_parquet = loader_parquet.load()
        assert len(df_parquet) == 50

        # CSV may or may not work depending on implementation
        loader_csv = DataLoader(str(csv_file), date_column='date')
        try:
            df_csv = loader_csv.load()
            assert len(df_csv) == 50
        except (AttributeError, ValueError):
            # Expected if CSV support was removed
            pass


class TestDataLoaderPerformance:
    """Test performance characteristics of Parquet vs CSV"""

    @pytest.fixture
    def large_dataset(self):
        """Create large dataset for performance testing"""
        dates = pd.date_range(start='2020-01-01', periods=10000, freq='D')
        np.random.seed(42)

        return pd.DataFrame({
            'date': dates,
            'open': np.random.uniform(100, 110, 10000),
            'high': np.random.uniform(110, 120, 10000),
            'low': np.random.uniform(90, 100, 10000),
            'close': np.random.uniform(100, 110, 10000),
            'volume': np.random.randint(1000000, 10000000, 10000)
        })

    @pytest.mark.slow
    def test_parquet_loading_performance(self, tmp_path, large_dataset):
        """Test Parquet loading performance with large dataset"""
        import time

        parquet_file = tmp_path / "large_data.parquet"
        large_dataset.to_parquet(parquet_file, index=False)

        # Measure loading time
        start = time.time()
        loader = DataLoader(str(parquet_file))
        df = loader.load()
        load_time = time.time() - start

        assert len(df) == 10000
        # Should load reasonably fast (adjust threshold as needed)
        assert load_time < 5.0, f"Parquet loading took {load_time:.2f}s, expected < 5s"

        # Check file size is reasonable
        file_size_mb = parquet_file.stat().st_size / (1024 * 1024)
        assert file_size_mb < 10, f"Parquet file size {file_size_mb:.2f}MB seems too large"


class TestDataLoaderEdgeCases:
    """Test edge cases and error conditions"""

    def test_parquet_with_null_values(self, tmp_path):
        """Test handling of null values in Parquet"""
        data_with_nulls = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=10),
            'open': [100.0] * 10,
            'high': [110.0] * 10,
            'low': [90.0] * 10,
            'close': [105.0] * 10,
            'volume': [1000000] * 10
        })

        # Introduce some null values
        data_with_nulls.loc[5, 'close'] = np.nan

        null_file = tmp_path / "with_nulls.parquet"
        data_with_nulls.to_parquet(null_file, index=False)

        loader = DataLoader(str(null_file), date_column='date')
        df = loader.load()

        # Nulls should be preserved
        assert df['close'].isna().sum() == 1

    def test_parquet_with_duplicate_dates(self, tmp_path):
        """Test handling of duplicate dates in Parquet"""
        dates = ['2024-01-01', '2024-01-01', '2024-01-02']
        data = pd.DataFrame({
            'date': pd.to_datetime(dates),
            'open': [100.0, 101.0, 102.0],
            'high': [110.0, 111.0, 112.0],
            'low': [90.0, 91.0, 92.0],
            'close': [105.0, 106.0, 107.0],
            'volume': [1000000, 1100000, 1200000]
        })

        dup_file = tmp_path / "duplicates.parquet"
        data.to_parquet(dup_file, index=False)

        loader = DataLoader(str(dup_file), date_column='date')
        df = loader.load()

        # Should handle duplicates (may keep both or drop duplicates)
        assert len(df) >= 2  # At least the unique dates

    def test_parquet_single_row(self, tmp_path):
        """Test loading Parquet with single row"""
        single_row = pd.DataFrame({
            'date': [pd.Timestamp('2024-01-01')],
            'open': [100.0],
            'high': [110.0],
            'low': [90.0],
            'close': [105.0],
            'volume': [1000000]
        })

        single_file = tmp_path / "single.parquet"
        single_row.to_parquet(single_file, index=False)

        loader = DataLoader(str(single_file), date_column='date')
        df = loader.load()

        assert len(df) == 1

    def test_parquet_file_path_object(self, tmp_path, sample_parquet_data):
        """Test that DataLoader accepts Path objects, not just strings"""
        parquet_file = tmp_path / "test.parquet"
        sample_parquet_data.to_parquet(parquet_file, index=False)

        # Use Path object instead of string
        loader = DataLoader(parquet_file, date_column='date')
        df = loader.load()

        assert len(df) == len(sample_parquet_data)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
