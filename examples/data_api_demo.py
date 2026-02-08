"""
数据API演示

展示如何使用data_api模块的各个端点。
"""

from fastapi import FastAPI
from stock_trading_system.api.data_api import router as data_router
from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType
import pandas as pd
from datetime import datetime
import uvicorn


def setup_demo_data():
    """设置演示数据"""
    print("Setting up demo data...")

    dm = DataManager()

    # 创建示例股票列表
    stock_list = [
        {'code': '000001', 'name': '平安银行'},
        {'code': '000002', 'name': '万科A'},
        {'code': '600000', 'name': '浦发银行'}
    ]

    # 保存股票列表
    dm.save_stock_list(stock_list, MarketType.A_SHARE)
    print(f"✓ Saved {len(stock_list)} stocks to list")

    # 创建示例日线数据
    dates = pd.date_range(start='2024-01-01', periods=30, freq='D')
    data = pd.DataFrame({
        'open': [10.0 + i * 0.1 for i in range(30)],
        'high': [10.5 + i * 0.1 for i in range(30)],
        'low': [9.5 + i * 0.1 for i in range(30)],
        'close': [10.3 + i * 0.1 for i in range(30)],
        'volume': [1000000 + i * 100000 for i in range(30)]
    }, index=dates)

    # 保存日线数据
    dm.save_daily_data('000001', data, MarketType.A_SHARE)
    print(f"✓ Saved {len(data)} daily data points for stock 000001")

    return dm


def demo_api_usage():
    """演示API使用"""
    print("\n" + "="*60)
    print("Data API Demo")
    print("="*60 + "\n")

    # 设置演示数据
    dm = setup_demo_data()

    # 创建FastAPI应用
    app = FastAPI(title="Stock Trading System Data API")
    app.include_router(data_router, prefix="/api")

    print("\nAPI Server Configuration:")
    print("  - Title: Stock Trading System Data API")
    print("  - Available Endpoints:")

    for route in data_router.routes:
        methods = ', '.join(list(route.methods))
        print(f"    {methods:8} {route.path}")

    print("\n" + "-"*60)
    print("API Endpoints Details:")
    print("-"*60)

    print("""
1. GET /stocks
   Description: 获取股票列表
   Parameters:
     - market: 市场类型 (a_stock, hk_stock, us_stock)
   Example:
     GET /api/stocks?market=a_stock

2. GET /daily/{symbol}
   Description: 获取日线数据
   Parameters:
     - symbol: 股票代码 (路径参数)
     - market: 市场类型 (查询参数)
     - start_date: 开始日期 YYYY-MM-DD (可选)
     - end_date: 结束日期 YYYY-MM-DD (可选)
   Example:
     GET /api/daily/000001?market=a_stock&start_date=2024-01-01&end_date=2024-01-31

3. GET /latest/{symbol}
   Description: 获取最新数据
   Parameters:
     - symbol: 股票代码 (路径参数)
     - market: 市场类型 (查询参数)
   Example:
     GET /api/latest/000001?market=a_stock

4. POST /update
   Description: 更新数据 (触发爬虫) - 尚未实现
   Status: Returns 501 (Not Implemented)
   Note: 将在后续任务中实现爬虫集成
    """)

    print("-"*60)
    print("Demo Data Queries:")
    print("-"*60)

    # 直接使用DataManager演示功能
    print("\n1. 获取股票列表:")
    stocks = dm.get_stock_list(MarketType.A_SHARE)
    print(f"   Found {len(stocks)} stocks")
    if stocks:
        print(f"   First stock: {stocks[0]}")

    print("\n2. 获取日线数据:")
    daily_data = dm.get_daily_data('000001', MarketType.A_SHARE)
    print(f"   Found {len(daily_data)} data points")
    if not daily_data.empty:
        print(f"   Date range: {daily_data.index.min()} to {daily_data.index.max()}")
        print(f"   Latest close: {daily_data['close'].iloc[-1]:.2f}")

    print("\n3. 获取最新数据:")
    latest_data = dm.get_latest_data('000001', MarketType.A_SHARE)
    print(f"   Found {len(latest_data)} records")
    if not latest_data.empty:
        print(f"   Date: {latest_data.index[0].strftime('%Y-%m-%d')}")
        print(f"   Close: {latest_data['close'].iloc[0]:.2f}")

    print("\n" + "="*60)
    print("To start the API server, run:")
    print("  uvicorn stock_trading_system.api.data_api:app --reload")
    print("="*60 + "\n")


if __name__ == '__main__':
    demo_api_usage()
