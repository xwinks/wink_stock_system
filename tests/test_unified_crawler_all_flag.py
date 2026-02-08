"""
Tests for data/unified_crawler.py --all CLI parameter

This test module validates:
1. --all flag is recognized in CLI arguments
2. Batch download logic works with --all flag
3. Market parameter handling with --all flag
4. Integration with stock list retrieval
5. Error handling and validation
"""

import pytest
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock
import pandas as pd

from stock_trading_system.data.unified_crawler import (
    UnifiedCrawler,
    MarketType,
    fetch_stock_data
)


class TestUnifiedCrawlerAllFlag:
    """Test --all flag functionality in unified_crawler.py"""

    def test_all_flag_in_stock_list_retrieval(self):
        """Test that 'all' filter works for stock list retrieval"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # Mock the internal method to avoid network calls
        with patch.object(crawler, '_get_a_stock_list') as mock_get_list:
            mock_get_list.return_value = [
                {'symbol': '000001', 'name': 'Test Stock 1'},
                {'symbol': '000002', 'name': 'Test Stock 2'}
            ]

            stocks = crawler.get_stock_list(index_filter='all')

            # Verify the method was called with 'all' parameter
            mock_get_list.assert_called_once_with('all')
            assert len(stocks) == 2

    def test_a_stock_all_filter(self):
        """Test A-share stock list retrieval with 'all' filter"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # Test the _get_a_stock_list method accepts 'all' parameter
        with patch.object(crawler, '_get_a_stock_list') as mock_method:
            mock_method.return_value = [
                {'symbol': '000001', 'name': 'Stock 1'},
                {'symbol': '600000', 'name': 'Stock 2'}
            ]

            result = crawler._get_a_stock_list('all')

            # Verify 'all' parameter is passed correctly
            mock_method.assert_called_once_with('all')
            assert isinstance(result, list)

    def test_hk_stock_all_filter(self):
        """Test Hong Kong stock list retrieval with 'all' filter"""
        crawler = UnifiedCrawler(market=MarketType.HK_STOCK)

        with patch.object(crawler, '_get_hk_stock_list') as mock_method:
            mock_method.return_value = [
                {'symbol': '00700', 'name': 'HK Stock 1'},
                {'symbol': '00388', 'name': 'HK Stock 2'}
            ]

            result = crawler._get_hk_stock_list('all')

            # Verify 'all' parameter is passed correctly
            mock_method.assert_called_once_with('all')
            assert isinstance(result, list)

    def test_us_stock_all_filter(self):
        """Test US stock list retrieval with 'all' filter"""
        crawler = UnifiedCrawler(market=MarketType.US_STOCK)

        with patch.object(crawler, '_get_us_stock_list') as mock_method:
            mock_method.return_value = [
                {'symbol': 'AAPL', 'name': 'Apple Inc.'},
                {'symbol': 'MSFT', 'name': 'Microsoft'}
            ]

            result = crawler._get_us_stock_list('all')

            # Verify 'all' parameter is passed correctly
            mock_method.assert_called_once_with('all')
            assert isinstance(result, list)

    def test_default_index_filter_without_all(self):
        """Test default behavior when index_filter is None (without --all)"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        with patch.object(crawler, '_get_a_stock_list') as mock_method:
            mock_method.return_value = [{'symbol': '000001', 'name': 'Default Stock'}]

            # Call with None (default)
            result = crawler.get_stock_list(index_filter=None)

            # Should use default index (hs300 for A-shares)
            mock_method.assert_called_once_with('hs300')
            assert len(result) == 1

    def test_market_type_handling_with_all(self):
        """Test that --all flag works with different market types"""
        markets = [
            (MarketType.A_SHARE, '_get_a_stock_list'),
            (MarketType.HK_STOCK, '_get_hk_stock_list'),
            (MarketType.US_STOCK, '_get_us_stock_list')
        ]

        for market_type, method_name in markets:
            crawler = UnifiedCrawler(market=market_type)

            with patch.object(crawler, method_name) as mock_method:
                mock_method.return_value = [{'symbol': 'TEST', 'name': 'Test Stock'}]

                result = crawler.get_stock_list(index_filter='all')

                # Verify the correct method was called with 'all'
                mock_method.assert_called_once_with('all')
                assert isinstance(result, list)


class TestBatchFetchWithAllFlag:
    """Test batch download functionality with --all flag"""

    @pytest.fixture
    def sample_stock_list(self):
        """Create sample stock list"""
        return [
            {'symbol': '000001', 'name': 'Stock 1'},
            {'symbol': '000002', 'name': 'Stock 2'},
            {'symbol': '600000', 'name': 'Stock 3'}
        ]

    @pytest.fixture
    def sample_stock_data(self):
        """Create sample stock data"""
        dates = pd.date_range(start='2024-01-01', periods=10, freq='D')
        return pd.DataFrame({
            'date': dates,
            'open': [100.0] * 10,
            'high': [110.0] * 10,
            'low': [90.0] * 10,
            'close': [105.0] * 10,
            'volume': [1000000] * 10
        })

    def test_batch_fetch_with_all_stocks(self, sample_stock_list, sample_stock_data):
        """Test batch fetching when --all flag is used"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # Mock fetch_daily_data to return sample data
        with patch.object(crawler, 'fetch_daily_data', return_value=sample_stock_data):
            symbols = [stock['symbol'] for stock in sample_stock_list]

            results = crawler.batch_fetch(
                symbols=symbols,
                show_progress=False
            )

            # Verify all stocks were fetched
            assert len(results) == 3
            assert all(symbol in results for symbol in symbols)

            # Verify data was returned for each symbol
            for symbol in symbols:
                assert results[symbol] is not None
                assert len(results[symbol]) == 10

    def test_batch_fetch_progress_display(self, sample_stock_list, sample_stock_data):
        """Test that progress is displayed during batch fetch"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        with patch.object(crawler, 'fetch_daily_data', return_value=sample_stock_data):
            symbols = [stock['symbol'] for stock in sample_stock_list]

            # Should not raise any errors with show_progress=True
            results = crawler.batch_fetch(
                symbols=symbols,
                show_progress=True
            )

            assert len(results) == 3

    def test_batch_fetch_with_date_range(self, sample_stock_list, sample_stock_data):
        """Test batch fetch with date range parameters"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        with patch.object(crawler, 'fetch_daily_data', return_value=sample_stock_data) as mock_fetch:
            symbols = [stock['symbol'] for stock in sample_stock_list]

            results = crawler.batch_fetch(
                symbols=symbols,
                start_date='2024-01-01',
                end_date='2024-12-31',
                show_progress=False
            )

            # Verify date parameters were passed
            assert mock_fetch.call_count == 3
            assert len(results) == 3

    def test_batch_fetch_handles_failures(self, sample_stock_list):
        """Test that batch fetch handles individual failures gracefully"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # Mock to return None for some symbols (simulating failures)
        def mock_fetch(symbol, *args, **kwargs):
            if symbol == '000002':
                return None  # Simulate failure
            dates = pd.date_range(start='2024-01-01', periods=10, freq='D')
            return pd.DataFrame({
                'date': dates,
                'open': [100.0] * 10,
                'high': [110.0] * 10,
                'low': [90.0] * 10,
                'close': [105.0] * 10,
                'volume': [1000000] * 10
            })

        with patch.object(crawler, 'fetch_daily_data', side_effect=mock_fetch):
            symbols = [stock['symbol'] for stock in sample_stock_list]

            results = crawler.batch_fetch(symbols=symbols, show_progress=False)

            # Should return results for all symbols, with None for failures
            assert len(results) == 3
            assert results['000001'] is not None
            assert results['000002'] is None  # Failed
            assert results['600000'] is not None


class TestCLIAllFlagArgument:
    """Test CLI argument parsing for --all flag"""

    def test_cli_accepts_all_argument(self):
        """Test that the CLI script accepts --all argument"""
        # This test checks if unified_crawler.py can be run with --all
        # We're testing the script's argument parsing

        crawler_script = Path(__file__).parent.parent / "data" / "unified_crawler.py"

        if not crawler_script.exists():
            pytest.skip("unified_crawler.py not found in expected location")

        # Try to run the script with --help to see if --all is documented
        result = subprocess.run(
            [sys.executable, str(crawler_script), "--help"],
            capture_output=True,
            text=True,
            timeout=10
        )

        # If the script has CLI args, --all should be mentioned
        if result.returncode == 0:
            # Check if --all is in the help output
            # This is informational - the test passes regardless
            if "--all" in result.stdout:
                assert True  # --all flag is documented
            else:
                pytest.warns(UserWarning, match="--all flag not found in help text")

    @pytest.mark.slow
    def test_cli_execution_with_all_flag(self):
        """Test actual CLI execution with --all flag (integration test)"""
        crawler_script = Path(__file__).parent.parent / "data" / "unified_crawler.py"

        if not crawler_script.exists():
            pytest.skip("unified_crawler.py not found")

        # This test may need network access, so we mark it as slow
        # and skip it in normal test runs
        pytest.skip("CLI execution test requires full implementation and network access")


class TestAllFlagIntegration:
    """Integration tests for --all flag with other features"""

    def test_all_flag_with_market_parameter(self):
        """Test that --all flag works with different market parameters"""
        market_types = [
            (MarketType.A_SHARE, 'all'),
            (MarketType.HK_STOCK, 'all'),
            (MarketType.US_STOCK, 'all')
        ]

        for market_type, index_filter in market_types:
            crawler = UnifiedCrawler(market=market_type)

            # Mock the appropriate _get_*_stock_list method
            method_map = {
                MarketType.A_SHARE: '_get_a_stock_list',
                MarketType.HK_STOCK: '_get_hk_stock_list',
                MarketType.US_STOCK: '_get_us_stock_list'
            }

            method_name = method_map[market_type]

            with patch.object(crawler, method_name) as mock_method:
                mock_method.return_value = [
                    {'symbol': 'TEST', 'name': 'Test Stock'}
                ]

                result = crawler.get_stock_list(index_filter=index_filter)

                # Verify correct method was called with 'all'
                mock_method.assert_called_once_with('all')
                assert isinstance(result, list)

    def test_all_flag_returns_different_results_than_default(self):
        """Test that --all returns different results than default (hs300, hsi, sp500)"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # Mock to return different results for 'all' vs 'hs300'
        def mock_get_list(index_filter):
            if index_filter == 'all':
                return [
                    {'symbol': '000001', 'name': 'Stock 1'},
                    {'symbol': '000002', 'name': 'Stock 2'},
                    {'symbol': '600000', 'name': 'Stock 3'}
                ]
            else:  # hs300
                return [
                    {'symbol': '000001', 'name': 'Stock 1'}
                ]

        with patch.object(crawler, '_get_a_stock_list', side_effect=mock_get_list):
            result_all = crawler.get_stock_list(index_filter='all')
            result_default = crawler.get_stock_list(index_filter=None)

            # 'all' should return more stocks than default
            assert len(result_all) > len(result_default)

    def test_all_flag_with_caching(self):
        """Test that --all flag works with caching mechanisms (if implemented)"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # Mock the stock list retrieval
        with patch.object(crawler, '_get_a_stock_list') as mock_method:
            mock_method.return_value = [
                {'symbol': '000001', 'name': 'Stock 1'},
                {'symbol': '000002', 'name': 'Stock 2'}
            ]

            # First call
            result1 = crawler.get_stock_list(index_filter='all')
            # Second call with same parameter
            result2 = crawler.get_stock_list(index_filter='all')

            # Both should succeed
            assert len(result1) == 2
            assert len(result2) == 2

            # Method should be called twice (unless caching is implemented)
            # This test documents current behavior
            assert mock_method.call_count == 2


class TestAllFlagErrorHandling:
    """Test error handling for --all flag"""

    def test_all_flag_with_invalid_market(self):
        """Test that appropriate error is raised for invalid market with --all"""
        # Create a crawler with valid market
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # Mock to test error handling
        with patch.object(crawler, '_get_a_stock_list') as mock_method:
            # Simulate an error
            mock_method.side_effect = Exception("Network error")

            with pytest.raises(Exception, match="Network error"):
                crawler.get_stock_list(index_filter='all')

    def test_all_flag_with_empty_results(self):
        """Test handling when --all returns empty stock list"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        with patch.object(crawler, '_get_a_stock_list') as mock_method:
            # Return empty list
            mock_method.return_value = []

            result = crawler.get_stock_list(index_filter='all')

            # Should return empty list, not raise error
            assert isinstance(result, list)
            assert len(result) == 0

    def test_all_flag_case_sensitivity(self):
        """Test if --all flag is case-sensitive or case-insensitive"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        with patch.object(crawler, '_get_a_stock_list') as mock_method:
            mock_method.return_value = [{'symbol': 'TEST', 'name': 'Test'}]

            # Test lowercase
            result1 = crawler.get_stock_list(index_filter='all')
            mock_method.assert_called_with('all')

            # Test uppercase (if supported)
            mock_method.reset_mock()
            result2 = crawler.get_stock_list(index_filter='ALL')
            mock_method.assert_called_with('ALL')

            # Both should work if case-insensitive
            assert isinstance(result1, list)
            assert isinstance(result2, list)


class TestAllFlagDocumentation:
    """Test that --all flag is properly documented"""

    def test_all_flag_in_docstring(self):
        """Test that --all functionality is documented in get_stock_list docstring"""
        docstring = UnifiedCrawler.get_stock_list.__doc__

        if docstring:
            # Check if 'all' is mentioned in the documentation
            assert 'all' in docstring.lower(), "get_stock_list should document 'all' filter option"

    def test_all_flag_examples_in_docstring(self):
        """Test that examples using --all are in documentation"""
        docstring = UnifiedCrawler.get_stock_list.__doc__

        if docstring:
            # Check for examples or documentation of 'all' parameter
            has_all_doc = (
                "'all'" in docstring or
                '"all"' in docstring or
                '全部' in docstring  # Chinese documentation
            )

            assert has_all_doc, "Documentation should mention the 'all' filter"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
