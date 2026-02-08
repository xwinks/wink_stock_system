"""
统一股票数据爬虫 - 股票列表功能测试

测试UnifiedCrawler的get_stock_list()方法：
- A股列表获取（沪深300、中证500、全部A股）
- 港股列表获取（恒生指数、全部港股）
- 美股列表获取（标普500、纳斯达克100）
- 错误处理
- 数据格式验证
"""

import pytest
import pandas as pd
from datetime import datetime, timedelta
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.data.unified_crawler import (
    UnifiedCrawler,
    MarketType
)


class TestGetStockList:
    """股票列表获取测试类"""

    def test_get_stock_list_a_share_default(self):
        """测试获取A股默认列表（沪深300）"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # Mock akshare返回数据
        mock_df = pd.DataFrame({
            '品种代码': ['000001', '000002', '600000'],
            '品种名称': ['平安银行', '万科A', '浦发银行']
        })

        with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
            mock_ak.index_stock_cons_em.return_value = mock_df

            stocks = crawler.get_stock_list()

            assert isinstance(stocks, list)
            assert len(stocks) == 3
            assert stocks[0] == {'symbol': '000001', 'name': '平安银行'}
            assert stocks[1] == {'symbol': '000002', 'name': '万科A'}
            assert stocks[2] == {'symbol': '600000', 'name': '浦发银行'}

            # 验证调用参数
            mock_ak.index_stock_cons_em.assert_called_once_with("000300")

    def test_get_stock_list_a_share_hs300(self):
        """测试获取沪深300成分股"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        mock_df = pd.DataFrame({
            '品种代码': ['000001', '600036'],
            '品种名称': ['平安银行', '招商银行']
        })

        with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
            mock_ak.index_stock_cons_em.return_value = mock_df

            stocks = crawler.get_stock_list(index_filter='hs300')

            assert len(stocks) == 2
            assert stocks[0]['symbol'] == '000001'
            mock_ak.index_stock_cons_em.assert_called_once_with("000300")

    def test_get_stock_list_a_share_zz500(self):
        """测试获取中证500成分股"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        mock_df = pd.DataFrame({
            '代码': ['000001', '600519'],
            '名称': ['平安银行', '贵州茅台']
        })

        with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
            mock_ak.index_stock_cons_em.return_value = mock_df

            stocks = crawler.get_stock_list(index_filter='zz500')

            assert len(stocks) == 2
            mock_ak.index_stock_cons_em.assert_called_once_with("000905")

    def test_get_stock_list_a_share_all(self):
        """测试获取全部A股"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        mock_df = pd.DataFrame({
            '代码': ['000001', '000002', '600000'],
            '名称': ['平安银行', '万科A', '浦发银行']
        })

        with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
            mock_ak.stock_zh_a_spot_em.return_value = mock_df

            stocks = crawler.get_stock_list(index_filter='all')

            assert len(stocks) == 3
            mock_ak.stock_zh_a_spot_em.assert_called_once()

    def test_get_stock_list_a_share_padding(self):
        """测试A股代码补零功能"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # 测试不满6位的代码会被补零
        mock_df = pd.DataFrame({
            '品种代码': ['1', '2', '300000'],
            '品种名称': ['股票1', '股票2', '股票3']
        })

        with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
            mock_ak.index_stock_cons_em.return_value = mock_df

            stocks = crawler.get_stock_list(index_filter='hs300')

            assert stocks[0]['symbol'] == '000001'
            assert stocks[1]['symbol'] == '000002'
            assert stocks[2]['symbol'] == '300000'

    def test_get_stock_list_hk_default(self):
        """测试获取港股默认列表（恒生指数）"""
        crawler = UnifiedCrawler(market=MarketType.HK_STOCK)

        mock_df = pd.DataFrame({
            '代码': ['700', '9988'],
            '名称': ['腾讯控股', '阿里巴巴'],
            '市值': [3000000000000, 2000000000000]
        })

        with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
            mock_ak.stock_hk_spot_em.return_value = mock_df

            stocks = crawler.get_stock_list()

            assert isinstance(stocks, list)
            # 应该返回按市值排序的前100只，但这里只有2只数据
            assert len(stocks) == 2
            # 验证代码被补零到5位
            assert stocks[0]['symbol'] == '00700'
            mock_ak.stock_hk_spot_em.assert_called_once()

    def test_get_stock_list_hk_all(self):
        """测试获取全部港股"""
        crawler = UnifiedCrawler(market=MarketType.HK_STOCK)

        mock_df = pd.DataFrame({
            '代码': ['700', '5'],
            '名称': ['腾讯控股', '汇丰控股']
        })

        with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
            mock_ak.stock_hk_spot_em.return_value = mock_df

            stocks = crawler.get_stock_list(index_filter='all')

            assert len(stocks) == 2
            # 验证代码被补零到5位
            assert stocks[0]['symbol'] == '00700'
            assert stocks[1]['symbol'] == '00005'

    def test_get_stock_list_us_default(self):
        """测试获取美股默认列表（标普500）"""
        crawler = UnifiedCrawler(market=MarketType.US_STOCK)

        mock_df = pd.DataFrame({
            'Symbol': ['AAPL', 'MSFT', 'GOOGL'],
            'Security': ['Apple Inc.', 'Microsoft Corporation', 'Alphabet Inc.']
        })

        with patch('stock_trading_system.data.unified_crawler.pd.read_html') as mock_read_html:
            mock_read_html.return_value = [mock_df]

            with patch('stock_trading_system.data.unified_crawler.requests') as mock_requests:
                mock_resp = Mock()
                mock_resp.text = '<html></html>'
                mock_requests.get.return_value = mock_resp

                stocks = crawler.get_stock_list()

                assert isinstance(stocks, list)
                assert len(stocks) == 3
                assert stocks[0] == {'symbol': 'AAPL', 'name': 'Apple Inc.'}
                assert stocks[1] == {'symbol': 'MSFT', 'name': 'Microsoft Corporation'}

    def test_get_stock_list_us_sp500(self):
        """测试获取标普500成分股"""
        crawler = UnifiedCrawler(market=MarketType.US_STOCK)

        mock_df = pd.DataFrame({
            'Symbol': ['TSLA', 'NVDA'],
            'Security': ['Tesla, Inc.', 'NVIDIA Corporation']
        })

        with patch('stock_trading_system.data.unified_crawler.pd.read_html') as mock_read_html:
            mock_read_html.return_value = [mock_df]

            with patch('stock_trading_system.data.unified_crawler.requests') as mock_requests:
                mock_resp = Mock()
                mock_resp.text = '<html></html>'
                mock_requests.get.return_value = mock_resp

                stocks = crawler.get_stock_list(index_filter='sp500')

                assert len(stocks) == 2
                assert stocks[0] == {'symbol': 'TSLA', 'name': 'Tesla, Inc.'}

    def test_get_stock_list_us_nasdaq100(self):
        """测试获取纳斯达克100成分股"""
        crawler = UnifiedCrawler(market=MarketType.US_STOCK)

        mock_df = pd.DataFrame({
            'Ticker': ['AAPL', 'META'],
            'Company': ['Apple Inc.', 'Meta Platforms Inc.']
        })

        with patch('stock_trading_system.data.unified_crawler.pd.read_html') as mock_read_html:
            mock_read_html.return_value = [mock_df]

            with patch('stock_trading_system.data.unified_crawler.requests') as mock_requests:
                mock_resp = Mock()
                mock_resp.text = '<html></html>'
                mock_requests.get.return_value = mock_resp

                stocks = crawler.get_stock_list(index_filter='nasdaq100')

                assert len(stocks) == 2
                assert stocks[0] == {'symbol': 'AAPL', 'name': 'Apple Inc.'}

    def test_get_stock_list_akshare_not_installed(self):
        """测试akshare未安装时的错误处理"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        with patch('stock_trading_system.data.unified_crawler.ak', None):
            stocks = crawler.get_stock_list()
            assert stocks == []

    def test_get_stock_list_requests_not_installed(self):
        """测试requests未安装时的错误处理"""
        crawler = UnifiedCrawler(market=MarketType.US_STOCK)

        with patch('stock_trading_system.data.unified_crawler.requests', None):
            stocks = crawler.get_stock_list()
            assert stocks == []

    def test_get_stock_list_api_error(self):
        """测试API调用失败时的错误处理"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
            # 模拟API调用抛出异常
            mock_ak.index_stock_cons_em.side_effect = Exception("Network error")

            stocks = crawler.get_stock_list()

            # 应该返回空列表而不是抛出异常
            assert stocks == []

    def test_get_stock_list_empty_response(self):
        """测试API返回空数据的处理"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
            # 模拟返回空DataFrame
            mock_ak.index_stock_cons_em.return_value = pd.DataFrame()

            stocks = crawler.get_stock_list()

            assert stocks == []

    def test_get_stock_list_unsupported_filter(self):
        """测试不支持的指数筛选器"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        mock_df = pd.DataFrame({
            '品种代码': ['000001'],
            '品种名称': ['平安银行']
        })

        with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
            mock_ak.index_stock_cons_em.return_value = mock_df

            # 使用不支持的筛选器，应该回退到默认的hs300
            stocks = crawler.get_stock_list(index_filter='unsupported')

            # 应该调用hs300的API
            mock_ak.index_stock_cons_em.assert_called_with("000300")

    def test_get_stock_list_data_format_consistency(self):
        """测试返回数据格式的一致性"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        mock_df = pd.DataFrame({
            '品种代码': ['000001', '600000'],
            '品种名称': ['平安银行', '浦发银行']
        })

        with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
            mock_ak.index_stock_cons_em.return_value = mock_df

            stocks = crawler.get_stock_list()

            # 验证返回格式
            assert isinstance(stocks, list)
            for stock in stocks:
                assert isinstance(stock, dict)
                assert 'symbol' in stock
                assert 'name' in stock
                assert isinstance(stock['symbol'], str)
                assert isinstance(stock['name'], str)

    def test_get_stock_list_hk_without_market_cap(self):
        """测试港股列表没有市值列的情况"""
        crawler = UnifiedCrawler(market=MarketType.HK_STOCK)

        # 模拟没有市值列的数据
        mock_df = pd.DataFrame({
            '代码': ['700', '9988', '5'],
            '名称': ['腾讯控股', '阿里巴巴', '汇丰控股']
        })

        with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
            mock_ak.stock_hk_spot_em.return_value = mock_df

            stocks = crawler.get_stock_list(index_filter='hsi')

            # 应该返回前100只（这里只有3只）
            assert len(stocks) == 3

    def test_get_stock_list_us_nasdaq100_table_search(self):
        """测试纳斯达克100在不同表格位置的情况"""
        crawler = UnifiedCrawler(market=MarketType.US_STOCK)

        # 模拟多个表格，Ticker在第3个表格
        mock_tables = [
            pd.DataFrame({'A': [1, 2]}),
            pd.DataFrame({'B': [3, 4]}),
            pd.DataFrame({'Ticker': ['AAPL'], 'Company': ['Apple']})
        ]

        with patch('stock_trading_system.data.unified_crawler.pd.read_html') as mock_read_html:
            mock_read_html.return_value = mock_tables

            with patch('stock_trading_system.data.unified_crawler.requests') as mock_requests:
                mock_resp = Mock()
                mock_resp.text = '<html></html>'
                mock_requests.get.return_value = mock_resp

                stocks = crawler.get_stock_list(index_filter='nasdaq100')

                assert len(stocks) == 1
                assert stocks[0]['symbol'] == 'AAPL'


