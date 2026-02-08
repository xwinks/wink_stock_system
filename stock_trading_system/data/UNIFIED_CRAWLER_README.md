# 统一股票数据爬虫系统

## 概述

`UnifiedCrawler` 是一个统一的股票数据获取接口，支持A股、港股和美股的日线数据获取。该系统设计目标是提供一个简单、一致的API来获取不同市场的股票数据，返回标准化的pandas DataFrame格式，便于与现有的交易系统集成。

## 特性

- **多市场支持**：支持A股、港股、美股三个市场
- **统一接口**：所有市场使用相同的API调用方式
- **标准化格式**：返回统一的数据格式（日期、开盘、最高、最低、收盘、成交量）
- **错误处理**：完善的错误处理和重试机制
- **灵活配置**：可自定义重试次数、延迟时间等参数
- **批量获取**：支持批量获取多只股票数据
- **代码验证**：自动验证股票代码格式，标准化港股代码
- **日期灵活**：支持多种日期格式和相对日期

## 安装依赖

```bash
# A股数据需要AKShare
pip install akshare

# 港股和美股数据需要yfinance
pip install yfinance

# 或者同时安装
pip install akshare yfinance pandas numpy
```

## 快速开始

### 基本用法

```python
from stock_trading_system.data import UnifiedCrawler, MarketType

# A股
crawler = UnifiedCrawler(market=MarketType.A_SHARE)
df = crawler.fetch_daily_data('000001', start_date='2024-01-01')

# 港股
crawler = UnifiedCrawler(market=MarketType.HK_STOCK)
df = crawler.fetch_daily_data('00700', start_date='2024-01-01')

# 美股
crawler = UnifiedCrawler(market=MarketType.US_STOCK)
df = crawler.fetch_daily_data('AAPL', start_date='2024-01-01')
```

### 使用便捷函数

```python
from stock_trading_system.data import fetch_stock_data

# 直接获取数据
df = fetch_stock_data('000001', market='A_SHARE', start_date='2024-01-01')
```

## 详细使用说明

### 1. A股数据获取

#### 股票代码格式
- 6位数字代码，例如：`000001`（平安银行）、`600000`（浦发银行）、`300001`（特锐德）

#### 支持的复权类型
- `'qfq'`：前复权（默认）
- `'hfq'`：后复权
- `''`：不复权

#### 示例

```python
from stock_trading_system.data import UnifiedCrawler, MarketType

crawler = UnifiedCrawler(market=MarketType.A_SHARE)

# 获取前复权数据
df = crawler.fetch_daily_data(
    symbol='000001',
    start_date='2024-01-01',
    end_date='2024-12-31',
    adjust='qfq'
)

print(df.head())
```

### 2. 港股数据获取

#### 股票代码格式
支持多种格式，系统会自动标准化：
- `00700` → `00700.HK`
- `700` → `00700.HK`
- `0700.HK` → `0700.HK`（保持不变）

#### 示例

```python
from stock_trading_system.data import UnifiedCrawler, MarketType

crawler = UnifiedCrawler(market=MarketType.HK_STOCK)

# 获取腾讯控股数据
df = crawler.fetch_daily_data(
    symbol='00700',  # 或使用 '700', '700.HK'
    start_date='2024-01-01',
    end_date='2024-12-31'
)

print(df.head())
```

### 3. 美股数据获取

#### 股票代码格式
标准的股票交易代码，例如：`AAPL`、`TSLA`、`MSFT`

#### 示例

```python
from stock_trading_system.data import UnifiedCrawler, MarketType

crawler = UnifiedCrawler(market=MarketType.US_STOCK)

# 获取苹果公司数据
df = crawler.fetch_daily_data(
    symbol='AAPL',
    start_date='2024-01-01',
    end_date='2024-12-31'
)

print(df.head())
```

### 4. 日期格式

系统支持多种日期格式：

