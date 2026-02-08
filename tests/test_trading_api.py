"""
交易API测试

测试trading_api.py中的各个端点，包括交易记录和持仓记录的CRUD操作。
"""

import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI
from stock_trading_system.api.trading_api import router
from stock_trading_system.api.models import TransactionModel, PositionModel, TransactionType, MarketType
from pathlib import Path
import tempfile
import shutil
from datetime import datetime
import pandas as pd

# 创建测试应用
app = FastAPI()
app.include_router(router)


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def temp_trading_dir(monkeypatch):
    """创建临时交易数据目录"""
    # 创建临时目录
    temp_dir = tempfile.mkdtemp()

    # 修改TRADING_BASE_DIR到临时目录
    from stock_trading_system.api import trading_api
    original_base = trading_api.TRADING_BASE_DIR
    original_trans_dir = trading_api.TRANSACTIONS_DIR
    original_pos_dir = trading_api.POSITIONS_DIR
    original_trans_file = trading_api.TRANSACTIONS_FILE
    original_pos_file = trading_api.POSITIONS_FILE

    # 设置临时目录
    temp_base = Path(temp_dir) / 'trading'
    trading_api.TRADING_BASE_DIR = temp_base
    trading_api.TRANSACTIONS_DIR = temp_base / 'transactions'
    trading_api.POSITIONS_DIR = temp_base / 'positions'
    trading_api.TRANSACTIONS_FILE = trading_api.TRANSACTIONS_DIR / 'transactions.parquet'
    trading_api.POSITIONS_FILE = trading_api.POSITIONS_DIR / 'positions.parquet'

    yield temp_dir

    # 清理临时目录
    shutil.rmtree(temp_dir, ignore_errors=True)

    # 恢复原始值
    trading_api.TRADING_BASE_DIR = original_base
    trading_api.TRANSACTIONS_DIR = original_trans_dir
    trading_api.POSITIONS_DIR = original_pos_dir
    trading_api.TRANSACTIONS_FILE = original_trans_file
    trading_api.POSITIONS_FILE = original_pos_file


@pytest.fixture
def sample_transaction():
    """创建示例交易记录"""
    return {
        "date": "2024-01-15T10:30:00",
        "symbol": "000001",
        "market": "a_stock",
        "type": "buy",
        "price": 10.5,
        "quantity": 1000,
        "notes": "买入平安银行"
    }


@pytest.fixture
def sample_position():
    """创建示例持仓记录"""
    return {
        "symbol": "000001",
        "market": "a_stock",
        "quantity": 1000,
        "avg_cost": 10.5,
        "current_price": 11.2,
        "notes": "长期持有"
    }


# ==================== 交易记录测试 ====================

