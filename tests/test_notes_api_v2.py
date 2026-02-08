"""
笔记API测试

测试notes_api.py中的各个端点。
新版本支持日期-based的笔记条目系统。
"""

import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI
from stock_trading_system.api.notes_api import router
from pathlib import Path
import tempfile
import shutil
import os
import json
from datetime import datetime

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
    notes_api.GLOBAL_NOTES_FILE = notes_api.GLOBAL_NOTES_DIR / 'global_notes.json'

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

    def test_get_stock_notes_empty(self, client, temp_notes_dir):
        """测试获取空的股票笔记列表"""
        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0

    def test_get_stock_notes_with_entries(self, client, temp_notes_dir):
        """测试获取包含笔记条目的股票笔记"""
        from stock_trading_system.api import notes_api
        notes_api._ensure_directories()
        note_path = notes_api._get_stock_note_path('a_stock', '000001')

        # 创建测试笔记数据
        test_notes = [
            {
                "id": "test-id-1",
                "date": "2026-01-25",
                "title": "技术分析",
                "content": "MACD金叉",
                "tags": ["技术"],
                "created_at": "2026-01-25T10:00:00",
                "updated_at": "2026-01-25T10:00:00"
            },
            {
                "id": "test-id-2",
                "date": "2026-01-24",
                "title": "基本面分析",
                "content": "业绩良好",
                "tags": ["基本面"],
                "created_at": "2026-01-24T10:00:00",
                "updated_at": "2026-01-24T10:00:00"
            }
        ]

        with open(note_path, 'w', encoding='utf-8') as f:
            json.dump(test_notes, f, ensure_ascii=False)

        # 读取笔记
        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 2
        # 验证排序（最新的在前）
        assert data[0]['date'] == '2026-01-25'
        assert data[1]['date'] == '2026-01-24'

    def test_get_stock_notes_invalid_market(self, client):
        """测试无效的市场类型"""
        response = client.get("/stocks/invalid_market/000001")
        assert response.status_code == 400
        assert "Invalid market type" in response.json()['detail']


class TestCreateStockNote:
    """测试创建股票笔记端点"""

    def test_create_stock_note_success(self, client, temp_notes_dir):
        """测试成功创建股票笔记"""
        from stock_trading_system.api import notes_api

        note_data = {
            "title": "技术分析",
            "content": "# 平安银行分析\n\nMACD金叉",
            "tags": ["技术分析", "策略"]
        }

        response = client.post(
            "/stocks/a_stock/000001",
            json=note_data
        )
        assert response.status_code == 200
        data = response.json()
        assert 'id' in data
        assert data['title'] == "技术分析"
        assert data['content'] == note_data['content']
        assert data['tags'] == ["技术分析", "策略"]
        assert 'date' in data
        assert 'created_at' in data

        # 验证文件已创建
        note_path = notes_api._get_stock_note_path('a_stock', '000001')
        assert note_path.exists()

        # 验证文件内容
        with open(note_path, 'r', encoding='utf-8') as f:
            saved_notes = json.load(f)
        assert len(saved_notes) == 1
        assert saved_notes[0]['title'] == "技术分析"

    def test_create_stock_note_minimal(self, client, temp_notes_dir):
        """测试创建最小笔记（只有内容）"""
        note_data = {
            "content": "简单笔记"
        }

        response = client.post(
            "/stocks/a_stock/000002",
            json=note_data
        )
        assert response.status_code == 200
        data = response.json()
        assert data['content'] == "简单笔记"
        assert data['title'] == ""
        assert data['tags'] == []

    def test_create_stock_note_invalid_market(self, client):
        """测试创建笔记时市场类型无效"""
        response = client.post(
            "/stocks/invalid_market/000001",
            json={"content": "Test content"}
        )
        assert response.status_code == 400
        assert "Invalid market type" in response.json()['detail']


class TestUpdateStockNote:
    """测试更新股票笔记端点"""

    def test_update_stock_note_success(self, client, temp_notes_dir):
        """测试成功更新股票笔记"""
        from stock_trading_system.api import notes_api
        notes_api._ensure_directories()

        # 先创建一个笔记
        note_path = notes_api._get_stock_note_path('a_stock', '000001')
        test_note = {
            "id": "test-id-1",
            "date": "2026-01-25",
            "title": "原标题",
            "content": "原内容",
            "tags": ["原标签"],
            "created_at": "2026-01-25T10:00:00",
            "updated_at": "2026-01-25T10:00:00"
        }
        with open(note_path, 'w', encoding='utf-8') as f:
            json.dump([test_note], f)

        # 更新笔记
        update_data = {
            "title": "新标题",
            "content": "新内容",
            "tags": ["新标签"]
        }

        response = client.put(
            "/stocks/a_stock/000001/test-id-1",
            json=update_data
        )
        assert response.status_code == 200
        data = response.json()
        assert data['title'] == "新标题"
        assert data['content'] == "新内容"
        assert data['tags'] == ["新标签"]
        assert data['id'] == "test-id-1"

        # 验证updated_at字段已更新
        assert data['updated_at'] != test_note['updated_at']

    def test_update_stock_note_not_found(self, client, temp_notes_dir):
        """测试更新不存在的笔记"""
        update_data = {
            "title": "新标题",
            "content": "新内容",
            "tags": []
        }

        response = client.put(
            "/stocks/a_stock/999999/non-existent-id",
            json=update_data
        )
        assert response.status_code == 404
        assert "Note not found" in response.json()['detail']


