"""
笔记API模块

提供股票笔记和全局笔记的读写接口。
笔记以JSON数组格式存储，每个笔记条目包含日期、标题、内容、标签等信息。
"""

from fastapi import APIRouter, HTTPException
from pathlib import Path
import logging
import json
from datetime import datetime
from typing import List
from stock_trading_system.api.models import NoteEntryModel, CreateNoteModel, UpdateNoteModel, NoteContentModel

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

router = APIRouter()

# 笔记存储目录
NOTES_BASE_DIR = Path(__file__).parent.parent.parent / 'data' / 'notes'
STOCKS_NOTES_DIR = NOTES_BASE_DIR / 'stocks'
GLOBAL_NOTES_DIR = NOTES_BASE_DIR / 'global'
GLOBAL_NOTES_FILE = GLOBAL_NOTES_DIR / 'global_notes.json'


def _ensure_directories():
    """确保笔记目录存在"""
    STOCKS_NOTES_DIR.mkdir(parents=True, exist_ok=True)
    GLOBAL_NOTES_DIR.mkdir(parents=True, exist_ok=True)


def _get_stock_note_path(market: str, symbol: str) -> Path:
    """
    获取股票笔记文件路径

    Args:
        market: 市场类型
        symbol: 股票代码

    Returns:
        Path: 笔记文件路径（JSON格式）
    """
    filename = f"{market}_{symbol}.json"
    return STOCKS_NOTES_DIR / filename


def _load_notes_from_file(note_path: Path) -> List[dict]:
    """
    从JSON文件加载笔记列表

    Args:
        note_path: 笔记文件路径

    Returns:
        List[dict]: 笔记列表
    """
    if note_path.exists():
        try:
            with open(note_path, 'r', encoding='utf-8') as f:
                notes = json.load(f)
                return notes if isinstance(notes, list) else []
        except json.JSONDecodeError:
            logger.warning(f"Invalid JSON in {note_path}, returning empty list")
            return []
    return []


def _save_notes_to_file(note_path: Path, notes: List[dict]):
    """
    保存笔记列表到JSON文件

    Args:
        note_path: 笔记文件路径
        notes: 笔记列表
    """
    with open(note_path, 'w', encoding='utf-8') as f:
        json.dump(notes, f, ensure_ascii=False, indent=2)


def _sort_notes_by_date(notes: List[dict]) -> List[dict]:
    """
    按日期排序笔记（最新的在前）

    Args:
        notes: 笔记列表

    Returns:
        List[dict]: 排序后的笔记列表
    """
    return sorted(notes, key=lambda x: x.get('date', ''), reverse=True)


