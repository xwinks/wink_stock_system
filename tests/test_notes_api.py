"""
笔记API测试

测试notes_api.py中的各个端点。
"""

import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI
from stock_trading_system.api.notes_api import router
from pathlib import Path
import tempfile
import shutil
import os

# 创建测试应用
app = FastAPI()
app.include_router(router)


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def temp_notes_dir(monkeypatch):
    """创建临时笔记目录"""
    # 创建临时目录
    temp_dir = tempfile.mkdtemp()

    # 修改NOTES_BASE_DIR到临时目录
    from stock_trading_system.api import notes_api
    original_base = notes_api.NOTES_BASE_DIR
    original_stocks = notes_api.STOCKS_NOTES_DIR
    original_global = notes_api.GLOBAL_NOTES_DIR
    original_global_file = notes_api.GLOBAL_NOTES_FILE

    # 设置临时目录
    temp_base = Path(temp_dir) / 'notes'
    notes_api.NOTES_BASE_DIR = temp_base
    notes_api.STOCKS_NOTES_DIR = temp_base / 'stocks'
    notes_api.GLOBAL_NOTES_DIR = temp_base / 'global'
    notes_api.GLOBAL_NOTES_FILE = notes_api.GLOBAL_NOTES_DIR / 'global_notes.md'

    yield temp_dir

    # 清理临时目录
    shutil.rmtree(temp_dir, ignore_errors=True)

    # 恢复原始值
    notes_api.NOTES_BASE_DIR = original_base
    notes_api.STOCKS_NOTES_DIR = original_stocks
    notes_api.GLOBAL_NOTES_DIR = original_global
    notes_api.GLOBAL_NOTES_FILE = original_global_file


class TestGetStockNotes:
    """测试获取股票笔记端点"""

    def test_get_stock_notes_success(self, client, temp_notes_dir):
        """测试成功获取股票笔记"""
        # 先创建笔记文件
        from stock_trading_system.api import notes_api
        notes_api._ensure_directories()
        note_path = notes_api._get_stock_note_path('a_stock', '000001')
        note_path.write_text('# 平安银行分析\n\n技术指标良好', encoding='utf-8')

        # 读取笔记
        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        data = response.json()
        assert 'content' in data
        assert '平安银行分析' in data['content']

    def test_get_stock_notes_not_exists(self, client, temp_notes_dir):
        """测试获取不存在的股票笔记"""
        response = client.get("/stocks/a_stock/999999")
        assert response.status_code == 200
        data = response.json()
        assert data['content'] == ""

    def test_get_stock_notes_invalid_market(self, client):
        """测试无效的市场类型"""
        response = client.get("/stocks/invalid_market/000001")
        assert response.status_code == 400
        assert "Invalid market type" in response.json()['detail']

    def test_get_stock_notes_all_markets(self, client, temp_notes_dir):
        """测试所有市场类型"""
        from stock_trading_system.api import notes_api
        notes_api._ensure_directories()

        markets = ['a_stock', 'hk_stock', 'us_stock']
        symbols = ['000001', '00700', 'AAPL']

        for market, symbol in zip(markets, symbols):
            # 创建笔记
            note_path = notes_api._get_stock_note_path(market, symbol)
            note_path.write_text(f'Notes for {symbol}', encoding='utf-8')

            # 读取笔记
            response = client.get(f"/stocks/{market}/{symbol}")
            assert response.status_code == 200
            assert symbol in response.json()['content']