```python
from datetime import datetime, timedelta
from stock_trading_system.data import UnifiedCrawler, MarketType

crawler = UnifiedCrawler(market=MarketType.A_SHARE)

# 方式1: 字符串日期 (YYYY-MM-DD)
df1 = crawler.fetch_daily_data(
    symbol='000001',
    start_date='2024-01-01',
    end_date='2024-12-31'
)

# 方式2: datetime对象
df2 = crawler.fetch_daily_data(
    symbol='000001',
    start_date=datetime(2024, 1, 1),
    end_date=datetime(2024, 12, 31)
)

# 方式3: 相对日期
end_date = datetime.now()
start_date = end_date - timedelta(days=90)
df3 = crawler.fetch_daily_data(
    symbol='000001',
    start_date=start_date,
    end_date=end_date
)

# 方式4: 使用默认日期（最近5年）
df4 = crawler.fetch_daily_data(symbol='000001')
```

### 5. 批量获取

```python
from stock_trading_system.data import UnifiedCrawler, MarketType

crawler = UnifiedCrawler(
    market=MarketType.A_SHARE,
    max_retries=2,
    retry_delay=0.5
)

# 批量获取多只股票
symbols = ['000001', '000002', '600000', '600036']
results = crawler.batch_fetch(
    symbols=symbols,
    start_date='2024-01-01',
    end_date='2024-01-31',
    show_progress=True
)

# 查看结果
for symbol, df in results.items():
    if df is not None:
        print(f"{symbol}: {len(df)} 条记录")
    else:
        print(f"{symbol}: 获取失败")
```

### 6. 自定义配置

```python
from stock_trading_system.data import UnifiedCrawler, MarketType

# 创建自定义配置的爬虫
crawler = UnifiedCrawler(
    market=MarketType.A_SHARE,
    max_retries=5,        # 最大重试次数
    retry_delay=2.0,      # 重试基础延迟（秒）
    timeout=60            # 请求超时时间（秒）
)

df = crawler.fetch_daily_data('000001', start_date='2024-01-01')
```

## 返回数据格式

所有市场返回统一的数据格式：

```python
# DataFrame结构：
#                open   high    low  close     volume
# date
# 2024-01-01  10.50  10.80  10.40  10.75   1000000
# 2024-01-02  10.70  11.00  10.60  10.95   1200000
# ...

# 列说明：
# - date: 日期（DatetimeIndex）
# - open: 开盘价
# - high: 最高价
# - low: 最低价
# - close: 收盘价
# - volume: 成交量
```

## 与现有系统集成

`UnifiedCrawler` 返回的数据格式与现有的 `DataLoader` 完全兼容：

```python
from stock_trading_system.data import UnifiedCrawler, DataLoader, MarketType
import tempfile

# 获取数据
crawler = UnifiedCrawler(market=MarketType.A_SHARE)
df = crawler.fetch_daily_data('000001', start_date='2024-01-01')

# 保存到文件
temp_file = tempfile.mktemp(suffix='.csv')
df.to_csv(temp_file)

# 使用DataLoader加载并添加技术指标
loader = DataLoader(
    file_path=temp_file,
    date_column='date',
    indicators=[
        ('sma', {'window': 20}),
        ('ema', {'window': 12}),
        ('macd', {'fast': 12, 'slow': 26, 'signal': 9})
    ]
)

df_with_indicators = loader.load()
print(df_with_indicators.head())
```

## 错误处理

系统包含完善的错误处理机制：

```python
from stock_trading_system.data import UnifiedCrawler, MarketType

crawler = UnifiedCrawler(
    market=MarketType.A_SHARE,
    max_retries=3,
    retry_delay=1.0
)

# 无效的股票代码会返回None
df = crawler.fetch_daily_data('999999')
if df is None:
    print("获取数据失败")

# 网络错误会自动重试
# 无效的参数会抛出ValueError
try:
    df = crawler.fetch_daily_data('000001', start_date='invalid-date')
except ValueError as e:
    print(f"参数错误: {e}")
```

## API 参考

### UnifiedCrawler 类

#### 构造函数