class TestStockListIntegration:
    """股票列表集成测试（需要真实API调用）"""

    @pytest.mark.slow
    def test_real_a_share_hs300(self):
        """测试真实获取沪深300列表"""
        pytest.skip("跳过真实API调用测试")

        crawler = UnifiedCrawler(market=MarketType.A_SHARE)
        stocks = crawler.get_stock_list(index_filter='hs300')

        assert len(stocks) == 300
        assert all('symbol' in s and 'name' in s for s in stocks)

    @pytest.mark.slow
    def test_real_hk_stock_hsi(self):
        """测试真实获取恒生指数成分股"""
        pytest.skip("跳过真实API调用测试")

        crawler = UnifiedCrawler(market=MarketType.HK_STOCK)
        stocks = crawler.get_stock_list(index_filter='hsi')

        assert len(stocks) > 0
        assert all('symbol' in s and 'name' in s for s in stocks)

    @pytest.mark.slow
    def test_real_us_stock_sp500(self):
        """测试真实获取标普500列表"""
        pytest.skip("跳过真实API调用测试")

        crawler = UnifiedCrawler(market=MarketType.US_STOCK)
        stocks = crawler.get_stock_list(index_filter='sp500')

        assert len(stocks) > 500
        assert all('symbol' in s and 'name' in s for s in stocks)