class TestSaveStockNotes:
    """测试保存股票笔记端点"""

    def test_save_stock_notes_success(self, client, temp_notes_dir):
        """测试成功保存股票笔记"""
        from stock_trading_system.api import notes_api

        content = "# 平安银行\n\n买入理由：技术指标良好"

        response = client.post(
            "/stocks/a_stock/000001",
            json={"content": content}
        )
        assert response.status_code == 200
        assert "saved successfully" in response.json()['message']

        # 验证文件已创建
        note_path = notes_api._get_stock_note_path('a_stock', '000001')
        assert note_path.exists()
        assert note_path.read_text(encoding='utf-8') == content

    def test_save_stock_notes_update(self, client, temp_notes_dir):
        """测试更新已有笔记"""
        from stock_trading_system.api import notes_api
        notes_api._ensure_directories()

        # 创建初始笔记
        note_path = notes_api._get_stock_note_path('a_stock', '000001')
        note_path.write_text("Initial content", encoding='utf-8')

        # 更新笔记
        new_content = "# Updated content\n\n新的分析"
        response = client.post(
            "/stocks/a_stock/000001",
            json={"content": new_content}
        )
        assert response.status_code == 200

        # 验证更新
        assert note_path.read_text(encoding='utf-8') == new_content

    def test_save_stock_notes_invalid_market(self, client):
        """测试保存笔记时市场类型无效"""
        response = client.post(
            "/stocks/invalid_market/000001",
            json={"content": "Test content"}
        )
        assert response.status_code == 400
        assert "Invalid market type" in response.json()['detail']

    def test_save_stock_notes_empty_content(self, client, temp_notes_dir):
        """测试保存空内容"""
        from stock_trading_system.api import notes_api

        response = client.post(
            "/stocks/a_stock/000001",
            json={"content": ""}
        )
        assert response.status_code == 200

        # 验证空文件已创建
        note_path = notes_api._get_stock_note_path('a_stock', '000001')
        assert note_path.exists()
        assert note_path.read_text(encoding='utf-8') == ""

    def test_save_stock_notes_markdown_format(self, client, temp_notes_dir):
        """测试保存Markdown格式内容"""
        from stock_trading_system.api import notes_api

        markdown_content = """# 股票分析

## 技术分析
- MACD金叉
- 成交量放大

## 基本面分析
- 业绩稳定增长
- 行业前景良好

## 风险提示
- 市场波动风险
"""

        response = client.post(
            "/stocks/a_stock/000001",
            json={"content": markdown_content}
        )
        assert response.status_code == 200

        # 验证格式保持
        note_path = notes_api._get_stock_note_path('a_stock', '000001')
        saved_content = note_path.read_text(encoding='utf-8')
        assert saved_content == markdown_content
        assert "## 技术分析" in saved_content
        assert "- MACD金叉" in saved_content


class TestGetGlobalNotes:
    """测试获取全局笔记端点"""

    def test_get_global_notes_success(self, client, temp_notes_dir):
        """测试成功获取全局笔记"""
        from stock_trading_system.api import notes_api
        notes_api._ensure_directories()

        # 创建全局笔记
        notes_api.GLOBAL_NOTES_FILE.write_text(
            "# 交易策略\n\n整体市场分析",
            encoding='utf-8'
        )

        response = client.get("/global")
        assert response.status_code == 200
        data = response.json()
        assert 'content' in data
        assert '交易策略' in data['content']

    def test_get_global_notes_not_exists(self, client, temp_notes_dir):
        """测试获取不存在的全局笔记"""
        response = client.get("/global")
        assert response.status_code == 200
        data = response.json()
        assert data['content'] == ""

    def test_get_global_notes_large_content(self, client, temp_notes_dir):
        """测试获取大量内容的全局笔记"""
        from stock_trading_system.api import notes_api
        notes_api._ensure_directories()

        # 创建大量内容
        large_content = "\n".join([f"Line {i}" for i in range(1000)])
        notes_api.GLOBAL_NOTES_FILE.write_text(large_content, encoding='utf-8')

        response = client.get("/global")
        assert response.status_code == 200
        data = response.json()
        assert len(data['content']) == len(large_content)