class TestGetTransactions:
    """测试获取交易记录端点"""

    def test_get_transactions_empty(self, client, temp_trading_dir):
        """测试获取空的交易记录列表"""
        response = client.get("/transactions")
        assert response.status_code == 200
        assert response.json() == []

    def test_get_transactions_with_data(self, client, temp_trading_dir, sample_transaction):
        """测试获取交易记录列表"""
        # 先添加一条交易记录
        client.post("/transactions", json=sample_transaction)

        # 获取所有交易记录
        response = client.get("/transactions")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]['symbol'] == '000001'
        assert data[0]['type'] == 'buy'

    def test_get_transactions_filter_by_market(self, client, temp_trading_dir):
        """测试按市场过滤交易记录"""
        from stock_trading_system.api import trading_api
        trading_api._ensure_directories()

        # 添加多条交易记录
        transactions = [
            {"date": "2024-01-15T10:30:00", "symbol": "000001", "market": "a_stock",
             "type": "buy", "price": 10.5, "quantity": 1000, "notes": ""},
            {"date": "2024-01-16T10:30:00", "symbol": "00700", "market": "hk_stock",
             "type": "buy", "price": 350.0, "quantity": 100, "notes": ""},
            {"date": "2024-01-17T10:30:00", "symbol": "000002", "market": "a_stock",
             "type": "sell", "price": 8.5, "quantity": 500, "notes": ""},
        ]

        for trans in transactions:
            client.post("/transactions", json=trans)

        # 按市场过滤
        response = client.get("/transactions?market=a_stock")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert all(t['market'] == 'a_stock' for t in data)

    def test_get_transactions_filter_by_symbol(self, client, temp_trading_dir):
        """测试按股票代码过滤交易记录"""
        # 添加多条交易记录
        transactions = [
            {"date": "2024-01-15T10:30:00", "symbol": "000001", "market": "a_stock",
             "type": "buy", "price": 10.5, "quantity": 1000, "notes": ""},
            {"date": "2024-01-16T10:30:00", "symbol": "000001", "market": "a_stock",
             "type": "sell", "price": 11.0, "quantity": 500, "notes": ""},
            {"date": "2024-01-17T10:30:00", "symbol": "000002", "market": "a_stock",
             "type": "buy", "price": 8.5, "quantity": 1000, "notes": ""},
        ]

        for trans in transactions:
            client.post("/transactions", json=trans)

        # 按股票代码过滤
        response = client.get("/transactions?symbol=000001")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert all(t['symbol'] == '000001' for t in data)

    def test_get_transactions_filter_by_both(self, client, temp_trading_dir):
        """测试同时按市场和股票代码过滤"""
        # 添加多条交易记录
        transactions = [
            {"date": "2024-01-15T10:30:00", "symbol": "000001", "market": "a_stock",
             "type": "buy", "price": 10.5, "quantity": 1000, "notes": ""},
            {"date": "2024-01-16T10:30:00", "symbol": "000001", "market": "hk_stock",
             "type": "buy", "price": 350.0, "quantity": 100, "notes": ""},
        ]

        for trans in transactions:
            client.post("/transactions", json=trans)

        # 同时过滤
        response = client.get("/transactions?market=a_stock&symbol=000001")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]['market'] == 'a_stock'
        assert data[0]['symbol'] == '000001'


class TestGetStockTransactions:
    """测试获取指定股票交易记录端点"""

    def test_get_stock_transactions_success(self, client, temp_trading_dir):
        """测试成功获取指定股票交易记录"""
        # 添加交易记录
        transaction = {
            "date": "2024-01-15T10:30:00",
            "symbol": "000001",
            "market": "a_stock",
            "type": "buy",
            "price": 10.5,
            "quantity": 1000,
            "notes": ""
        }
        client.post("/transactions", json=transaction)

        # 获取该股票交易记录
        response = client.get("/transactions/a_stock/000001")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]['symbol'] == '000001'

    def test_get_stock_transactions_not_found(self, client, temp_trading_dir):
        """测试获取不存在的股票交易记录"""
        response = client.get("/transactions/a_stock/999999")
        assert response.status_code == 200
        data = response.json()
        assert data == []

    def test_get_stock_transactions_invalid_market(self, client):
        """测试无效的市场类型"""
        response = client.get("/transactions/invalid_market/000001")
        assert response.status_code == 400
        assert "Invalid market type" in response.json()['detail']