class TestDeleteStockNote:
    """测试删除股票笔记端点"""

    def test_delete_stock_note_success(self, client, temp_notes_dir):
        """测试成功删除股票笔记"""
        from stock_trading_system.api import notes_api
        notes_api._ensure_directories()

        # 先创建两个笔记
        note_path = notes_api._get_stock_note_path('a_stock', '000001')
        test_notes = [
            {
                "id": "test-id-1",
                "date": "2026-01-25",
                "title": "笔记1",
                "content": "内容1",
                "tags": [],
                "created_at": "2026-01-25T10:00:00",
                "updated_at": "2026-01-25T10:00:00"
            },
            {
                "id": "test-id-2",
                "date": "2026-01-24",
                "title": "笔记2",
                "content": "内容2",
                "tags": [],
                "created_at": "2026-01-24T10:00:00",
                "updated_at": "2026-01-24T10:00:00"
            }
        ]
        with open(note_path, 'w', encoding='utf-8') as f:
            json.dump(test_notes, f)

        # 删除第一个笔记
        response = client.delete("/stocks/a_stock/000001/test-id-1")
        assert response.status_code == 200
        assert "deleted successfully" in response.json()['message']

        # 验证只剩一个笔记
        with open(note_path, 'r', encoding='utf-8') as f:
            remaining_notes = json.load(f)
        assert len(remaining_notes) == 1
        assert remaining_notes[0]['id'] == "test-id-2"

    def test_delete_stock_note_not_found(self, client, temp_notes_dir):
        """测试删除不存在的笔记"""
        response = client.delete("/stocks/a_stock/999999/non-existent-id")
        assert response.status_code == 404
        assert "Note not found" in response.json()['detail']


class TestGetGlobalNotes:
    """测试获取全局笔记端点"""

    def test_get_global_notes_empty(self, client, temp_notes_dir):
        """测试获取空的全局笔记列表"""
        response = client.get("/global")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0

    def test_get_global_notes_with_entries(self, client, temp_notes_dir):
        """测试获取包含条目的全局笔记"""
        from stock_trading_system.api import notes_api
        notes_api._ensure_directories()

        # 创建测试数据
        test_notes = [
            {
                "id": "global-id-1",
                "date": "2026-01-25",
                "title": "交易策略",
                "content": "整体看多",
                "tags": ["策略"],
                "created_at": "2026-01-25T10:00:00",
                "updated_at": "2026-01-25T10:00:00"
            }
        ]

        with open(notes_api.GLOBAL_NOTES_FILE, 'w', encoding='utf-8') as f:
            json.dump(test_notes, f)

        response = client.get("/global")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]['title'] == "交易策略"


class TestCreateGlobalNote:
    """测试创建全局笔记端点"""

    def test_create_global_note_success(self, client, temp_notes_dir):
        """测试成功创建全局笔记"""
        note_data = {
            "title": "交易策略",
            "content": "# 整体市场分析",
            "tags": ["策略", "全局"]
        }

        response = client.post("/global", json=note_data)
        assert response.status_code == 200
        data = response.json()
        assert 'id' in data
        assert data['title'] == "交易策略"
        assert data['tags'] == ["策略", "全局"]


class TestUpdateGlobalNote:
    """测试更新全局笔记端点"""

    def test_update_global_note_success(self, client, temp_notes_dir):
        """测试成功更新全局笔记"""
        from stock_trading_system.api import notes_api
        notes_api._ensure_directories()

        # 先创建一个笔记
        test_note = {
            "id": "global-id-1",
            "date": "2026-01-25",
            "title": "原标题",
            "content": "原内容",
            "tags": [],
            "created_at": "2026-01-25T10:00:00",
            "updated_at": "2026-01-25T10:00:00"
        }
        with open(notes_api.GLOBAL_NOTES_FILE, 'w', encoding='utf-8') as f:
            json.dump([test_note], f)

        # 更新笔记
        update_data = {
            "title": "新标题",
            "content": "新内容",
            "tags": ["更新"]
        }

        response = client.put("/global/global-id-1", json=update_data)
        assert response.status_code == 200
        data = response.json()
        assert data['title'] == "新标题"