if __name__ == '__main__':
    # 运行基本测试
    print("运行股票列表获取基本测试...")
    print("=" * 60)

    test = TestGetStockList()

    print("\n1. 测试获取A股默认列表（沪深300）...")
    try:
        test.test_get_stock_list_a_share_default()
        print("✓ A股默认列表测试通过")
    except Exception as e:
        print(f"✗ A股默认列表测试失败: {e}")

    print("\n2. 测试获取沪深300成分股...")
    try:
        test.test_get_stock_list_a_share_hs300()
        print("✓ 沪深300成分股测试通过")
    except Exception as e:
        print(f"✗ 沪深300成分股测试失败: {e}")

    print("\n3. 测试获取中证500成分股...")
    try:
        test.test_get_stock_list_a_share_zz500()
        print("✓ 中证500成分股测试通过")
    except Exception as e:
        print(f"✗ 中证500成分股测试失败: {e}")

    print("\n4. 测试获取全部A股...")
    try:
        test.test_get_stock_list_a_share_all()
        print("✓ 全部A股测试通过")
    except Exception as e:
        print(f"✗ 全部A股测试失败: {e}")

    print("\n5. 测试A股代码补零...")
    try:
        test.test_get_stock_list_a_share_padding()
        print("✓ A股代码补零测试通过")
    except Exception as e:
        print(f"✗ A股代码补零测试失败: {e}")

    print("\n6. 测试获取港股默认列表...")
    try:
        test.test_get_stock_list_hk_default()
        print("✓ 港股默认列表测试通过")
    except Exception as e:
        print(f"✗ 港股默认列表测试失败: {e}")

    print("\n7. 测试获取全部港股...")
    try:
        test.test_get_stock_list_hk_all()
        print("✓ 全部港股测试通过")
    except Exception as e:
        print(f"✗ 全部港股测试失败: {e}")

    print("\n8. 测试获取美股默认列表...")
    try:
        test.test_get_stock_list_us_default()
        print("✓ 美股默认列表测试通过")
    except Exception as e:
        print(f"✗ 美股默认列表测试失败: {e}")

    print("\n9. 测试获取标普500...")
    try:
        test.test_get_stock_list_us_sp500()
        print("✓ 标普500测试通过")
    except Exception as e:
        print(f"✗ 标普500测试失败: {e}")

    print("\n10. 测试获取纳斯达克100...")
    try:
        test.test_get_stock_list_us_nasdaq100()
        print("✓ 纳斯达克100测试通过")
    except Exception as e:
        print(f"✗ 纳斯达克100测试失败: {e}")

    print("\n11. 测试akshare未安装错误处理...")
    try:
        test.test_get_stock_list_akshare_not_installed()
        print("✓ akshare未安装错误处理测试通过")
    except Exception as e:
        print(f"✗ akshare未安装错误处理测试失败: {e}")

    print("\n12. 测试API调用失败错误处理...")
    try:
        test.test_get_stock_list_api_error()
        print("✓ API调用失败错误处理测试通过")
    except Exception as e:
        print(f"✗ API调用失败错误处理测试失败: {e}")

    print("\n13. 测试空响应处理...")
    try:
        test.test_get_stock_list_empty_response()
        print("✓ 空响应处理测试通过")
    except Exception as e:
        print(f"✗ 空响应处理测试失败: {e}")

    print("\n14. 测试不支持的筛选器...")
    try:
        test.test_get_stock_list_unsupported_filter()
        print("✓ 不支持的筛选器测试通过")
    except Exception as e:
        print(f"✗ 不支持的筛选器测试失败: {e}")

    print("\n15. 测试数据格式一致性...")
    try:
        test.test_get_stock_list_data_format_consistency()
        print("✓ 数据格式一致性测试通过")
    except Exception as e:
        print(f"✗ 数据格式一致性测试失败: {e}")

    print("\n" + "=" * 60)
    print("基本测试完成！")
    print("\n注意：真实API调用测试已被跳过。")
    print("如需测试真实API调用，请使用pytest运行带@pytest.mark.slow标记的测试。")