class TestAddTransaction:
    """测试添加交易记录端点"""

    def test_add_transaction_success(self, client, temp_trading_dir, sample_transaction):
        """测试成功添加交易记录"""
        response = client.post("/transactions", json=sample_transaction)
        assert response.status_code == 200
        data = response.json()
        assert 'id' in data
        assert data['symbol'] == '000001'
        assert data['type'] == 'buy'
        assert data['amount'] == 10500.0  # price * quantity

    def test_add_transaction_auto_calculate_amount(self, client, temp_trading_dir):
        """测试自动计算成交金额"""
        transaction = {
            "date": "2024-01-15T10:30:00",
            "symbol": "000001",
            "market": "a_stock",
            "type": "buy",
            "price": 12.5,
            "quantity": 2000,
            "notes": ""
        }

        response = client.post("/transactions", json=transaction)
        assert response.status_code == 200
        data = response.json()
        assert data['amount'] == 25000.0  # 12.5 * 2000

    def test_add_transaction_multiple(self, client, temp_trading_dir):
        """测试添加多条交易记录"""
        transactions = [
            {"date": "2024-01-15T10:30:00", "symbol": "000001", "market": "a_stock",
             "type": "buy", "price": 10.5, "quantity": 1000, "notes": ""},
            {"date": "2024-01-16T10:30:00", "symbol": "000002", "market": "a_stock",
             "type": "buy", "price": 8.5, "quantity": 1000, "notes": ""},
            {"date": "2024-01-17T10:30:00", "symbol": "00700", "market": "hk_stock",
             "type": "buy", "price": 350.0, "quantity": 100, "notes": ""},
        ]

        for trans in transactions:
            response = client.post("/transactions", json=trans)
            assert response.status_code == 200

        # 验证所有记录都已保存
        response = client.get("/transactions")
        assert len(response.json()) == 3

    def test_add_transaction_sell(self, client, temp_trading_dir):
        """测试添加卖出交易记录"""
        transaction = {
            "date": "2024-01-15T10:30:00",
            "symbol": "000001",
            "market": "a_stock",
            "type": "sell",
            "price": 11.0,
            "quantity": 500,
            "notes": "卖出部分"
        }

        response = client.post("/transactions", json=transaction)
        assert response.status_code == 200
        data = response.json()
        assert data['type'] == 'sell'
        assert data['amount'] == 5500.0

    def test_add_transaction_invalid_price(self, client, temp_trading_dir):
        """测试无效的价格（负数）"""
        transaction = {
            "date": "2024-01-15T10:30:00",
            "symbol": "000001",
            "market": "a_stock",
            "type": "buy",
            "price": -10.5,
            "quantity": 1000,
            "notes": ""
        }

        response = client.post("/transactions", json=transaction)
        assert response.status_code == 422  # Validation error

    def test_add_transaction_invalid_quantity(self, client, temp_trading_dir):
        """测试无效的数量（零）"""
        transaction = {
            "date": "2024-01-15T10:30:00",
            "symbol": "000001",
            "market": "a_stock",
            "type": "buy",
            "price": 10.5,
            "quantity": 0,
            "notes": ""
        }

        response = client.post("/transactions", json=transaction)
        assert response.status_code == 422  # Validation error


class TestDeleteTransaction:
    """测试删除交易记录端点"""

    def test_delete_transaction_success(self, client, temp_trading_dir, sample_transaction):
        """测试成功删除交易记录"""
        # 添加交易记录
        response = client.post("/transactions", json=sample_transaction)
        transaction_id = response.json()['id']

        # 删除交易记录
        response = client.delete(f"/transactions/{transaction_id}")
        assert response.status_code == 200
        assert "deleted successfully" in response.json()['message']

        # 验证已删除
        response = client.get("/transactions")
        assert len(response.json()) == 0

    def test_delete_transaction_not_found(self, client, temp_trading_dir):
        """测试删除不存在的交易记录"""
        response = client.delete("/transactions/non-existent-id")
        assert response.status_code == 404
        assert "not found" in response.json()['detail']

    def test_delete_transaction_multiple(self, client, temp_trading_dir):
        """测试删除多条交易记录"""
        # 添加多条交易记录
        ids = []
        for i in range(3):
            transaction = {
                "date": "2024-01-15T10:30:00",
                "symbol": f"00000{i}",
                "market": "a_stock",
                "type": "buy",
                "price": 10.5,
                "quantity": 1000,
                "notes": ""
            }
            response = client.post("/transactions", json=transaction)
            ids.append(response.json()['id'])

        # 删除第一条
        response = client.delete(f"/transactions/{ids[0]}")
        assert response.status_code == 200

        # 验证还剩2条
        response = client.get("/transactions")
        assert len(response.json()) == 2