class TestDeleteGlobalNote:
    """测试删除全局笔记端点"""

    def test_delete_global_note_success(self, client, temp_notes_dir):
        """测试成功删除全局笔记"""
        from stock_trading_system.api import notes_api
        notes_api._ensure_directories()

        # 先创建一个笔记
        test_note = {
            "id": "global-id-1",
            "date": "2026-01-25",
            "title": "要删除的笔记",
            "content": "内容",
            "tags": [],
            "created_at": "2026-01-25T10:00:00",
            "updated_at": "2026-01-25T10:00:00"
        }
        with open(notes_api.GLOBAL_NOTES_FILE, 'w', encoding='utf-8') as f:
            json.dump([test_note], f)

        # 删除笔记
        response = client.delete("/global/global-id-1")
        assert response.status_code == 200

        # 验证已删除
        with open(notes_api.GLOBAL_NOTES_FILE, 'r', encoding='utf-8') as f:
            remaining_notes = json.load(f)
        assert len(remaining_notes) == 0


class TestNotesIntegration:
    """集成测试：笔记CRUD流程"""

    def test_full_stock_notes_workflow(self, client, temp_notes_dir):
        """测试完整的股票笔记CRUD流程"""
        # 1. 读取空列表
        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        assert len(response.json()) == 0

        # 2. 创建笔记
        note_data = {
            "title": "初始分析",
            "content": "看好此股票",
            "tags": ["分析"]
        }
        response = client.post("/stocks/a_stock/000001", json=note_data)
        assert response.status_code == 200
        created_note = response.json()
        note_id = created_note['id']

        # 3. 读取笔记验证
        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        notes = response.json()
        assert len(notes) == 1
        assert notes[0]['title'] == "初始分析"

        # 4. 更新笔记
        update_data = {
            "title": "更新后的分析",
            "content": "加仓",
            "tags": ["更新", "策略"]
        }
        response = client.put(f"/stocks/a_stock/000001/{note_id}", json=update_data)
        assert response.status_code == 200

        # 5. 读取更新后的笔记
        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        notes = response.json()
        assert notes[0]['title'] == "更新后的分析"
        assert notes[0]['tags'] == ["更新", "策略"]

        # 6. 删除笔记
        response = client.delete(f"/stocks/a_stock/000001/{note_id}")
        assert response.status_code == 200

        # 7. 验证已删除
        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        assert len(response.json()) == 0

    def test_multiple_notes_sorted_by_date(self, client, temp_notes_dir):
        """测试多条笔记按日期排序"""
        # 创建多条笔记
        notes_data = [
            {"title": "笔记1", "content": "内容1", "tags": []},
            {"title": "笔记2", "content": "内容2", "tags": []},
            {"title": "笔记3", "content": "内容3", "tags": []},
        ]

        for note_data in notes_data:
            client.post("/stocks/a_stock/000001", json=note_data)

        # 读取所有笔记
        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        notes = response.json()

        # 验证有3条笔记
        assert len(notes) == 3

        # 验证排序（最新的在前）
        # 由于创建时间不同，应该按创建时间倒序
        for i in range(len(notes) - 1):
            assert notes[i]['date'] >= notes[i + 1]['date']


class TestNotesEncoding:
    """测试笔记编码处理"""

    def test_chinese_characters(self, client, temp_notes_dir):
        """测试中文字符处理"""
        note_data = {
            "title": "股票分析",
            "content": "中文内容：平安银行、万科A、腾讯控股",
            "tags": ["中文", "测试"]
        }

        response = client.post("/stocks/a_stock/000001", json=note_data)
        assert response.status_code == 200

        response = client.get("/stocks/a_stock/000001")
        assert response.status_code == 200
        notes = response.json()
        assert '中文内容' in notes[0]['content']
        assert '平安银行' in notes[0]['content']

    def test_special_characters(self, client, temp_notes_dir):
        """测试特殊字符处理"""
        note_data = {
            "title": "特殊字符测试",
            "content": "价格：$123.45\n百分比：25.5%\n符号：@#$%^&*",
            "tags": ["特殊", "字符"]
        }

        response = client.post("/stocks/a_stock/000002", json=note_data)
        assert response.status_code == 200

        response = client.get("/stocks/a_stock/000002")
        assert response.status_code == 200
        notes = response.json()
        assert '$123.45' in notes[0]['content']
        assert '25.5%' in notes[0]['content']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