class TestSaveGlobalNotes:
    """测试保存全局笔记端点"""

    def test_save_global_notes_success(self, client, temp_notes_dir):
        """测试成功保存全局笔记"""
        from stock_trading_system.api import notes_api

        content = "# 交易策略\n\n市场整体看涨"

        response = client.post(
            "/global",
            json={"content": content}
        )
        assert response.status_code == 200
        assert "Global notes saved successfully" in response.json()['message']

        # 验证文件已创建
        assert notes_api.GLOBAL_NOTES_FILE.exists()
        assert notes_api.GLOBAL_NOTES_FILE.read_text(encoding='utf-8') == content

    def test_save_global_notes_update(self, client, temp_notes_dir):
        """测试更新全局笔记"""
        from stock_trading_system.api import notes_api
        notes_api._ensure_directories()

        # 创建初始笔记
        notes_api.GLOBAL_NOTES_FILE.write_text("Initial content", encoding='utf-8')

        # 更新笔记
        new_content = "# Updated strategy\n\n新的策略"
        response = client.post(
            "/global",
            json={"content": new_content}
        )
        assert response.status_code == 200

        # 验证更新
        assert notes_api.GLOBAL_NOTES_FILE.read_text(encoding='utf-8') == new_content

    def test_save_global_notes_empty_content(self, client, temp_notes_dir):
        """测试保存空内容到全局笔记"""
        from stock_trading_system.api import notes_api

        response = client.post(
            "/global",
            json={"content": ""}
        )
        assert response.status_code == 200

        # 验证空文件
        assert notes_api.GLOBAL_NOTES_FILE.exists()
        assert notes_api.GLOBAL_NOTES_FILE.read_text(encoding='utf-8') == ""


class TestNotesIntegration:
    """集成测试：笔记读写流程"""

    def test_full_stock_notes_workflow(self, client, temp_notes_dir):
        """测试完整的股票笔记工作流"""
        from stock_trading_system.api import notes_api

        # 1. 读取不存在的笔记
        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        assert response.json()['content'] == ""

        # 2. 保存笔记
        content = "# 初始分析\n\n看好此股票"
        response = client.post(
            "/stocks/a_stock/000001",
            json={"content": content}
        )
        assert response.status_code == 200

        # 3. 读取笔记验证
        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        assert response.json()['content'] == content

        # 4. 更新笔记
        updated_content = "# 更新分析\n\n加仓"
        response = client.post(
            "/stocks/a_stock/000001",
            json={"content": updated_content}
        )
        assert response.status_code == 200

        # 5. 读取更新后的笔记
        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        assert response.json()['content'] == updated_content

    def test_multiple_stocks_notes(self, client, temp_notes_dir):
        """测试多只股票的笔记管理"""
        from stock_trading_system.api import notes_api

        stocks = [
            ('a_stock', '000001', '平安银行分析'),
            ('a_stock', '000002', '万科A分析'),
            ('hk_stock', '00700', '腾讯控股分析'),
            ('us_stock', 'AAPL', '苹果公司分析')
        ]

        # 为每只股票保存笔记
        for market, symbol, content in stocks:
            response = client.post(
                f"/stocks/{market}/{symbol}",
                json={"content": content}
            )
            assert response.status_code == 200

        # 验证每只股票的笔记
        for market, symbol, content in stocks:
            response = client.get(f"/stocks/{market}/{symbol}")
            assert response.status_code == 200
            assert response.json()['content'] == content

    def test_global_and_stock_notes_independent(self, client, temp_notes_dir):
        """测试全局笔记和股票笔记相互独立"""
        from stock_trading_system.api import notes_api

        # 保存全局笔记
        global_content = "# 全局策略\n\n市场分析"
        client.post("/global", json={"content": global_content})

        # 保存股票笔记
        stock_content = "# 股票分析\n\n个股分析"
        client.post("/stocks/a_stock/000001", json={"content": stock_content})

        # 验证两者独立
        response = client.get("/global")
        assert response.json()['content'] == global_content

        response = client.get("/stocks/a_stock/000001")
        assert response.json()['content'] == stock_content


class TestNotesEncoding:
    """测试笔记编码处理"""

    def test_chinese_characters(self, client, temp_notes_dir):
        """测试中文字符处理"""
        from stock_trading_system.api import notes_api

        content = "# 股票分析\n\n中文内容：平安银行、万科A、腾讯控股"

        response = client.post(
            "/stocks/a_stock/000001",
            json={"content": content}
        )
        assert response.status_code == 200

        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        assert '中文内容' in response.json()['content']
        assert '平安银行' in response.json()['content']

    def test_special_characters(self, client, temp_notes_dir):
        """测试特殊字符处理"""
        from stock_trading_system.api import notes_api

        content = "# 特殊字符测试\n\n价格：$123.45\n百分比：25.5%\n符号：@#$%^&*"

        response = client.post(
            "/stocks/a_stock/000001",
            json={"content": content}
        )
        assert response.status_code == 200

        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        assert '$123.45' in response.json()['content']
        assert '25.5%' in response.json()['content']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
