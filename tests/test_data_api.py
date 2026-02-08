"""
数据API测试

测试data_api.py中的各个端点。
"""

import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI
from stock_trading_system.api.data_api import router
from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType
import pandas as pd
from datetime import datetime


# 创建测试应用
app = FastAPI()
app.include_router(router)


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def sample_data():
    """创建示例数据"""
    dates = pd.date_range(start='2024-01-01', periods=5, freq='D')
    data = pd.DataFrame({
        'open': [10.0, 10.5, 11.0, 11.5, 12.0],
        'high': [10.5, 11.0, 11.5, 12.0, 12.5],
        'low': [9.5, 10.0, 10.5, 11.0, 11.5],
        'close': [10.5, 10.8, 11.3, 11.8, 12.3],
        'volume': [1000000, 1100000, 1200000, 1300000, 1400000]
    }, index=dates)
    return data


class TestGetStockList:
    """测试获取股票列表端点"""

    def test_get_stock_list_a_stock(self, client, monkeypatch):
        """测试获取A股列表"""

        def mock_get_stock_list(self, market):
            return [
                {'code': '000001', 'name': '平安银行'},
                {'code': '000002', 'name': '万科A'}
            ]

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        response = client.get("/stocks?market=a_stock")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]['code'] == '000001'

    def test_get_stock_list_hk_stock(self, client, monkeypatch):
        """测试获取港股列表"""

        def mock_get_stock_list(self, market):
            return [
                {'code': '00700', 'name': '腾讯控股'},
                {'code': '00388', 'name': '港交所'}
            ]

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        response = client.get("/stocks?market=hk_stock")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_get_stock_list_invalid_market(self, client):
        """测试无效的市场类型"""
        response = client.get("/stocks?market=invalid_market")
        assert response.status_code == 400
        assert "Invalid market type" in response.json()['detail']


class TestGetDailyData:
    """测试获取日线数据端点"""

    def test_get_daily_data_success(self, client, sample_data, monkeypatch):
        """测试成功获取日线数据"""

        def mock_get_daily_data(self, symbol, market, start_date, end_date):
            return sample_data

        monkeypatch.setattr(DataManager, 'get_daily_data', mock_get_daily_data)

        response = client.get("/daily/000001?market=a_stock")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 5
        assert 'close' in data[0]
        assert 'volume' in data[0]

    def test_get_daily_data_with_date_range(self, client, sample_data, monkeypatch):
        """测试带日期范围的查询"""

        def mock_get_daily_data(self, symbol, market, start_date, end_date):
            # 验证日期参数传递
            if start_date:
                assert start_date == '2024-01-01'
            if end_date:
                assert end_date == '2024-01-31'
            return sample_data

        monkeypatch.setattr(DataManager, 'get_daily_data', mock_get_daily_data)

        response = client.get("/daily/000001?market=a_stock&start_date=2024-01-01&end_date=2024-01-31")
        assert response.status_code == 200

    def test_get_daily_data_not_found(self, client, monkeypatch):
        """测试数据未找到"""

        def mock_get_daily_data(self, symbol, market, start_date, end_date):
            return pd.DataFrame()

        monkeypatch.setattr(DataManager, 'get_daily_data', mock_get_daily_data)

        response = client.get("/daily/999999?market=a_stock")
        assert response.status_code == 404
        assert "Data not found" in response.json()['detail']

    def test_get_daily_data_invalid_market(self, client):
        """测试无效的市场类型"""
        response = client.get("/daily/000001?market=invalid")
        assert response.status_code == 400


class TestGetLatestData:
    """测试获取最新数据端点"""

    def test_get_latest_data_success(self, client, sample_data, monkeypatch):
        """测试成功获取最新数据"""

        def mock_get_latest_data(self, symbol, market, n=1):
            # 返回最后一条数据
            return sample_data.tail(1)

        monkeypatch.setattr(DataManager, 'get_latest_data', mock_get_latest_data)

        response = client.get("/latest/000001?market=a_stock")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert 'close' in data[0]

    def test_get_latest_data_not_found(self, client, monkeypatch):
        """测试最新数据未找到"""

        def mock_get_latest_data(self, symbol, market, n=1):
            return pd.DataFrame()

        monkeypatch.setattr(DataManager, 'get_latest_data', mock_get_latest_data)

        response = client.get("/latest/999999?market=a_stock")
        assert response.status_code == 404
        assert "Latest data not found" in response.json()['detail']

    def test_get_latest_data_invalid_market(self, client):
        """测试无效的市场类型"""
        response = client.get("/latest/000001?market=invalid")
        assert response.status_code == 400


class TestUpdateData:
    """测试更新数据端点"""

    def test_update_data_not_implemented(self, client):
        """测试更新数据端点未实现"""
        response = client.post(
            "/update",
            params={
                "market": "a_stock",
                "symbol": "000001",
                "start_date": "2024-01-01",
                "end_date": "2024-12-31"
            }
        )
        assert response.status_code == 501
        assert "Not implemented yet" in response.json()['detail']


class TestMarketTypeMapping:
    """测试市场类型映射"""

    def test_a_stock_mapping(self, client, monkeypatch):
        """测试A_STOCK市场映射"""

        def mock_get_stock_list(self, market):
            assert market == MarketType.A_SHARE
            return []

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        # 测试小写
        response = client.get("/stocks?market=a_stock")
        assert response.status_code == 200

    def test_hk_stock_mapping(self, client, monkeypatch):
        """测试HK_STOCK市场映射"""

        def mock_get_stock_list(self, market):
            assert market == MarketType.HK_STOCK
            return []

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        response = client.get("/stocks?market=hk_stock")
        assert response.status_code == 200

    def test_us_stock_mapping(self, client, monkeypatch):
        """测试US_STOCK市场映射"""

        def mock_get_stock_list(self, market):
            assert market == MarketType.US_STOCK
            return []

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        response = client.get("/stocks?market=us_stock")
        assert response.status_code == 200


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