# ==================== 持仓记录测试 ====================

class TestGetPositions:
    """测试获取持仓记录端点"""

    def test_get_positions_empty(self, client, temp_trading_dir):
        """测试获取空的持仓记录列表"""
        response = client.get("/positions")
        assert response.status_code == 200
        assert response.json() == []

    def test_get_positions_with_data(self, client, temp_trading_dir, sample_position):
        """测试获取持仓记录列表"""
        # 先添加持仓记录
        client.post("/positions", json=sample_position)

        # 获取所有持仓记录
        response = client.get("/positions")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]['symbol'] == '000001'
        assert data[0]['quantity'] == 1000

    def test_get_positions_multiple(self, client, temp_trading_dir):
        """测试获取多条持仓记录"""
        positions = [
            {"symbol": "000001", "market": "a_stock", "quantity": 1000,
             "avg_cost": 10.5, "current_price": 11.2, "notes": ""},
            {"symbol": "000002", "market": "a_stock", "quantity": 2000,
             "avg_cost": 8.5, "current_price": 9.0, "notes": ""},
            {"symbol": "00700", "market": "hk_stock", "quantity": 100,
             "avg_cost": 350.0, "current_price": 360.0, "notes": ""},
        ]

        for pos in positions:
            client.post("/positions", json=pos)

        response = client.get("/positions")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3


class TestGetStockPosition:
    """测试获取指定股票持仓记录端点"""

    def test_get_stock_position_success(self, client, temp_trading_dir, sample_position):
        """测试成功获取指定股票持仓记录"""
        # 添加持仓记录
        client.post("/positions", json=sample_position)

        # 获取该股票持仓记录
        response = client.get("/positions/a_stock/000001")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]['symbol'] == '000001'

    def test_get_stock_position_not_found(self, client, temp_trading_dir):
        """测试获取不存在的股票持仓记录"""
        response = client.get("/positions/a_stock/999999")
        assert response.status_code == 200
        data = response.json()
        assert data == []

    def test_get_stock_position_invalid_market(self, client):
        """测试无效的市场类型"""
        response = client.get("/positions/invalid_market/000001")
        assert response.status_code == 400
        assert "Invalid market type" in response.json()['detail']


