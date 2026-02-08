# 数据API (Data API) 模块

## 概述

`data_api.py` 提供了用于查询股票数据的RESTful API接口，支持获取股票列表、日线数据、最新数据等功能。

## 文件位置

```
stock_trading_system/api/data_api.py
```

## 依赖

- FastAPI
- stock_trading_system.data.data_manager
- stock_trading_system.data.unified_crawler

## 安装依赖

```bash
pip install fastapi 'uvicorn[standard]'
```

## API端点

### 1. 获取股票列表

**端点**: `GET /stocks`

**描述**: 获取指定市场的股票列表

**参数**:
- `market` (查询参数): 市场类型
  - `a_stock`: A股市场 (默认)
  - `hk_stock`: 港股市场
  - `us_stock`: 美股市场

**响应**:
- 200: 成功，返回股票列表
- 400: 无效的市场类型
- 500: 服务器内部错误

**示例**:
```bash
# 获取A股列表
curl http://localhost:8000/stocks?market=a_stock

# 获取港股列表
curl http://localhost:8000/stocks?market=hk_stock
```

**响应格式**:
```json
[
  {"code": "000001", "name": "平安银行"},
  {"code": "000002", "name": "万科A"}
]
```

---

### 2. 获取日线数据

**端点**: `GET /daily/{symbol}`

**描述**: 获取指定股票的日线数据

**路径参数**:
- `symbol`: 股票代码

**查询参数**:
- `market`: 市场类型 (a_stock, hk_stock, us_stock)
- `start_date`: 开始日期，格式 YYYY-MM-DD (可选)
- `end_date`: 结束日期，格式 YYYY-MM-DD (可选)

**响应**:
- 200: 成功，返回日线数据
- 400: 无效的市场类型
- 404: 数据未找到
- 500: 服务器内部错误

**示例**:
```bash
# 获取全部数据
curl http://localhost:8000/daily/000001?market=a_stock

# 获取指定日期范围
curl http://localhost:8000/daily/000001?market=a_stock&start_date=2024-01-01&end_date=2024-12-31
```

**响应格式**:
```json
[
  {
    "date": "2024-01-01T00:00:00.000000",
    "open": 10.0,
    "high": 10.5,
    "low": 9.5,
    "close": 10.3,
    "volume": 1000000
  },
  {
    "date": "2024-01-02T00:00:00.000000",
    "open": 10.1,
    "high": 10.6,
    "low": 9.6,
    "close": 10.4,
    "volume": 1100000
  }
]
```

---

### 3. 获取最新数据

**端点**: `GET /latest/{symbol}`

**描述**: 获取指定股票的最新数据

**路径参数**:
- `symbol`: 股票代码

**查询参数**:
- `market`: 市场类型 (a_stock, hk_stock, us_stock)

**响应**:
- 200: 成功，返回最新数据
- 400: 无效的市场类型
- 404: 数据未找到
- 500: 服务器内部错误

**示例**:
```bash
curl http://localhost:8000/latest/000001?market=a_stock
```

**响应格式**:
```json
[
  {
    "date": "2024-01-30T00:00:00.000000",
    "open": 12.9,
    "high": 13.4,
    "low": 12.4,
    "close": 13.2,
    "volume": 1390000
  }
]
```

---

### 4. 更新数据 (未实现)

**端点**: `POST /update`

**描述**: 更新数据（触发爬虫）

**状态**: 501 Not Implemented

**注意**: 此端点将在后续任务中实现爬虫集成

## 使用示例

### 1. 启动API服务器

```bash
# 使用uvicorn启动服务器
uvicorn stock_trading_system.api.data_api:app --reload

# 或者在代码中启动
import uvicorn
from stock_trading_system.api.data_api import router

app = FastAPI()
app.include_router(router)

uvicorn.run(app, host="0.0.0.0", port=8000)
```

### 2. 使用Python请求

