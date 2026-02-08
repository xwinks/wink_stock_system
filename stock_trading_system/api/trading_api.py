"""
交易API模块

提供交易记录和持仓记录的CRUD接口。
数据使用Parquet格式存储。
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from pathlib import Path
import pandas as pd
import logging
from datetime import datetime
from uuid import UUID

from stock_trading_system.api.models import TransactionModel, PositionModel

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

router = APIRouter()

# 数据存储目录
TRADING_BASE_DIR = Path(__file__).parent.parent.parent / 'data' / 'trading'
TRANSACTIONS_DIR = TRADING_BASE_DIR / 'transactions'
POSITIONS_DIR = TRADING_BASE_DIR / 'positions'
TRANSACTIONS_FILE = TRANSACTIONS_DIR / 'transactions.parquet'
POSITIONS_FILE = POSITIONS_DIR / 'positions.parquet'

# Parquet引擎（优先使用pyarrow）
try:
    import pyarrow
    PARQUET_ENGINE = 'pyarrow'
except ImportError:
    try:
        import fastparquet
        PARQUET_ENGINE = 'fastparquet'
    except ImportError:
        PARQUET_ENGINE = None
        logger.warning("No Parquet engine available. Please install pyarrow or fastparquet.")


def _ensure_directories():
    """确保数据目录存在"""
    TRANSACTIONS_DIR.mkdir(parents=True, exist_ok=True)
    POSITIONS_DIR.mkdir(parents=True, exist_ok=True)


def _transaction_to_dict(transaction: TransactionModel) -> dict:
    """将TransactionModel转换为字典"""
    data = transaction.model_dump()
    # 转换datetime为ISO格式字符串
    if isinstance(data['date'], datetime):
        data['date'] = data['date'].isoformat()
    if isinstance(data['created_at'], datetime):
        data['created_at'] = data['created_at'].isoformat()
    return data


def _dict_to_transaction(data: dict) -> TransactionModel:
    """将字典转换为TransactionModel"""
    # 确保amount被计算
    if 'amount' not in data or data['amount'] is None:
        data['amount'] = round(data['price'] * data['quantity'], 2)
    return TransactionModel(**data)


def _position_to_dict(position: PositionModel) -> dict:
    """将PositionModel转换为字典"""
    data = position.model_dump()
    # 转换datetime为ISO格式字符串
    if isinstance(data['updated_at'], datetime):
        data['updated_at'] = data['updated_at'].isoformat()
    return data


def _dict_to_position(data: dict) -> PositionModel:
    """将字典转换为PositionModel"""
    return PositionModel(**data)


# ==================== 交易记录接口 ====================

@router.get("/transactions", response_model=List[TransactionModel])
async def get_transactions(
    market: Optional[str] = Query(None, description="市场类型过滤"),
    symbol: Optional[str] = Query(None, description="股票代码过滤")
):
    """
    获取所有交易记录

    支持按市场和股票代码过滤。

    Args:
        market: 可选，市场类型过滤 (a_stock, hk_stock, us_stock)
        symbol: 可选，股票代码过滤

    Returns:
        List[TransactionModel]: 交易记录列表

    Raises:
        HTTPException: 读取失败时返回500

    Examples:
        >>> GET /api/trading/transactions
        >>> GET /api/trading/transactions?market=a_stock&symbol=000001
    """
    try:
        _ensure_directories()

        # 检查文件是否存在
        if not TRANSACTIONS_FILE.exists():
            logger.info("交易记录文件不存在，返回空列表")
            return []

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise HTTPException(
                status_code=500,
                detail="Parquet engine not available. Please install pyarrow."
            )

        # 读取交易记录
        df = pd.read_parquet(TRANSACTIONS_FILE, engine=PARQUET_ENGINE)

        # 应用过滤条件
        if market:
            df = df[df['market'] == market]
        if symbol:
            df = df[df['symbol'] == symbol]

        # 转换为模型列表
        transactions = []
        for _, row in df.iterrows():
            data = row.to_dict()
            # 处理datetime字段
            if pd.notna(data.get('date')):
                if isinstance(data['date'], str):
                    data['date'] = datetime.fromisoformat(data['date'])
                else:
                    data['date'] = pd.to_datetime(data['date']).to_pydatetime()
            if pd.notna(data.get('created_at')):
                if isinstance(data['created_at'], str):
                    data['created_at'] = datetime.fromisoformat(data['created_at'])
                else:
                    data['created_at'] = pd.to_datetime(data['created_at']).to_pydatetime()
            transactions.append(TransactionModel(**data))

        logger.info(f"成功读取 {len(transactions)} 条交易记录")
        return transactions

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"读取交易记录失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/transactions/{market}/{symbol}", response_model=List[TransactionModel])
async def get_stock_transactions(market: str, symbol: str):
    """
    获取指定股票的交易记录

    Args:
        market: 市场类型 (a_stock, hk_stock, us_stock)
        symbol: 股票代码

    Returns:
        List[TransactionModel]: 交易记录列表

    Raises:
        HTTPException: 市场类型无效时返回400，读取失败时返回500
    """
    try:
        # 验证市场类型
        valid_markets = ['a_stock', 'hk_stock', 'us_stock']
        if market not in valid_markets:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid market type: {market}. Supported types: {', '.join(valid_markets)}"
            )

        return await get_transactions(market=market, symbol=symbol)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"读取股票交易记录失败: {market}_{symbol}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/transactions", response_model=TransactionModel)
async def add_transaction(transaction: TransactionModel):
    """
    添加交易记录

    Args:
        transaction: 交易记录数据

    Returns:
        TransactionModel: 添加的交易记录

    Raises:
        HTTPException: 数据验证失败或保存失败时返回500

    Examples:
        >>> POST /api/trading/transactions
        {
            "date": "2024-01-15T10:30:00",
            "symbol": "000001",
            "market": "a_stock",
            "type": "buy",
            "price": 10.5,
            "quantity": 1000,
            "notes": "买入平安银行"
        }
    """
    try:
        _ensure_directories()

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise HTTPException(
                status_code=500,
                detail="Parquet engine not available. Please install pyarrow."
            )

        # 读取现有数据
        if TRANSACTIONS_FILE.exists():
            df = pd.read_parquet(TRANSACTIONS_FILE, engine=PARQUET_ENGINE)
        else:
            df = pd.DataFrame()

        # 转换新记录为字典
        new_data = _transaction_to_dict(transaction)

        # 添加到DataFrame
        new_df = pd.DataFrame([new_data])
        if df.empty:
            df = new_df
        else:
            df = pd.concat([df, new_df], ignore_index=True)

        # 保存到Parquet文件
        df.to_parquet(TRANSACTIONS_FILE, engine=PARQUET_ENGINE, index=False)

        logger.info(f"成功添加交易记录: {transaction.symbol} {transaction.type.value} {transaction.quantity}@{transaction.price}")

        return transaction

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"添加交易记录失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.delete("/transactions/{transaction_id}")
async def delete_transaction(transaction_id: str):
    """
    删除交易记录

    Args:
        transaction_id: 交易记录ID

    Returns:
        Dict: 成功消息

    Raises:
        HTTPException: 记录不存在时返回404，删除失败时返回500
    """
    try:
        _ensure_directories()

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise HTTPException(
                status_code=500,
                detail="Parquet engine not available. Please install pyarrow."
            )

        # 检查文件是否存在
        if not TRANSACTIONS_FILE.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Transaction not found: {transaction_id}"
            )

        # 读取现有数据
        df = pd.read_parquet(TRANSACTIONS_FILE, engine=PARQUET_ENGINE)

        # 查找记录
        if transaction_id not in df['id'].values:
            raise HTTPException(
                status_code=404,
                detail=f"Transaction not found: {transaction_id}"
            )

        # 删除记录
        df = df[df['id'] != transaction_id]

        # 保存到Parquet文件
        df.to_parquet(TRANSACTIONS_FILE, engine=PARQUET_ENGINE, index=False)

        logger.info(f"成功删除交易记录: {transaction_id}")

        return {"message": "Transaction deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除交易记录失败: {transaction_id}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


# ==================== 持仓记录接口 ====================

@router.get("/positions", response_model=List[PositionModel])
async def get_positions():
    """
    获取所有持仓记录

    Returns:
        List[PositionModel]: 持仓记录列表

    Raises:
        HTTPException: 读取失败时返回500
    """
    try:
        _ensure_directories()

        # 检查文件是否存在
        if not POSITIONS_FILE.exists():
            logger.info("持仓记录文件不存在，返回空列表")
            return []

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise HTTPException(
                status_code=500,
                detail="Parquet engine not available. Please install pyarrow."
            )

        # 读取持仓记录
        df = pd.read_parquet(POSITIONS_FILE, engine=PARQUET_ENGINE)

        # 转换为模型列表
        positions = []
        for _, row in df.iterrows():
            data = row.to_dict()
            # 处理datetime字段
            if pd.notna(data.get('updated_at')):
                if isinstance(data['updated_at'], str):
                    data['updated_at'] = datetime.fromisoformat(data['updated_at'])
                else:
                    data['updated_at'] = pd.to_datetime(data['updated_at']).to_pydatetime()
            positions.append(PositionModel(**data))

        logger.info(f"成功读取 {len(positions)} 条持仓记录")
        return positions

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"读取持仓记录失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/positions/{market}/{symbol}", response_model=List[PositionModel])
async def get_stock_position(market: str, symbol: str):
    """
    获取指定股票的持仓记录

    Args:
        market: 市场类型 (a_stock, hk_stock, us_stock)
        symbol: 股票代码

    Returns:
        List[PositionModel]: 持仓记录列表

    Raises:
        HTTPException: 市场类型无效时返回400，读取失败时返回500
    """
    try:
        # 验证市场类型
        valid_markets = ['a_stock', 'hk_stock', 'us_stock']
        if market not in valid_markets:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid market type: {market}. Supported types: {', '.join(valid_markets)}"
            )

        _ensure_directories()

        # 检查文件是否存在
        if not POSITIONS_FILE.exists():
            logger.info(f"持仓记录文件不存在，返回空列表: {market}_{symbol}")
            return []

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise HTTPException(
                status_code=500,
                detail="Parquet engine not available. Please install pyarrow."
            )

        # 读取持仓记录
        df = pd.read_parquet(POSITIONS_FILE, engine=PARQUET_ENGINE)

        # 过滤指定股票
        df = df[(df['market'] == market) & (df['symbol'] == symbol)]

        # 转换为模型列表
        positions = []
        for _, row in df.iterrows():
            data = row.to_dict()
            # 处理datetime字段
            if pd.notna(data.get('updated_at')):
                if isinstance(data['updated_at'], str):
                    data['updated_at'] = datetime.fromisoformat(data['updated_at'])
                else:
                    data['updated_at'] = pd.to_datetime(data['updated_at']).to_pydatetime()
            positions.append(PositionModel(**data))

        logger.info(f"成功读取 {len(positions)} 条持仓记录: {market}_{symbol}")
        return positions

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"读取股票持仓记录失败: {market}_{symbol}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/positions", response_model=PositionModel)
async def add_or_update_position(position: PositionModel):
    """
    添加或更新持仓记录

    如果该股票的持仓已存在，则更新；否则添加新记录。

    Args:
        position: 持仓记录数据

    Returns:
        PositionModel: 添加或更新的持仓记录

    Raises:
        HTTPException: 数据验证失败或保存失败时返回500

    Examples:
        >>> POST /api/trading/positions
        {
            "symbol": "000001",
            "market": "a_stock",
            "quantity": 1000,
            "avg_cost": 10.5,
            "current_price": 11.2,
            "notes": "长期持有"
        }
    """
    try:
        _ensure_directories()

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise HTTPException(
                status_code=500,
                detail="Parquet engine not available. Please install pyarrow."
            )

        # 读取现有数据
        if POSITIONS_FILE.exists():
            df = pd.read_parquet(POSITIONS_FILE, engine=PARQUET_ENGINE)
        else:
            df = pd.DataFrame()

        # 转换记录为字典
        position_data = _position_to_dict(position)

        # 检查是否已存在相同股票的持仓
        if not df.empty:
            existing_idx = df[(df['market'] == position.market.value) & (df['symbol'] == position.symbol)].index
            if len(existing_idx) > 0:
                # 保留原有ID，更新其他字段
                original_id = df.loc[existing_idx[0], 'id']
                position_data['id'] = original_id
                df.loc[existing_idx[0], :] = position_data
                # 更新position对象的id为原始ID
                position.id = original_id
                logger.info(f"更新持仓记录: {position.symbol}, ID: {original_id}")
            else:
                # 添加新记录
                new_df = pd.DataFrame([position_data])
                df = pd.concat([df, new_df], ignore_index=True)
                logger.info(f"添加新持仓记录: {position.symbol}")
        else:
            # 添加第一条记录
            df = pd.DataFrame([position_data])
            logger.info(f"添加第一条持仓记录: {position.symbol}")

        # 保存到Parquet文件
        df.to_parquet(POSITIONS_FILE, engine=PARQUET_ENGINE, index=False)

        return position

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"保存持仓记录失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.delete("/positions/{position_id}")
async def delete_position(position_id: str):
    """
    删除持仓记录

    Args:
        position_id: 持仓记录ID

    Returns:
        Dict: 成功消息

    Raises:
        HTTPException: 记录不存在时返回404，删除失败时返回500
    """
    try:
        _ensure_directories()

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise HTTPException(
                status_code=500,
                detail="Parquet engine not available. Please install pyarrow."
            )

        # 检查文件是否存在
        if not POSITIONS_FILE.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Position not found: {position_id}"
            )

        # 读取现有数据
        df = pd.read_parquet(POSITIONS_FILE, engine=PARQUET_ENGINE)

        # 查找记录
        if position_id not in df['id'].values:
            raise HTTPException(
                status_code=404,
                detail=f"Position not found: {position_id}"
            )

        # 删除记录
        df = df[df['id'] != position_id]

        # 保存到Parquet文件
        df.to_parquet(POSITIONS_FILE, engine=PARQUET_ENGINE, index=False)

        logger.info(f"成功删除持仓记录: {position_id}")

        return {"message": "Position deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除持仓记录失败: {position_id}, 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