class TestAddOrUpdatePosition:
    """测试添加或更新持仓记录端点"""

    def test_add_position_success(self, client, temp_trading_dir, sample_position):
        """测试成功添加持仓记录"""
        response = client.post("/positions", json=sample_position)
        assert response.status_code == 200
        data = response.json()
        assert 'id' in data
        assert data['symbol'] == '000001'
        assert data['quantity'] == 1000

    def test_update_position_exists(self, client, temp_trading_dir):
        """测试更新已存在的持仓记录"""
        # 添加初始持仓
        position = {
            "symbol": "000001",
            "market": "a_stock",
            "quantity": 1000,
            "avg_cost": 10.5,
            "current_price": 11.2,
            "notes": "初始持仓"
        }
        response = client.post("/positions", json=position)
        original_id = response.json()['id']

        # 更新持仓
        updated_position = {
            "symbol": "000001",
            "market": "a_stock",
            "quantity": 1500,
            "avg_cost": 10.8,
            "current_price": 11.5,
            "notes": "加仓后"
        }
        response = client.post("/positions", json=updated_position)
        assert response.status_code == 200

        # 验证更新后的数据
        response = client.get("/positions/a_stock/000001")
        data = response.json()
        assert len(data) == 1
        assert data[0]['quantity'] == 1500
        assert data[0]['avg_cost'] == 10.8
        assert data[0]['notes'] == "加仓后"
        # ID应该保持不变
        assert data[0]['id'] == original_id

    def test_add_position_multiple_markets(self, client, temp_trading_dir):
        """测试添加多个市场的持仓记录"""
        positions = [
            {"symbol": "000001", "market": "a_stock", "quantity": 1000,
             "avg_cost": 10.5, "current_price": 11.2, "notes": ""},
            {"symbol": "00700", "market": "hk_stock", "quantity": 100,
             "avg_cost": 350.0, "current_price": 360.0, "notes": ""},
            {"symbol": "AAPL", "market": "us_stock", "quantity": 50,
             "avg_cost": 180.0, "current_price": 190.0, "notes": ""},
        ]

        for pos in positions:
            response = client.post("/positions", json=pos)
            assert response.status_code == 200

        # 验证所有市场的持仓都已保存
        response = client.get("/positions")
        assert len(response.json()) == 3

    def test_add_position_zero_quantity(self, client, temp_trading_dir):
        """测试添加零持仓（清仓记录）"""
        position = {
            "symbol": "000001",
            "market": "a_stock",
            "quantity": 0,
            "avg_cost": 10.5,
            "current_price": 11.2,
            "notes": "已清仓"
        }

        response = client.post("/positions", json=position)
        assert response.status_code == 200
        data = response.json()
        assert data['quantity'] == 0

    def test_add_position_invalid_quantity(self, client, temp_trading_dir):
        """测试无效的数量（负数）"""
        position = {
            "symbol": "000001",
            "market": "a_stock",
            "quantity": -100,
            "avg_cost": 10.5,
            "current_price": 11.2,
            "notes": ""
        }

        response = client.post("/positions", json=position)
        assert response.status_code == 422  # Validation error


class TestDeletePosition:
    """测试删除持仓记录端点"""

    def test_delete_position_success(self, client, temp_trading_dir, sample_position):
        """测试成功删除持仓记录"""
        # 添加持仓记录
        response = client.post("/positions", json=sample_position)
        position_id = response.json()['id']

        # 删除持仓记录
        response = client.delete(f"/positions/{position_id}")
        assert response.status_code == 200
        assert "deleted successfully" in response.json()['message']

        # 验证已删除
        response = client.get("/positions")
        assert len(response.json()) == 0

    def test_delete_position_not_found(self, client, temp_trading_dir):
        """测试删除不存在的持仓记录"""
        response = client.delete("/positions/non-existent-id")
        assert response.status_code == 404
        assert "not found" in response.json()['detail']

    def test_delete_position_multiple(self, client, temp_trading_dir):
        """测试删除多条持仓记录"""
        # 添加多条持仓记录
        ids = []
        for i in range(3):
            position = {
                "symbol": f"00000{i}",
                "market": "a_stock",
                "quantity": 1000,
                "avg_cost": 10.5,
                "current_price": 11.2,
                "notes": ""
            }
            response = client.post("/positions", json=position)
            ids.append(response.json()['id'])

        # 删除一条
        response = client.delete(f"/positions/{ids[0]}")
        assert response.status_code == 200

        # 验证还剩2条
        response = client.get("/positions")
        assert len(response.json()) == 2


# ==================== 集成测试 ====================

