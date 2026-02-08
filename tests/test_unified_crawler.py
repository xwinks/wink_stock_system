"""
统一股票数据爬虫测试

测试UnifiedCrawler的各项功能：
- A股数据获取
- 港股数据获取
- 美股数据获取
- 错误处理
- 数据格式标准化
"""

import pytest
import pandas as pd
from datetime import datetime, timedelta
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.data.unified_crawler import (
    UnifiedCrawler,
    MarketType,
    fetch_stock_data
)


class TestUnifiedCrawler:
    """统一爬虫测试类"""

    def test_a_share_crawler_initialization(self):
        """测试A股爬虫初始化"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)
        assert crawler.market == MarketType.A_SHARE
        assert crawler.max_retries == 3

    def test_hk_stock_crawler_initialization(self):
        """测试港股爬虫初始化"""
        crawler = UnifiedCrawler(market=MarketType.HK_STOCK)
        assert crawler.market == MarketType.HK_STOCK

    def test_us_stock_crawler_initialization(self):
        """测试美股爬虫初始化"""
        crawler = UnifiedCrawler(market=MarketType.US_STOCK)
        assert crawler.market == MarketType.US_STOCK

    def test_validate_a_share_symbol(self):
        """测试A股代码验证"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # 有效代码
        assert crawler._validate_a_share_symbol("000001") == True
        assert crawler._validate_a_share_symbol("600000") == True
        assert crawler._validate_a_share_symbol("300001") == True

        # 无效代码
        assert crawler._validate_a_share_symbol("00001") == False  # 少于6位
        assert crawler._validate_a_share_symbol("0000001") == False  # 多于6位
        assert crawler._validate_a_share_symbol("ABCDEF") == False  # 非数字
        assert crawler._validate_a_share_symbol("") == False  # 空字符串
        assert crawler._validate_a_share_symbol(None) == False  # None

    def test_normalize_hk_symbol(self):
        """测试港股代码标准化"""
        crawler = UnifiedCrawler(market=MarketType.HK_STOCK)

        # 测试各种格式
        assert crawler._normalize_hk_symbol("00700") == "00700.HK"
        assert crawler._normalize_hk_symbol("700") == "00700.HK"
        assert crawler._normalize_hk_symbol("0700.HK") == "0700.HK"
        assert crawler._normalize_hk_symbol("700.HK") == "00700.HK"
        assert crawler._normalize_hk_symbol("09988") == "09988.HK"

    def test_normalize_dates(self):
        """测试日期标准化"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # 测试字符串日期
        start, end = crawler._normalize_dates("2024-01-01", "2024-12-31")
        assert start == "2024-01-01"
        assert end == "2024-12-31"

        # 测试datetime对象
        start_dt = datetime(2024, 1, 1)
        end_dt = datetime(2024, 12, 31)
        start, end = crawler._normalize_dates(start_dt, end_dt)
        assert start == "2024-01-01"
        assert end == "2024-12-31"

        # 测试默认日期
        start, end = crawler._normalize_dates(None, None)
        assert start is not None
        assert end is not None

    @pytest.mark.slow
    def test_fetch_a_share_data(self):
        """测试获取A股真实数据"""
        pytest.skip("跳过真实数据获取测试，避免网络请求")

        crawler = UnifiedCrawler(
            market=MarketType.A_SHARE,
            max_retries=2,
            retry_delay=0.5
        )

        df = crawler.fetch_daily_data(
            symbol="000001",  # 平安银行
            start_date="2024-01-01",
            end_date="2024-01-31"
        )

        assert df is not None
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert list(df.columns) == ['open', 'high', 'low', 'close', 'volume']
        assert df.index.name == 'date'

    @pytest.mark.slow
    def test_fetch_hk_stock_data(self):
        """测试获取港股真实数据"""
        pytest.skip("跳过真实数据获取测试，避免网络请求")

        crawler = UnifiedCrawler(
            market=MarketType.HK_STOCK,
            max_retries=2,
            retry_delay=0.5
        )

        df = crawler.fetch_daily_data(
            symbol="00700",  # 腾讯
            start_date="2024-01-01",
            end_date="2024-01-31"
        )

        assert df is not None
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert list(df.columns) == ['open', 'high', 'low', 'close', 'volume']

    @pytest.mark.slow
    def test_fetch_us_stock_data(self):
        """测试获取美股真实数据"""
        pytest.skip("跳过真实数据获取测试，避免网络请求")

        crawler = UnifiedCrawler(
            market=MarketType.US_STOCK,
            max_retries=2,
            retry_delay=0.5
        )

        df = crawler.fetch_daily_data(
            symbol="AAPL",  # 苹果
            start_date="2024-01-01",
            end_date="2024-01-31"
        )

        assert df is not None
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert list(df.columns) == ['open', 'high', 'low', 'close', 'volume']

    def test_standardize_dataframe(self):
        """测试数据框标准化"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # 创建测试数据
        test_data = pd.DataFrame({
            'date': ['2024-01-01', '2024-01-02', '2024-01-03'],
            'open': [10.0, 11.0, 12.0],
            'high': [11.0, 12.0, 13.0],
            'low': [9.0, 10.0, 11.0],
            'close': [10.5, 11.5, 12.5],
            'volume': [1000000, 1100000, 1200000]
        })

        # 标准化
        df_std = crawler._standardize_dataframe(test_data)

        # 验证
        assert df_std.index.name == 'date'
        assert isinstance(df_std.index, pd.DatetimeIndex)
        assert list(df_std.columns) == ['open', 'high', 'low', 'close', 'volume']
        assert df_std['open'].dtype == float
        assert df_std['volume'].dtype == float

    def test_validate_dataframe_valid(self):
        """测试有效数据框验证"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # 创建有效数据
        test_data = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-01', '2024-01-02']),
            'open': [10.0, 11.0],
            'high': [11.0, 12.0],
            'low': [9.0, 10.0],
            'close': [10.5, 11.5],
            'volume': [1000000, 1100000]
        })
        test_data.set_index('date', inplace=True)

        # 应该不抛出异常
        crawler._validate_dataframe(test_data)

    def test_validate_dataframe_invalid(self):
        """测试无效数据框验证"""
        crawler = UnifiedCrawler(market=MarketType.A_SHARE)

        # 测试空数据框
        with pytest.raises(ValueError, match="数据框为空"):
            empty_df = pd.DataFrame({'open': [], 'high': [], 'low': [], 'close': [], 'volume': []})
            crawler._validate_dataframe(empty_df)

        # 测试缺少列
        with pytest.raises(ValueError, match="缺少必需的列"):
            incomplete_df = pd.DataFrame({
                'open': [10.0],
                'high': [11.0],
                'low': [9.0],
                'close': [10.5]
                # 缺少volume
            })
            crawler._validate_dataframe(incomplete_df)

    def test_fetch_stock_data_convenience_function(self):
        """测试便捷函数"""
        # 测试无效的市场类型
        with pytest.raises(ValueError, match="无效的市场类型"):
            fetch_stock_data("000001", market="INVALID_MARKET")

    def test_crawler_repr(self):
        """测试爬虫字符串表示"""
        crawler = UnifiedCrawler(
            market=MarketType.A_SHARE,
            max_retries=5,
            timeout=60
        )

        repr_str = repr(crawler)
        assert "UnifiedCrawler" in repr_str
        assert "A_SHARE" in repr_str
        assert "max_retries=5" in repr_str
        assert "timeout=60" in repr_str

    @pytest.mark.slow
    def test_batch_fetch(self):
        """测试批量获取"""
        pytest.skip("跳过真实数据获取测试，避免网络请求")

        crawler = UnifiedCrawler(
            market=MarketType.A_SHARE,
            max_retries=2,
            retry_delay=0.5
        )

        symbols = ["000001", "000002", "600000"]
        results = crawler.batch_fetch(
            symbols=symbols,
            start_date="2024-01-01",
            end_date="2024-01-10",
            show_progress=False
        )

        assert isinstance(results, dict)
        assert len(results) == 3
        assert all(isinstance(df, pd.DataFrame) or df is None for df in results.values())


class TestMarketType:
    """MarketType枚举测试"""

    def test_market_type_values(self):
        """测试市场类型枚举值"""
        assert MarketType.A_SHARE.value == "A_SHARE"
        assert MarketType.HK_STOCK.value == "HK_STOCK"
        assert MarketType.US_STOCK.value == "US_STOCK"


if __name__ == '__main__':
    # 运行基本测试
    print("运行统一爬虫基本测试...")
    print("=" * 60)

    test = TestUnifiedCrawler()

    print("\n1. 测试A股爬虫初始化...")
    try:
        test.test_a_share_crawler_initialization()
        print("✓ A股爬虫初始化测试通过")
    except Exception as e:
        print(f"✗ A股爬虫初始化测试失败: {e}")

    print("\n2. 测试A股代码验证...")
    try:
        test.test_validate_a_share_symbol()
        print("✓ A股代码验证测试通过")
    except Exception as e:
        print(f"✗ A股代码验证测试失败: {e}")

    print("\n3. 测试港股代码标准化...")
    try:
        test.test_normalize_hk_symbol()
        print("✓ 港股代码标准化测试通过")
    except Exception as e:
        print(f"✗ 港股代码标准化测试失败: {e}")

    print("\n4. 测试日期标准化...")
    try:
        test.test_normalize_dates()
        print("✓ 日期标准化测试通过")
    except Exception as e:
        print(f"✗ 日期标准化测试失败: {e}")

    print("\n5. 测试数据框标准化...")
    try:
        test.test_standardize_dataframe()
        print("✓ 数据框标准化测试通过")
    except Exception as e:
        print(f"✗ 数据框标准化测试失败: {e}")

    print("\n6. 测试数据验证（有效数据）...")
    try:
        test.test_validate_dataframe_valid()
        print("✓ 数据验证测试通过（有效数据）")
    except Exception as e:
        print(f"✗ 数据验证测试失败: {e}")

    print("\n7. 测试数据验证（无效数据）...")
    try:
        test.test_validate_dataframe_invalid()
        print("✓ 数据验证测试通过（无效数据正确抛出异常）")
    except Exception as e:
        print(f"✗ 数据验证测试失败: {e}")

    print("\n8. 测试便捷函数...")
    try:
        test.test_fetch_stock_data_convenience_function()
        print("✓ 便捷函数测试通过")
    except Exception as e:
        print(f"✗ 便捷函数测试失败: {e}")

    print("\n9. 测试爬虫字符串表示...")
    try:
        test.test_crawler_repr()
        print("✓ 爬虫字符串表示测试通过")
    except Exception as e:
        print(f"✗ 爬虫字符串表示测试失败: {e}")

    print("\n" + "=" * 60)
    print("基本测试完成！")
    print("\n注意：网络数据获取测试已被跳过，避免实际的网络请求。")
    print("如需测试真实数据获取，请运行：")
    print("  python stock_trading_system/data/unified_crawler.py")