@router.get("/stocks/{market}/{symbol}", response_model=List[NoteEntryModel])
async def get_stock_notes(market: str, symbol: str):
    """
    获取股票笔记列表

    读取指定股票的所有笔记条目，按日期降序排列（最新的在前）。

    Args:
        market: 市场类型 (a_stock, hk_stock, us_stock)
        symbol: 股票代码

    Returns:
        List[NoteEntryModel]: 笔记列表

    Raises:
        HTTPException: 市场类型无效时返回400，读取失败时返回500

    Examples:
        >>> GET /api/notes/stocks/a_stock/000001
        [
          {
            "id": "uuid",
            "date": "2026-01-25",
            "title": "分析报告",
            "content": "markdown content",
            "tags": ["分析", "策略"],
            "created_at": "2026-01-25T10:00:00",
            "updated_at": "2026-01-25T10:00:00"
          }
        ]
    """
    try:
        # 验证市场类型
        valid_markets = ['a_stock', 'hk_stock', 'us_stock']
        if market not in valid_markets:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid market type: {market}. Supported types: {', '.join(valid_markets)}"
            )

        # 确保目录存在
        _ensure_directories()

        # 获取笔记文件路径
        note_path = _get_stock_note_path(market, symbol)

        # 加载笔记
        notes = _load_notes_from_file(note_path)

        # 按日期排序（最新的在前）
        notes = _sort_notes_by_date(notes)

        logger.info(f"成功读取股票笔记: {market}_{symbol}, 共 {len(notes)} 条")

        return notes

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"读取股票笔记失败: {market}_{symbol}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/stocks/{market}/{symbol}", response_model=NoteEntryModel)
async def create_stock_note(market: str, symbol: str, note: CreateNoteModel):
    """
    创建新的股票笔记

    为指定股票创建一条新的笔记条目。

    Args:
        market: 市场类型 (a_stock, hk_stock, us_stock)
        symbol: 股票代码
        note: 笔记内容，包含title, content, tags

    Returns:
        NoteEntryModel: 创建的笔记条目

    Raises:
        HTTPException: 市场类型无效时返回400，保存失败时返回500

    Examples:
        >>> POST /api/notes/stocks/a_stock/000001
        {
          "title": "技术分析",
          "content": "# 平安银行分析\\n\\nMACD金叉",
          "tags": ["技术分析", "策略"]
        }
    """
    try:
        # 验证市场类型
        valid_markets = ['a_stock', 'hk_stock', 'us_stock']
        if market not in valid_markets:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid market type: {market}. Supported types: {', '.join(valid_markets)}"
            )

        # 确保目录存在
        _ensure_directories()

        # 获取笔记文件路径
        note_path = _get_stock_note_path(market, symbol)

        # 加载现有笔记
        notes = _load_notes_from_file(note_path)

        # 创建新笔记
        now = datetime.now()
        new_note = {
            "id": str(uuid4()),
            "date": now.strftime('%Y-%m-%d'),
            "title": note.title,
            "content": note.content,
            "tags": note.tags,
            "created_at": now.isoformat(),
            "updated_at": now.isoformat()
        }

        # 添加到列表
        notes.append(new_note)

        # 保存到文件
        _save_notes_to_file(note_path, notes)

        logger.info(f"成功创建股票笔记: {market}_{symbol}, ID: {new_note['id']}")

        return new_note

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建股票笔记失败: {market}_{symbol}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.put("/stocks/{market}/{symbol}/{note_id}", response_model=NoteEntryModel)
async def update_stock_note(market: str, symbol: str, note_id: str, note: UpdateNoteModel):
    """
    更新指定的股票笔记

    更新指定ID的笔记内容。

    Args:
        market: 市场类型 (a_stock, hk_stock, us_stock)
        symbol: 股票代码
        note_id: 笔记ID
        note: 更新的笔记内容

    Returns:
        NoteEntryModel: 更新后的笔记条目

    Raises:
        HTTPException: 市场类型无效时返回400，笔记不存在时返回404，更新失败时返回500

    Examples:
        >>> PUT /api/notes/stocks/a_stock/000001/{note_id}
        {
          "title": "更新的标题",
          "content": "更新的内容",
          "tags": ["更新"]
        }
    """
    try:
        # 验证市场类型
        valid_markets = ['a_stock', 'hk_stock', 'us_stock']
        if market not in valid_markets:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid market type: {market}. Supported types: {', '.join(valid_markets)}"
            )

        # 确保目录存在
        _ensure_directories()

        # 获取笔记文件路径
        note_path = _get_stock_note_path(market, symbol)

        # 加载现有笔记
        notes = _load_notes_from_file(note_path)

        # 查找指定的笔记
        note_found = False
        for n in notes:
            if n.get('id') == note_id:
                n['title'] = note.title
                n['content'] = note.content
                n['tags'] = note.tags
                n['updated_at'] = datetime.now().isoformat()
                note_found = True
                break

        if not note_found:
            raise HTTPException(status_code=404, detail=f"Note not found: {note_id}")

        # 保存到文件
        _save_notes_to_file(note_path, notes)

        logger.info(f"成功更新股票笔记: {market}_{symbol}, ID: {note_id}")

        # 返回更新后的笔记
        for n in notes:
            if n.get('id') == note_id:
                return n

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新股票笔记失败: {market}_{symbol}, ID: {note_id}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.delete("/stocks/{market}/{symbol}/{note_id}")
async def delete_stock_note(market: str, symbol: str, note_id: str):
    """
    删除指定的股票笔记

    删除指定ID的笔记。

    Args:
        market: 市场类型 (a_stock, hk_stock, us_stock)
        symbol: 股票代码
        note_id: 笔记ID

    Returns:
        Dict: 成功消息

    Raises:
        HTTPException: 市场类型无效时返回400，笔记不存在时返回404，删除失败时返回500

    Examples:
        >>> DELETE /api/notes/stocks/a_stock/000001/{note_id}
        {"message": "Note deleted successfully"}
    """
    try:
        # 验证市场类型
        valid_markets = ['a_stock', 'hk_stock', 'us_stock']
        if market not in valid_markets:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid market type: {market}. Supported types: {', '.join(valid_markets)}"
            )

        # 确保目录存在
        _ensure_directories()

        # 获取笔记文件路径
        note_path = _get_stock_note_path(market, symbol)

        # 加载现有笔记
        notes = _load_notes_from_file(note_path)

        # 查找并删除指定的笔记
        original_length = len(notes)
        notes = [n for n in notes if n.get('id') != note_id]

        if len(notes) == original_length:
            raise HTTPException(status_code=404, detail=f"Note not found: {note_id}")

        # 保存到文件
        _save_notes_to_file(note_path, notes)

        logger.info(f"成功删除股票笔记: {market}_{symbol}, ID: {note_id}")

        return {"message": "Note deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除股票笔记失败: {market}_{symbol}, ID: {note_id}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


# 兼容旧版API：使用单一内容字段（用于向后兼容）
@router.post("/stocks/{market}/{symbol}/legacy")
async def save_stock_notes_legacy(market: str, symbol: str, note: NoteContentModel):
    """
    保存股票笔记（旧版API，用于向后兼容）

    保存指定股票的Markdown格式笔记。将内容转换为单条笔记条目。

    Args:
        market: 市场类型 (a_stock, hk_stock, us_stock)
        symbol: 股票代码
        note: 笔记内容，包含content字段（Markdown文本）

    Returns:
        Dict: 成功消息

    Raises:
        HTTPException: 市场类型无效时返回400，保存失败时返回500

    Examples:
        >>> POST /api/notes/stocks/a_stock/000001/legacy
        {"content": "# 平安银行分析\\n\\n技术指标良好..."}
        {"message": "Notes saved successfully"}
    """
    try:
        # 验证市场类型
        valid_markets = ['a_stock', 'hk_stock', 'us_stock']
        if market not in valid_markets:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid market type: {market}. Supported types: {', '.join(valid_markets)}"
            )

        # 确保目录存在
        _ensure_directories()

        # 获取笔记文件路径
        note_path = _get_stock_note_path(market, symbol)

        # 加载现有笔记
        notes = _load_notes_from_file(note_path)

        # 检查是否已有"导入的笔记"条目，如果有则更新，否则创建
        now = datetime.now()
        legacy_note = None
        for n in notes:
            if n.get('title') == '导入的笔记' or not n.get('title'):
                n['content'] = note.content
                n['updated_at'] = now.isoformat()
                legacy_note = n
                break

        if not legacy_note:
            legacy_note = {
                "id": str(uuid4()),
                "date": now.strftime('%Y-%m-%d'),
                "title": "导入的笔记",
                "content": note.content,
                "tags": [],
                "created_at": now.isoformat(),
                "updated_at": now.isoformat()
            }
            notes.append(legacy_note)

        # 保存到文件
        _save_notes_to_file(note_path, notes)

        logger.info(f"成功保存股票笔记(legacy): {market}_{symbol}, 内容长度: {len(note.content)}")

        return {"message": "Notes saved successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"保存股票笔记失败: {market}_{symbol}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/global", response_model=List[NoteEntryModel])
async def get_global_notes():
    """
    获取全局笔记列表

    读取全局笔记的所有条目，按日期降序排列。

    Returns:
        List[NoteEntryModel]: 笔记列表

    Raises:
        HTTPException: 读取失败时返回500

    Examples:
        >>> GET /api/notes/global
        [
          {
            "id": "uuid",
            "date": "2026-01-25",
            "title": "交易策略",
            "content": "markdown content",
            "tags": ["策略", "全局"]
          }
        ]
    """
    try:
        # 确保目录存在
        _ensure_directories()

        # 加载全局笔记
        notes = _load_notes_from_file(GLOBAL_NOTES_FILE)

        # 按日期排序（最新的在前）
        notes = _sort_notes_by_date(notes)

        logger.info(f"成功读取全局笔记, 共 {len(notes)} 条")

        return notes

    except Exception as e:
        logger.error(f"读取全局笔记失败, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/global", response_model=NoteEntryModel)
async def create_global_note(note: CreateNoteModel):
    """
    创建新的全局笔记

    创建一条新的全局笔记条目。

    Args:
        note: 笔记内容，包含title, content, tags

    Returns:
        NoteEntryModel: 创建的笔记条目

    Raises:
        HTTPException: 保存失败时返回500

    Examples:
        >>> POST /api/notes/global
        {
          "title": "交易策略",
          "content": "# 整体市场分析",
          "tags": ["策略", "全局"]
        }
    """
    try:
        # 确保目录存在
        _ensure_directories()

        # 加载现有笔记
        notes = _load_notes_from_file(GLOBAL_NOTES_FILE)

        # 创建新笔记
        now = datetime.now()
        new_note = {
            "id": str(uuid4()),
            "date": now.strftime('%Y-%m-%d'),
            "title": note.title,
            "content": note.content,
            "tags": note.tags,
            "created_at": now.isoformat(),
            "updated_at": now.isoformat()
        }

        # 添加到列表
        notes.append(new_note)

        # 保存到文件
        _save_notes_to_file(GLOBAL_NOTES_FILE, notes)

        logger.info(f"成功创建全局笔记, ID: {new_note['id']}")

        return new_note

    except Exception as e:
        logger.error(f"创建全局笔记失败, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.put("/global/{note_id}", response_model=NoteEntryModel)
async def update_global_note(note_id: str, note: UpdateNoteModel):
    """
    更新指定的全局笔记

    更新指定ID的全局笔记内容。

    Args:
        note_id: 笔记ID
        note: 更新的笔记内容

    Returns:
        NoteEntryModel: 更新后的笔记条目

    Raises:
        HTTPException: 笔记不存在时返回404，更新失败时返回500
    """
    try:
        # 确保目录存在
        _ensure_directories()

        # 加载现有笔记
        notes = _load_notes_from_file(GLOBAL_NOTES_FILE)

        # 查找指定的笔记
        note_found = False
        for n in notes:
            if n.get('id') == note_id:
                n['title'] = note.title
                n['content'] = note.content
                n['tags'] = note.tags
                n['updated_at'] = datetime.now().isoformat()
                note_found = True
                break

        if not note_found:
            raise HTTPException(status_code=404, detail=f"Note not found: {note_id}")

        # 保存到文件
        _save_notes_to_file(GLOBAL_NOTES_FILE, notes)

        logger.info(f"成功更新全局笔记, ID: {note_id}")

        # 返回更新后的笔记
        for n in notes:
            if n.get('id') == note_id:
                return n

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新全局笔记失败, ID: {note_id}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.delete("/global/{note_id}")
async def delete_global_note(note_id: str):
    """
    删除指定的全局笔记

    删除指定ID的全局笔记。

    Args:
        note_id: 笔记ID

    Returns:
        Dict: 成功消息

    Raises:
        HTTPException: 笔记不存在时返回404，删除失败时返回500
    """
    try:
        # 确保目录存在
        _ensure_directories()

        # 加载现有笔记
        notes = _load_notes_from_file(GLOBAL_NOTES_FILE)

        # 查找并删除指定的笔记
        original_length = len(notes)
        notes = [n for n in notes if n.get('id') != note_id]

        if len(notes) == original_length:
            raise HTTPException(status_code=404, detail=f"Note not found: {note_id}")

        # 保存到文件
        _save_notes_to_file(GLOBAL_NOTES_FILE, notes)

        logger.info(f"成功删除全局笔记, ID: {note_id}")

        return {"message": "Note deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除全局笔记失败, ID: {note_id}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


# 兼容旧版全局笔记API
@router.post("/global/legacy")
async def save_global_notes_legacy(note: NoteContentModel):
    """
    保存全局笔记（旧版API，用于向后兼容）

    保存全局Markdown格式笔记。将内容转换为单条笔记条目。

    Args:
        note: 笔记内容，包含content字段（Markdown文本）

    Returns:
        Dict: 成功消息

    Raises:
        HTTPException: 保存失败时返回500

    Examples:
        >>> POST /api/notes/global/legacy
        {"content": "# 交易策略\\n\\n整体市场分析..."}
        {"message": "Global notes saved successfully"}
    """
    try:
        # 确保目录存在
        _ensure_directories()

        # 加载现有笔记
        notes = _load_notes_from_file(GLOBAL_NOTES_FILE)

        # 检查是否已有"导入的笔记"条目
        now = datetime.now()
        legacy_note = None
        for n in notes:
            if n.get('title') == '导入的笔记' or not n.get('title'):
                n['content'] = note.content
                n['updated_at'] = now.isoformat()
                legacy_note = n
                break

        if not legacy_note:
            legacy_note = {
                "id": str(uuid4()),
                "date": now.strftime('%Y-%m-%d'),
                "title": "导入的笔记",
                "content": note.content,
                "tags": [],
                "created_at": now.isoformat(),
                "updated_at": now.isoformat()
            }
            notes.append(legacy_note)

        # 保存到文件
        _save_notes_to_file(GLOBAL_NOTES_FILE, notes)

        logger.info(f"成功保存全局笔记(legacy), 内容长度: {len(note.content)}")

        return {"message": "Global notes saved successfully"}

    except Exception as e:
        logger.error(f"保存全局笔记失败, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


# 需要导入uuid4
from uuid import uuid4