```python
UnifiedCrawler(
    market: MarketType,
    max_retries: int = 3,
    retry_delay: float = 1.0,
    timeout: int = 30
)
```

**参数：**
- `market`: 市场类型（A_SHARE、HK_STOCK、US_STOCK）
- `max_retries`: 失败重试次数（默认3）
- `retry_delay`: 重试基础延迟，单位秒（默认1.0）
- `timeout`: 请求超时时间，单位秒（默认30）

#### 主要方法

**fetch_daily_data()**

```python
fetch_daily_data(
    symbol: str,
    start_date: Optional[Union[str, datetime]] = None,
    end_date: Optional[Union[str, datetime]] = None,
    adjust: str = 'qfq'
) -> Optional[pd.DataFrame]
```

**参数：**
- `symbol`: 股票代码
- `start_date`: 开始日期（可选）
- `end_date`: 结束日期（可选）
- `adjust`: 复权类型，仅A股有效（默认'qfq'）

**返回：**
- 成功：pandas DataFrame
- 失败：None

**batch_fetch()**

```python
batch_fetch(
    symbols: List[str],
    start_date: Optional[Union[str, datetime]] = None,
    end_date: Optional[Union[str, datetime]] = None,
    show_progress: bool = True
) -> Dict[str, Optional[pd.DataFrame]]
```

**返回：**
字典，键为股票代码，值为对应的数据（或None）

### 便捷函数

**fetch_stock_data()**

```python
fetch_stock_data(
    symbol: str,
    market: str = "A_SHARE",
    start_date: Optional[Union[str, datetime]] = None,
    end_date: Optional[Union[str, datetime]] = None,
    **kwargs
) -> Optional[pd.DataFrame]
```

## 测试

运行测试验证安装：

```bash
# 运行基本测试
python test_unified_crawler_simple.py

# 运行完整测试（需要pytest）
pytest stock_trading_system/tests/test_unified_crawler.py

# 运行示例
python stock_trading_system/examples/unified_crawler_example.py
```

## 注意事项

1. **网络依赖**：所有数据获取都需要网络连接
2. **API限制**：频繁请求可能被限制，建议添加适当延时
3. **数据延迟**：免费数据源可能有15-20分钟延迟
4. **依赖库**：
   - A股需要 `akshare`
   - 港股/美股需要 `yfinance`
5. **市场时间**：注意各市场的交易时间差异
6. **代码格式**：
   - A股必须是6位数字
   - 港股会自动标准化
   - 美股使用标准代码

## 故障排除

### 问题：ImportError: AKShare库未安装

**解决方案：**
```bash
pip install akshare
```

### 问题：ImportError: yfinance库未安装

**解决方案：**
```bash
pip install yfinance
```

### 问题：获取数据失败，返回None

**可能原因：**
1. 股票代码不存在或格式错误
2. 网络连接问题
3. API限制或服务暂时不可用
4. 日期范围内没有交易数据

**解决方案：**
1. 检查股票代码格式
2. 增加重试次数和延迟
3. 尝试不同的日期范围
4. 检查网络连接

### 问题：数据为空或异常

**可能原因：**
1. 选择的股票在该日期范围未上市
2. 选择了未来日期
3. 选择了停牌期间的股票

## 性能优化建议

1. **批量获取**：使用 `batch_fetch()` 一次性获取多只股票
2. **合理重试**：根据网络情况调整 `max_retries` 和 `retry_delay`
3. **缓存数据**：获取后保存到本地，避免重复请求
4. **异步请求**：对于大量数据，考虑使用异步IO

## 示例代码

完整的使用示例请参考：
- `stock_trading_system/examples/unified_crawler_example.py`
- `test_unified_crawler_simple.py`

## 更新日志

### Version 1.0.0 (2025-01-24)
- 初始版本
- 支持A股、港股、美股数据获取
- 统一的数据格式和接口
- 完善的错误处理和重试机制
- 批量获取功能

## 许可证

本项目遵循主项目的许可证。

## 联系方式

如有问题或建议，请通过项目Issue反馈。