```python
import requests

# 获取股票列表
response = requests.get("http://localhost:8000/stocks", params={"market": "a_stock"})
stocks = response.json()
print(f"Found {len(stocks)} stocks")

# 获取日线数据
response = requests.get(
    "http://localhost:8000/daily/000001",
    params={
        "market": "a_stock",
        "start_date": "2024-01-01",
        "end_date": "2024-01-31"
    }
)
data = response.json()
print(f"Found {len(data)} data points")

# 获取最新数据
response = requests.get(
    "http://localhost:8000/latest/000001",
    params={"market": "a_stock"}
)
latest = response.json()
print(f"Latest close: {latest[0]['close']}")
```

### 3. 使用TestClient测试

```python
from fastapi.testclient import TestClient
from stock_trading_system.api.data_api import router
from fastapi import FastAPI

app = FastAPI()
app.include_router(router)

client = TestClient(app)

# 测试获取股票列表
response = client.get("/stocks?market=a_stock")
assert response.status_code == 200
stocks = response.json()

# 测试获取日线数据
response = client.get("/daily/000001?market=a_stock")
assert response.status_code in [200, 404]
```

## 市场类型映射

API接受以下市场类型字符串（不区分大小写）:

| API参数 | MarketType枚举 | 描述 |
|---------|---------------|------|
| a_stock | A_SHARE       | A股市场 |
| hk_stock | HK_STOCK     | 港股市场 |
| us_stock | US_STOCK     | 美股市场 |

## 错误处理

### 1. 无效的市场类型

```json
{
  "detail": "Invalid market type: invalid. Supported types: a_stock, hk_stock, us_stock"
}
```

### 2. 数据未找到

```json
{
  "detail": "Data not found for symbol: 999999, market: a_stock"
}
```

### 3. 端点未实现

```json
{
  "detail": "Not implemented yet - crawler integration will be added in future tasks"
}
```

## 测试

运行单元测试:
```bash
pytest stock_trading_system/tests/test_data_api.py -v
```

运行集成测试:
```bash
pytest stock_trading_system/tests/test_data_api_integration.py -v
```

运行演示程序:
```bash
python -m stock_trading_system.examples.data_api_demo
```

## 架构说明

### 数据流

```
HTTP Request → FastAPI Router → Endpoint Function
                                    ↓
                            DataManager
                                    ↓
                            Parquet Files
```

### 组件交互

1. **FastAPI Router**: 接收HTTP请求
2. **Endpoint Functions**: 处理请求逻辑
3. **DataManager**: 执行数据操作
4. **MarketType**: 市场类型枚举

### 错误处理策略

1. **参数验证**: 在endpoint函数中验证参数
2. **异常捕获**: 捕获所有异常并转换为HTTPException
3. **错误响应**: 返回适当的HTTP状态码和错误信息

## 扩展计划

1. **实现更新端点**: 集成爬虫进行数据更新
2. **添加分钟线数据**: 支持分钟级别数据查询
3. **批量查询**: 支持一次查询多个股票
4. **数据聚合**: 添加周线、月线等聚合数据
5. **技术指标**: 返回带技术指标的数据
6. **分页支持**: 大数据集的分页查询
7. **缓存机制**: 添加Redis缓存提高性能
8. **认证授权**: 添加API密钥认证

## 相关文件

- `stock_trading_system/api/data_api.py`: API端点实现
- `stock_trading_system/data/data_manager.py`: 数据管理器
- `stock_trading_system/data/unified_crawler.py`: 数据爬虫
- `stock_trading_system/tests/test_data_api.py`: 单元测试
- `stock_trading_system/tests/test_data_api_integration.py`: 集成测试
- `stock_trading_system/examples/data_api_demo.py`: 演示程序

## 参考资料

- [FastAPI官方文档](https://fastapi.tiangolo.com/)
- [DataManager模块文档](../../data/data_manager.py)
- [UnifiedCrawler模块文档](../../data/unified_crawler.py)
