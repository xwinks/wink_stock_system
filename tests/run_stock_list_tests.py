"""
股票列表功能测试运行器（无需pytest）
"""

import sys
from pathlib import Path
from unittest.mock import Mock, patch
import pandas as pd

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.data.unified_crawler import (
    UnifiedCrawler,
    MarketType
)


def test_a_share_default():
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


def test_a_share_hs300():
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


def test_a_share_zz500():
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


def test_a_share_all():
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


def test_a_share_padding():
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


def test_hk_default():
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


def test_hk_all():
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


def test_us_default():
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


def test_us_sp500():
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


def test_us_nasdaq100():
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


def test_akshare_not_installed():
    """测试akshare未安装时的错误处理"""
    crawler = UnifiedCrawler(market=MarketType.A_SHARE)

    with patch('stock_trading_system.data.unified_crawler.ak', None):
        stocks = crawler.get_stock_list()
        assert stocks == []


def test_api_error():
    """测试API调用失败时的错误处理"""
    crawler = UnifiedCrawler(market=MarketType.A_SHARE)

    with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
        # 模拟API调用抛出异常
        mock_ak.index_stock_cons_em.side_effect = Exception("Network error")

        stocks = crawler.get_stock_list()

        # 应该返回空列表而不是抛出异常
        assert stocks == []


def test_empty_response():
    """测试API返回空数据的处理"""
    crawler = UnifiedCrawler(market=MarketType.A_SHARE)

    with patch('stock_trading_system.data.unified_crawler.ak') as mock_ak:
        # 模拟返回空DataFrame
        mock_ak.index_stock_cons_em.return_value = pd.DataFrame()

        stocks = crawler.get_stock_list()

        assert stocks == []


def test_unsupported_filter():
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


def test_data_format_consistency():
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


def main():
    """运行所有测试"""
    print("=" * 60)
    print("股票列表功能测试")
    print("=" * 60)

    tests = [
        ('A股默认列表', test_a_share_default),
        ('沪深300成分股', test_a_share_hs300),
        ('中证500成分股', test_a_share_zz500),
        ('全部A股', test_a_share_all),
        ('A股代码补零', test_a_share_padding),
        ('港股默认列表', test_hk_default),
        ('全部港股', test_hk_all),
        ('美股默认列表', test_us_default),
        ('标普500', test_us_sp500),
        ('纳斯达克100', test_us_nasdaq100),
        ('akshare未安装', test_akshare_not_installed),
        ('API错误处理', test_api_error),
        ('空响应处理', test_empty_response),
        ('不支持的筛选器', test_unsupported_filter),
        ('数据格式一致性', test_data_format_consistency),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            test_func()
            print(f'✓ {name}测试通过')
            passed += 1
        except Exception as e:
            print(f'✗ {name}测试失败: {e}')
            failed += 1
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 60)
    print(f"测试完成! 通过: {passed}, 失败: {failed}")
    print("=" * 60)

    return failed == 0


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
