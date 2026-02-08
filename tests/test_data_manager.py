"""
数据管理器测试

测试DataManager的各项功能：
- Parquet文件读写
- 数据验证和标准化
- 缓存管理
- 增量更新
- 股票列表管理
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import shutil
import sys
import logging

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.data.data_manager import (
    DataManager,
    STANDARD_COLUMNS,
    REQUIRED_COLUMNS,
    OPTIONAL_COLUMNS,
    STANDARD_DTYPES,
    get_data_manager
)
from stock_trading_system.data.unified_crawler import MarketType

logger = logging.getLogger(__name__)


class TestDataManager:
    """数据管理器测试类"""

    @pytest.fixture
    def temp_dir(self):
        """创建临时测试目录"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        # 清理临时目录
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def dm(self, temp_dir):
        """创建数据管理器实例"""
        return DataManager(base_path=temp_dir, cache_enabled=False)

    @pytest.fixture
    def sample_data(self):
        """创建示例数据"""
        dates = pd.date_range('2024-01-01', periods=10, freq='D')
        data = pd.DataFrame({
            'date': dates,
            'open': np.random.uniform(10, 20, 10),
            'high': np.random.uniform(20, 30, 10),
            'low': np.random.uniform(5, 10, 10),
            'close': np.random.uniform(10, 20, 10),
            'volume': np.random.uniform(1000000, 10000000, 10),
            'amount': np.random.uniform(100000000, 1000000000, 10)
        })
        # 确保价格关系合理
        data['high'] = data[['open', 'close']].max(axis=1) + np.random.uniform(0, 2, 10)
        data['low'] = data[['open', 'close']].min(axis=1) - np.random.uniform(0, 2, 10)

        return data

    def test_initialization(self, temp_dir):
        """测试初始化"""
        dm = DataManager(base_path=temp_dir)
        assert dm.base_path == Path(temp_dir)
        assert dm.cache_enabled is True
        assert isinstance(dm._cache, dict)

        # 检查目录是否创建
        assert (Path(temp_dir) / 'a_stock' / 'daily').exists()
        assert (Path(temp_dir) / 'hk_stock' / 'daily').exists()
        assert (Path(temp_dir) / 'us_stock' / 'daily').exists()
        assert (Path(temp_dir) / 'meta').exists()

    def test_get_market_dir(self, dm):
        """测试获取市场目录"""
        a_stock_dir = dm._get_market_dir(MarketType.A_SHARE)
        assert a_stock_dir.name == 'a_stock'

        hk_stock_dir = dm._get_market_dir(MarketType.HK_STOCK)
        assert hk_stock_dir.name == 'hk_stock'

        us_stock_dir = dm._get_market_dir(MarketType.US_STOCK)
        assert us_stock_dir.name == 'us_stock'

    def test_get_daily_file_path(self, dm):
        """测试获取日线文件路径"""
        path = dm._get_daily_file_path('000001', MarketType.A_SHARE)
        assert path.name == '000001.parquet'
        assert 'a_stock' in str(path)
        assert 'daily' in str(path)

    def test_standardize_dataframe(self, dm, sample_data):
        """测试数据标准化"""
        # 数据带date列
        df = dm._standardize_dataframe(sample_data)

        # 检查索引
        assert isinstance(df.index, pd.DatetimeIndex)
        assert df.index.name == 'date'

        # 检查数据类型
        assert df['open'].dtype == np.float64
        assert df['close'].dtype == np.float64
        assert df['volume'].dtype == np.float64

        # 检查排序
        assert df.index.is_monotonic_increasing

    def test_standardize_dataframe_with_duplicates(self, dm):
        """测试去除重复数据"""
        dates = pd.to_datetime(['2024-01-01', '2024-01-01', '2024-01-02'])
        data = pd.DataFrame({
            'date': dates,
            'open': [10.0, 11.0, 12.0],
            'high': [12.0, 13.0, 14.0],
            'low': [9.0, 10.0, 11.0],
            'close': [11.0, 12.0, 13.0],
            'volume': [1000, 1100, 1200]
        })

        df = dm._standardize_dataframe(data)

        # 应该保留最后一条重复记录
        assert len(df) == 2
        assert df.loc[pd.Timestamp('2024-01-01'), 'close'] == 12.0

    def test_validate_dataframe_success(self, dm, sample_data):
        """测试数据验证成功"""
        df = sample_data.copy()
        df.set_index('date', inplace=True)

        # 不应该抛出异常
        dm._validate_dataframe(df)

    def test_validate_dataframe_empty(self, dm):
        """测试验证空数据"""
        df = pd.DataFrame()

        with pytest.raises(ValueError, match="数据框为空"):
            dm._validate_dataframe(df)

    def test_validate_dataframe_missing_columns(self, dm):
        """测试缺少必需列"""
        dates = pd.date_range('2024-01-01', periods=10, freq='D')
        df = pd.DataFrame({
            'date': dates,
            'open': np.random.uniform(10, 20, 10),
            'close': np.random.uniform(10, 20, 10)
        })
        df.set_index('date', inplace=True)

        with pytest.raises(ValueError, match="缺少必需的列"):
            dm._validate_dataframe(df)

    def test_save_and_get_daily_data(self, dm, sample_data):
        """测试保存和读取日线数据"""
        symbol = '000001'
        market = MarketType.A_SHARE

        # 保存数据
        success = dm.save_daily_data(symbol, sample_data, market, mode='overwrite')
        assert success is True

        # 检查文件是否存在
        file_path = dm._get_daily_file_path(symbol, market)
        assert file_path.exists()

        # 读取数据
        loaded_data = dm.get_daily_data(symbol, market)

        # 验证数据
        assert len(loaded_data) == len(sample_data)
        assert isinstance(loaded_data.index, pd.DatetimeIndex)
        assert set(loaded_data.columns) >= {'open', 'high', 'low', 'close', 'volume'}

    def test_save_daily_data_append_mode(self, dm, sample_data):
        """测试追加模式保存数据"""
        symbol = '000002'
        market = MarketType.A_SHARE

        # 保存第一批数据
        data1 = sample_data.iloc[:5].copy()
        dm.save_daily_data(symbol, data1, market, mode='overwrite')

        # 追加第二批数据
        data2 = sample_data.iloc[5:].copy()
        dm.save_daily_data(symbol, data2, market, mode='append')

        # 读取全部数据
        loaded_data = dm.get_daily_data(symbol, market)

        # 应该有10条记录
        assert len(loaded_data) == 10

    def test_save_daily_data_append_with_duplicates(self, dm, sample_data):
        """测试追加模式时的去重"""
        symbol = '000003'
        market = MarketType.A_SHARE

        # 保存初始数据
        dm.save_daily_data(symbol, sample_data, market, mode='overwrite')

        # 追加部分重复的数据
        duplicate_data = sample_data.iloc[5:].copy()
        duplicate_data['close'] = duplicate_data['close'] * 1.1  # 修改价格
        dm.save_daily_data(symbol, duplicate_data, market, mode='append')

        # 读取数据
        loaded_data = dm.get_daily_data(symbol, market)

        # 应该仍然是10条记录（去重）
        assert len(loaded_data) == 10

        # 后5条的价格应该被更新
        # 验证最后一条记录的价格是否更新
        assert loaded_data.iloc[-1]['close'] > sample_data.iloc[-1]['close']

    def test_get_daily_data_with_date_range(self, dm, sample_data):
        """测试按日期范围读取数据"""
        symbol = '000004'
        market = MarketType.A_SHARE

        # 保存数据
        dm.save_daily_data(symbol, sample_data, market, mode='overwrite')

        # 读取部分数据
        start_date = '2024-01-03'
        end_date = '2024-01-07'
        loaded_data = dm.get_daily_data(symbol, market, start_date, end_date)

        # 验证日期范围
        assert loaded_data.index.min() >= pd.Timestamp(start_date)
        assert loaded_data.index.max() <= pd.Timestamp(end_date)
        assert len(loaded_data) == 5

    def test_get_daily_data_nonexistent_file(self, dm):
        """测试读取不存在的文件"""
        df = dm.get_daily_data('999999', MarketType.A_SHARE)

        # 应该返回空DataFrame
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 0

    def test_get_latest_data(self, dm, sample_data):
        """测试获取最新数据"""
        symbol = '000005'
        market = MarketType.A_SHARE

        # 保存数据
        dm.save_daily_data(symbol, sample_data, market, mode='overwrite')

        # 获取最新1条
        latest = dm.get_latest_data(symbol, market, n=1)
        assert len(latest) == 1
        assert latest.index[0] == sample_data['date'].iloc[-1]

        # 获取最新3条
        latest_3 = dm.get_latest_data(symbol, market, n=3)
        assert len(latest_3) == 3

    def test_get_latest_data_nonexistent_file(self, dm):
        """测试获取不存在文件的最新数据"""
        latest = dm.get_latest_data('999999', MarketType.A_SHARE)

        # 应该返回空DataFrame
        assert isinstance(latest, pd.DataFrame)
        assert len(latest) == 0

    def test_save_and_get_stock_list(self, dm):
        """测试保存和读取股票列表"""
        market = MarketType.A_SHARE

        stocks = [
            {'code': '000001', 'name': '平安银行'},
            {'code': '000002', 'name': '万科A'},
            {'code': '600000', 'name': '浦发银行'}
        ]

        # 保存股票列表
        success = dm.save_stock_list(stocks, market)
        assert success is True

        # 读取股票列表
        loaded_stocks = dm.get_stock_list(market)

        # 验证
        assert len(loaded_stocks) == 3
        assert loaded_stocks[0]['code'] == '000001'
        assert loaded_stocks[0]['name'] == '平安银行'

    def test_save_stock_list_missing_code(self, dm):
        """测试保存缺少code字段的股票列表"""
        market = MarketType.A_SHARE

        stocks = [
            {'name': '平安银行'}  # 缺少code字段
        ]

        # 应该抛出异常
        with pytest.raises(ValueError, match="必须包含 'code' 字段"):
            dm.save_stock_list(stocks, market)

    def test_get_stock_list_nonexistent_file(self, dm):
        """测试读取不存在的股票列表"""
        stocks = dm.get_stock_list(MarketType.A_SHARE)

        # 应该返回空列表
        assert isinstance(stocks, list)
        assert len(stocks) == 0

    def test_exists(self, dm, sample_data):
        """测试检查文件是否存在"""
        symbol = '000006'
        market = MarketType.A_SHARE

        # 文件不存在
        assert dm.exists(symbol, market) is False

        # 保存数据
        dm.save_daily_data(symbol, sample_data, market, mode='overwrite')

        # 文件应该存在
        assert dm.exists(symbol, market) is True

    def test_delete_data(self, dm, sample_data):
        """测试删除数据"""
        symbol = '000007'
        market = MarketType.A_SHARE

        # 保存数据
        dm.save_daily_data(symbol, sample_data, market, mode='overwrite')
        assert dm.exists(symbol, market) is True

        # 删除数据
        success = dm.delete_data(symbol, market)
        assert success is True
        assert dm.exists(symbol, market) is False

    def test_delete_nonexistent_data(self, dm):
        """测试删除不存在的数据"""
        success = dm.delete_data('999999', MarketType.A_SHARE)
        assert success is False

    def test_get_date_range(self, dm, sample_data):
        """测试获取日期范围"""
        symbol = '000008'
        market = MarketType.A_SHARE

        # 保存数据
        dm.save_daily_data(symbol, sample_data, market, mode='overwrite')

        # 获取日期范围
        date_range = dm.get_date_range(symbol, market)

        assert date_range is not None
        assert isinstance(date_range, tuple)
        assert len(date_range) == 2

        start_date, end_date = date_range
        assert start_date == sample_data['date'].min()
        assert end_date == sample_data['date'].max()

    def test_get_date_range_nonexistent_file(self, dm):
        """测试获取不存在文件的日期范围"""
        date_range = dm.get_date_range('999999', MarketType.A_SHARE)

        # 应该返回None
        assert date_range is None

    def test_save_empty_dataframe(self, dm):
        """测试保存空数据框"""
        df = pd.DataFrame()
        success = dm.save_daily_data('000009', df, MarketType.A_SHARE)

        # 应该返回False
        assert success is False

    def test_save_invalid_mode(self, dm, sample_data):
        """测试无效的保存模式"""
        with pytest.raises(ValueError, match="无效的保存模式"):
            dm.save_daily_data('000010', sample_data, MarketType.A_SHARE, mode='invalid')

    def test_clear_cache(self, temp_dir):
        """测试清除缓存"""
        dm = DataManager(base_path=temp_dir, cache_enabled=True)

        # 添加一些缓存（通过操作）
        dm._cache['test_key'] = pd.DataFrame()

        # 清除缓存
        dm.clear_cache()

        assert len(dm._cache) == 0

    def test_get_cache_info(self, temp_dir):
        """测试获取缓存信息"""
        dm = DataManager(base_path=temp_dir, cache_enabled=True)

        info = dm.get_cache_info()

        assert 'cached_files' in info
        assert 'cache_enabled' in info
        assert isinstance(info['cached_files'], int)

    def test_repr(self, temp_dir):
        """测试字符串表示"""
        dm = DataManager(base_path=temp_dir)

        repr_str = repr(dm)

        assert 'DataManager' in repr_str
        assert str(temp_dir) in repr_str

    def test_multiple_markets(self, dm, sample_data):
        """测试多个市场的数据管理"""
        # A股
        dm.save_daily_data('000001', sample_data, MarketType.A_SHARE)
        assert dm.exists('000001', MarketType.A_SHARE) is True

        # 港股
        dm.save_daily_data('00700', sample_data, MarketType.HK_STOCK)
        assert dm.exists('00700', MarketType.HK_STOCK) is True

        # 美股
        dm.save_daily_data('AAPL', sample_data, MarketType.US_STOCK)
        assert dm.exists('AAPL', MarketType.US_STOCK) is True

    def test_concurrent_writes(self, dm, sample_data):
        """测试并发写入同一文件"""
        import threading
        import time

        symbol = '000009'
        market = MarketType.A_SHARE

        def write_data():
            """写入数据的线程函数"""
            try:
                dm.save_daily_data(symbol, sample_data, market, mode='append')
            except Exception as e:
                logger.error(f"并发写入失败: {e}")

        # 创建多个线程同时写入
        threads = []
        for _ in range(5):
            t = threading.Thread(target=write_data)
            threads.append(t)
            t.start()

        # 等待所有线程完成
        for t in threads:
            t.join()

        # 验证数据完整性（应该去重）
        data = dm.get_daily_data(symbol, market)
        assert len(data) == len(sample_data), f"Expected {len(sample_data)} records, got {len(data)}"

    def test_path_traversal_protection(self, dm):
        """测试路径遍历攻击防护"""
        malicious_symbol = '../../../etc/passwd'
        market = MarketType.A_SHARE

        # 应该被sanitize
        safe_path = dm._get_daily_file_path(malicious_symbol, market)
        # 最重要的是确保没有..可以进行目录遍历
        assert '..' not in str(safe_path)
        # 文件名应该被安全地处理
        assert 'passwd' in str(safe_path) or 'etc' in str(safe_path)

    def test_invalid_symbol_validation(self, dm):
        """测试无效的symbol参数验证"""
        import pytest

        # 空字符串
        with pytest.raises(ValueError, match="Invalid symbol"):
            dm.get_daily_data('', MarketType.A_SHARE)

        # None
        with pytest.raises(ValueError, match="Invalid symbol"):
            dm.get_daily_data(None, MarketType.A_SHARE)

        # 非字符串类型
        with pytest.raises(ValueError, match="Invalid symbol"):
            dm.get_daily_data(123, MarketType.A_SHARE)

    def test_required_optional_columns(self):
        """测试REQUIRED_COLUMNS和OPTIONAL_COLUMNS定义"""
        assert 'open' in REQUIRED_COLUMNS
        assert 'high' in REQUIRED_COLUMNS
        assert 'low' in REQUIRED_COLUMNS
        assert 'close' in REQUIRED_COLUMNS
        assert 'volume' in REQUIRED_COLUMNS
        assert 'amount' not in REQUIRED_COLUMNS

        assert 'amount' in OPTIONAL_COLUMNS

        assert 'open' in STANDARD_COLUMNS
        assert 'amount' in STANDARD_COLUMNS