class TestTradingIntegration:
    """集成测试：交易和持仓管理流程"""

    def test_trading_workflow(self, client, temp_trading_dir):
        """测试完整的交易工作流"""
        # 1. 添加买入交易
        buy_transaction = {
            "date": "2024-01-15T10:30:00",
            "symbol": "000001",
            "market": "a_stock",
            "type": "buy",
            "price": 10.5,
            "quantity": 1000,
            "notes": "买入"
        }
        response = client.post("/transactions", json=buy_transaction)
        assert response.status_code == 200

        # 2. 创建持仓
        position = {
            "symbol": "000001",
            "market": "a_stock",
            "quantity": 1000,
            "avg_cost": 10.5,
            "current_price": 11.2,
            "notes": "持仓"
        }
        response = client.post("/positions", json=position)
        assert response.status_code == 200

        # 3. 验证数据和持仓
        response = client.get("/transactions/a_stock/000001")
        assert len(response.json()) == 1

        response = client.get("/positions/a_stock/000001")
        assert len(response.json()) == 1

        # 4. 添加卖出交易
        sell_transaction = {
            "date": "2024-01-20T14:30:00",
            "symbol": "000001",
            "market": "a_stock",
            "type": "sell",
            "price": 11.0,
            "quantity": 500,
            "notes": "部分卖出"
        }
        response = client.post("/transactions", json=sell_transaction)
        assert response.status_code == 200

        # 5. 验证有2条交易记录
        response = client.get("/transactions/a_stock/000001")
        assert len(response.json()) == 2

        # 6. 更新持仓
        updated_position = {
            "symbol": "000001",
            "market": "a_stock",
            "quantity": 500,
            "avg_cost": 10.5,
            "current_price": 11.2,
            "notes": "部分卖出后"
        }
        response = client.post("/positions", json=updated_position)
        assert response.status_code == 200

        # 7. 验证持仓已更新
        response = client.get("/positions/a_stock/000001")
        data = response.json()
        assert len(data) == 1
        assert data[0]['quantity'] == 500

    def test_multiple_stocks_trading(self, client, temp_trading_dir):
        """测试多只股票的交易和持仓管理"""
        stocks = [
            ("000001", "a_stock", 1000, 10.5),
            ("000002", "a_stock", 2000, 8.5),
            ("00700", "hk_stock", 100, 350.0),
        ]

        # 为每只股票添加交易和持仓
        for symbol, market, quantity, price in stocks:
            # 添加交易
            transaction = {
                "date": "2024-01-15T10:30:00",
                "symbol": symbol,
                "market": market,
                "type": "buy",
                "price": price,
                "quantity": quantity,
                "notes": ""
            }
            client.post("/transactions", json=transaction)

            # 添加持仓
            position = {
                "symbol": symbol,
                "market": market,
                "quantity": quantity,
                "avg_cost": price,
                "current_price": price * 1.05,
                "notes": ""
            }
            client.post("/positions", json=position)

        # 验证所有股票的数据
        response = client.get("/transactions")
        assert len(response.json()) == 3

        response = client.get("/positions")
        assert len(response.json()) == 3


class TestParquetStorage:
    """测试Parquet存储"""

    def test_transaction_parquet_persistence(self, client, temp_trading_dir):
        """测试交易记录的Parquet持久化"""
        from stock_trading_system.api import trading_api

        # 添加交易记录
        transaction = {
            "date": "2024-01-15T10:30:00",
            "symbol": "000001",
            "market": "a_stock",
            "type": "buy",
            "price": 10.5,
            "quantity": 1000,
            "notes": "测试"
        }
        client.post("/transactions", json=transaction)

        # 验证Parquet文件已创建
        assert trading_api.TRANSACTIONS_FILE.exists()

        # 读取Parquet文件验证数据
        df = pd.read_parquet(trading_api.TRANSACTIONS_FILE)
        assert len(df) == 1
        assert df.iloc[0]['symbol'] == '000001'

    def test_position_parquet_persistence(self, client, temp_trading_dir):
        """测试持仓记录的Parquet持久化"""
        from stock_trading_system.api import trading_api

        # 添加持仓记录
        position = {
            "symbol": "000001",
            "market": "a_stock",
            "quantity": 1000,
            "avg_cost": 10.5,
            "current_price": 11.2,
            "notes": "测试"
        }
        client.post("/positions", json=position)

        # 验证Parquet文件已创建
        assert trading_api.POSITIONS_FILE.exists()

        # 读取Parquet文件验证数据
        df = pd.read_parquet(trading_api.POSITIONS_FILE)
        assert len(df) == 1
        assert df.iloc[0]['symbol'] == '000001'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
