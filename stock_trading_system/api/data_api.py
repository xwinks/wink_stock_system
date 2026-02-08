"""
数据API模块

提供数据查询的RESTful API接口。
支持获取股票和期货列表、日线数据、最新数据等功能。
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional
import pandas as pd
from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType

router = APIRouter()


def parse_market_type(market: str) -> MarketType:
    """
    解析市场类型字符串为枚举

    Args:
        market: 市场类型字符串

    Returns:
        MarketType: 市场类型枚举

    Raises:
        HTTPException: 市场类型无效时返回400错误
    """
    market_upper = market.upper()
    market_map = {
        "A_STOCK": MarketType.A_SHARE,
        "HK_STOCK": MarketType.HK_STOCK,
        "US_STOCK": MarketType.US_STOCK,
        "CN_FUTURES": MarketType.FUTURES_CN,
        "US_FUTURES": MarketType.FUTURES_US
    }

    if market_upper not in market_map:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Invalid market type: {market}. "
                f"Supported types: a_stock, hk_stock, us_stock, cn_futures, us_futures"
            )
        )

    return market_map[market_upper]


@router.get("/stocks")
async def get_stock_list(market: str = Query("a_stock")):
    """
    获取股票/期货列表

    Args:
        market: 市场类型 (a_stock, hk_stock, us_stock, cn_futures, us_futures)，默认为a_stock

    Returns:
        List[Dict]: 股票/期货列表，每个字典包含代码和名称

    Raises:
        HTTPException: 市场类型无效时返回400错误
    """
    try:
        dm = DataManager()
        market_type = parse_market_type(market)
        return dm.get_stock_list(market_type)
    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/daily/{symbol}")
async def get_daily_data(
    symbol: str,
    market: str = Query("a_stock"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    """
    获取日线数据

    Args:
        symbol: 股票/期货代码
        market: 市场类型 (a_stock, hk_stock, us_stock, cn_futures, us_futures)，默认为a_stock
        start_date: 开始日期，格式YYYY-MM-DD（可选）
        end_date: 结束日期，格式YYYY-MM-DD（可选）

    Returns:
        List[Dict]: 日线数据列表，每个字典包含日期和OHLCV数据

    Raises:
        HTTPException: 数据未找到返回404，市场类型无效返回400
    """
    try:
        dm = DataManager()
        market_type = parse_market_type(market)

        data = dm.get_daily_data(symbol, market_type, start_date, end_date)

        if data is None or data.empty:
            raise HTTPException(
                status_code=404,
                detail=f"Data not found for symbol: {symbol}, market: {market}"
            )

        # 将索引（日期）转换为列，确保前端能收到 date 字段
        data = data.reset_index()

        # 将 datetime64 转换为字符串格式（ISO 8601）
        if 'date' in data.columns:
            data['date'] = data['date'].dt.strftime('%Y-%m-%d')

        return data.to_dict(orient='records')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/minute/{symbol}")
async def get_minute_data(
    symbol: str,
    market: str = Query("a_stock"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    period: str = Query("5min", description="时间周期: 5min, 15min, 30min, 1h, 4h, 1D")
):
    """
    获取分钟线数据（支持重采样）

    Args:
        symbol: 股票/期货代码
        market: 市场类型 (a_stock, hk_stock, us_stock, cn_futures, us_futures)，默认为a_stock
        start_date: 开始日期，格式YYYY-MM-DD（可选）
        end_date: 结束日期，格式YYYY-MM-DD（可选）
        period: 时间周期 (5min, 15min, 30min, 1h, 4h, 1D)，默认为5min

    Returns:
        List[Dict]: 分钟线数据列表，每个字典包含datetime和OHLCV数据

    Raises:
        HTTPException: 数据未找到返回404，市场类型无效返回400，周期无效返回400
    """
    try:
        dm = DataManager()
        market_type = parse_market_type(market)

        data = dm.get_minute_data(symbol, market_type, start_date, end_date, period)

        if data is None or data.empty:
            raise HTTPException(
                status_code=404,
                detail=f"Minute data not found for symbol: {symbol}, market: {market}, period: {period}"
            )

        # 将索引（datetime）转换为列，确保前端能收到 datetime 字段
        data = data.reset_index()

        # 将 datetime64 转换为字符串格式（ISO 8601）
        if 'datetime' in data.columns:
            data['datetime'] = data['datetime'].dt.strftime('%Y-%m-%d %H:%M:%S')

        return data.to_dict(orient='records')
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/latest/{symbol}")
async def get_latest_data(symbol: str, market: str = Query("a_stock")):
    """
    获取最新数据

    Args:
        symbol: 股票/期货代码
        market: 市场类型 (a_stock, hk_stock, us_stock, cn_futures, us_futures)，默认为a_stock

    Returns:
        List[Dict]: 最新的日线数据列表

    Raises:
        HTTPException: 数据未找到返回404，市场类型无效返回400
    """
    try:
        dm = DataManager()
        market_type = parse_market_type(market)

        data = dm.get_latest_data(symbol, market_type)

        if data is None or data.empty:
            raise HTTPException(
                status_code=404,
                detail=f"Latest data not found for symbol: {symbol}, market: {market}"
            )

        # 将索引（日期）转换为列，确保前端能收到 date 字段
        data = data.reset_index()

        # 将 datetime64 转换为字符串格式（ISO 8601）
        if 'date' in data.columns:
            data['date'] = data['date'].dt.strftime('%Y-%m-%d')

        return data.to_dict(orient='records')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/update")
async def update_data(market: str, symbol: str, start_date: str, end_date: str):
    """
    更新数据（触发爬虫）

    注意：此端点将在后续任务中实现爬虫集成

    Args:
        market: 市场类型
        symbol: 股票代码
        start_date: 开始日期
        end_date: 结束日期

    Raises:
        HTTPException: 总是返回501（未实现）

    TODO:
        在后续任务中实现爬虫集成
    """
    raise HTTPException(status_code=501, detail="Not implemented yet - crawler integration will be added in future tasks")


@router.get("/daily/{symbol}/convert")
async def convert_daily_data(
    symbol: str,
    period: str = Query("daily", description="周期类型: daily, weekly, monthly, yearly"),
    market: str = Query("a_stock"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    ma: str = Query(None, description="移动平均线周期，逗号分隔，如: 5,20,60,200,250")
):
    """
    将日线数据转换为不同周期

    Args:
        symbol: 股票代码
        period: 周期类型 (daily, weekly, monthly, yearly)，默认为daily
        market: 市场类型 (a_stock, hk_stock, us_stock)，默认为a_stock
        start_date: 开始日期，格式YYYY-MM-DD（可选）
        end_date: 结束日期，格式YYYY-MM-DD（可选）
        ma: 移动平均线周期，逗号分隔，如: 5,20,60,200,250（可选）

    Returns:
        List[Dict]: 转换后的数据列表，每个字典包含日期和OHLCV数据，如果指定了ma参数则包含移动平均线

    Raises:
        HTTPException: 数据未找到返回404，市场类型无效返回400，周期类型无效返回400
    """
    try:
        dm = DataManager()

        # 转换市场类型字符串为枚举
        market_upper = market.upper()
        if market_upper == "A_STOCK":
            market_type = MarketType.A_SHARE
        elif market_upper == "HK_STOCK":
            market_type = MarketType.HK_STOCK
        elif market_upper == "US_STOCK":
            market_type = MarketType.US_STOCK
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid market type: {market}. Supported types: a_stock, hk_stock, us_stock"
            )

        # 获取日线数据
        data = dm.get_daily_data(symbol, market_type, start_date, end_date)

        if data is None or data.empty:
            raise HTTPException(
                status_code=404,
                detail=f"Data not found for symbol: {symbol}, market: {market}"
            )

        # 根据周期类型转换数据
        period_lower = period.lower()
        if period_lower == "daily":
            # 日线数据直接返回
            converted_data = data
        elif period_lower == "weekly":
            # 周线：每周取最后一个交易日的数据，OHLC使用周内汇总
            converted_data = _resample_ohlcv(data, 'W')
        elif period_lower == "monthly":
            # 月线：每月取最后一个交易日的数据
            converted_data = _resample_ohlcv(data, 'ME')  # 使用ME替代M（pandas 2.2+）
        elif period_lower == "yearly":
            # 年线：每年取最后一个交易日的数据
            converted_data = _resample_ohlcv(data, 'YE')  # 使用YE替代Y（pandas 2.2+）
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid period type: {period}. Supported types: daily, weekly, monthly, yearly"
            )

        # 将索引（日期）转换为列
        converted_data = converted_data.reset_index()

        # 如果请求了移动平均线，则计算
        if ma:
            try:
                # 解析移动平均线周期
                ma_periods = [int(p.strip()) for p in ma.split(',') if p.strip().isdigit()]

                if ma_periods:
                    # 计算移动平均线（在转换为日期字符串之前）
                    converted_data = _calculate_moving_averages(converted_data.set_index('date'), ma_periods)
                    converted_data = converted_data.reset_index()

                    # 将移动平均线的NaN转换为null（JSON兼容）
                    for ma_col in [f'ma{p}' for p in ma_periods]:
                        if ma_col in converted_data.columns:
                            # 使用replace将NaN替换为None
                            converted_data[ma_col] = converted_data[ma_col].replace({float('nan'): None})
            except Exception as e:
                # 如果移动平均线计算失败，记录错误但继续返回OHLCV数据
                print(f"Warning: Failed to calculate moving averages: {str(e)}")

        # 将 datetime64 转换为字符串格式（ISO 8601）
        if 'date' in converted_data.columns:
            converted_data['date'] = converted_data['date'].dt.strftime('%Y-%m-%d')

        # 转换为字典列表，同时处理NaN值
        import numpy as np
        records = []
        for idx, row in converted_data.iterrows():
            record = {}
            for col in converted_data.columns:
                val = row[col]
                # 处理NaN值
                if pd.isna(val) or (isinstance(val, float) and np.isnan(val)):
                    record[col] = None
                else:
                    record[col] = val
            records.append(record)

        return records
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


def _resample_ohlcv(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    """
    将日线数据重采样为不同周期的OHLCV数据

    Args:
        df: 日线数据，索引为日期
        rule: 重采样规则 ('W'=周, 'M'=月, 'Y'=年)

    Returns:
        pd.DataFrame: 重采样后的数据
    """
    # 确保索引是DatetimeIndex
    if not isinstance(df.index, pd.DatetimeIndex):
        df.index = pd.to_datetime(df.index)

    # 重采样并计算OHLCV
    resampled = pd.DataFrame()
    resampled['open'] = df['open'].resample(rule).first()
    resampled['high'] = df['high'].resample(rule).max()
    resampled['low'] = df['low'].resample(rule).min()
    resampled['close'] = df['close'].resample(rule).last()
    resampled['volume'] = df['volume'].resample(rule).sum()

    # 如果有amount列，也进行累加
    if 'amount' in df.columns:
        resampled['amount'] = df['amount'].resample(rule).sum()

    # 删除包含NaN的行（可能是由于没有数据的时间段）
    resampled = resampled.dropna()

    return resampled


def _calculate_moving_averages(df: pd.DataFrame, periods: list = None) -> pd.DataFrame:
    """
    计算移动平均线

    Args:
        df: OHLCV数据，索引为日期
        periods: 需要计算的移动平均线周期列表，默认为[5, 20, 60, 200, 250]

    Returns:
        pd.DataFrame: 包含移动平均线的数据
    """
    if periods is None:
        periods = [5, 20, 60, 200, 250]

    df = df.copy()

    # 确保索引是DatetimeIndex
    if not isinstance(df.index, pd.DatetimeIndex):
        df.index = pd.to_datetime(df.index)

    # 计算每个周期的移动平均线
    for period in periods:
        df[f'ma{period}'] = df['close'].rolling(window=period).mean()

    return df