class TestConvenienceFunctions:
    """测试便捷函数"""

    def test_get_data_manager(self):
        """测试get_data_manager便捷函数"""
        dm = get_data_manager()

        assert isinstance(dm, DataManager)
        assert dm.base_path is not None


class TestDataValidation:
    """测试数据验证边界情况"""

    @pytest.fixture
    def dm(self):
        """创建数据管理器实例"""
        temp_dir = tempfile.mkdtemp()
        dm = DataManager(base_path=temp_dir, cache_enabled=False)
        yield dm
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_validate_invalid_prices(self, dm):
        """测试无效的价格数据（应该警告但不抛出异常）"""
        dates = pd.date_range('2024-01-01', periods=10, freq='D')

        # 创建包含无效价格的数据
        data = pd.DataFrame({
            'date': dates,
            'open': [10.0] * 9 + [-1.0],  # 最后一条有负价格
            'high': [12.0] * 10,
            'low': [9.0] * 10,
            'close': [11.0] * 10,
            'volume': [1000] * 10
        })

        df = data.copy()
        df.set_index('date', inplace=True)

        # 应该通过验证（只有警告）
        dm._validate_dataframe(df)

    def test_validate_invalid_high_low(self, dm):
        """测试最高价低于最低价"""
        dates = pd.date_range('2024-01-01', periods=10, freq='D')

        data = pd.DataFrame({
            'date': dates,
            'open': [10.0] * 10,
            'high': [11.0] * 9 + [8.0],  # 最后一条最高价低于最低价
            'low': [9.0] * 10,
            'close': [10.5] * 10,
            'volume': [1000] * 10
        })

        df = data.copy()
        df.set_index('date', inplace=True)

        # 应该通过验证（只有警告）
        dm._validate_dataframe(df)


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
