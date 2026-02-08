# 数据结构说明

本文档说明股票交易系统的数据目录结构和推荐的数据获取方式。

## 目录结构

```
data/
└── unified/
    ├── a_stock/
    │   ├── daily/
    │   │   ├── 000001.parquet    # 平安银行
    │   │   ├── 000002.parquet    # 万科A
    │   │   └── ...
    │   └── minute/
    │       └── {symbol}_{YYYYMM}.parquet  # 分钟线数据（按月分片）
    ├── hk_stock/
    │   ├── daily/
    │   │   ├── 00700.parquet    # 腾讯控股
    │   │   └── ...
    │   └── minute/
    ├── us_stock/
    │   ├── daily/
    │   │   ├── AAPL.parquet     # 苹果
    │   │   └── ...
    │   └── minute/
    └── meta/
        ├── a_stock_list.parquet   # A股列表
        ├── hk_stock_list.parquet  # 港股列表
        └── us_stock_list.parquet  # 美股列表
```

## 设计原则

1. **统一结构**：所有市场使用相同的目录层次
   - `{market}/` - 市场目录
   - `daily/` - 日线数据
   - `minute/` - 分钟线数据
   - `meta/` - 元数据（股票列表等）

2. **标准格式**：所有数据使用 Parquet 格式
   - 高效的列式存储
   - 保留数据类型
   - 快速读写

3. **市场代码**：
   - `a_stock` - A股市场
   - `hk_stock` - 港股市场
   - `us_stock` - 美股市场

## 数据格式

### 日线数据格式

所有市场的日线数据都包含以下列：

| 列名 | 类型 | 说明 |
|------|------|------|
| date | datetime64 | 日期（索引） |
| open | float64 | 开盘价 |
| high | float64 | 最高价 |
| low | float64 | 最低价 |
| close | float64 | 收盘价 |
| volume | float64 | 成交量 |
| amount | float64 | 成交额（可选） |

### 股票代码格式

| 市场 | 代码格式 | 示例 |
|------|----------|------|
| A股 | 6位数字 | 000001（平安银行） |
| 港股 | 5位数字 | 00700（腾讯控股） |
| 美股 | 交易代码 | AAPL（苹果） |

## 数据获取

### 使用统一下载脚本（推荐）

```bash
# A股（默认沪深300）
python scripts/download_stock_data.py --market A_SHARE

# 港股（恒生指数）
python scripts/download_stock_data.py --market HK_STOCK --index hsi

# 美股（标普500）
python scripts/download_stock_data.py --market US_STOCK --index sp500

# 所有市场
python scripts/download_stock_data.py --all

# 指定时间范围
python scripts/download_stock_data.py --market A_SHARE --start 2020-01-01 --end 2024-12-31

# 单只股票
python scripts/download_stock_data.py --market A_SHARE --symbol 000001
```

### 指数筛选器

**A股：**
- `hs300` - 沪深300成分股（默认）
- `zz500` - 中证500成分股
- `all` - 全部A股

**港股：**
- `hsi` - 恒生指数成分股（默认）
- `all` - 全部港股

**美股：**
- `sp500` - 标普500成分股（默认）
- `nasdaq100` - 纳斯达克100成分股
- `all` - 主要美股

### 在代码中使用

```python
from stock_trading_system.data import DataManager, UnifiedCrawler, MarketType

# 方法1：使用UnifiedCrawler下载
crawler = UnifiedCrawler(market=MarketType.A_SHARE)
df = crawler.fetch_daily_data('000001', '2024-01-01', '2024-12-31')

# 方法2：使用DataManager保存和读取
dm = DataManager()

# 保存数据
dm.save_daily_data('000001', df, MarketType.A_SHARE)

# 读取数据
df = dm.get_daily_data('000001', MarketType.A_SHARE)

# 检查数据是否存在
exists = dm.exists('000001', MarketType.A_SHARE)

# 获取日期范围
date_range = dm.get_date_range('000001', MarketType.A_SHARE)
```

## 数据迁移

如果你有旧目录结构的数据（`data/baostock/`, `data/hk_stock/`, `data/us_stock/`），可以使用迁移脚本：

```bash
# 干运行（检查）
python scripts/migrate_to_unified.py --dry-run

# 执行迁移
python scripts/migrate_to_unified.py

# 迁移并删除旧文件
python scripts/migrate_to_unified.py --cleanup
```

## 数据管理

### DataManager API

```python
from stock_trading_system.data import DataManager, MarketType

dm = DataManager()

# 读取日线数据
df = dm.get_daily_data('000001', MarketType.A_SHARE)

# 读取指定日期范围
df = dm.get_daily_data(
    '000001',
    MarketType.A_SHARE,
    start_date='2024-01-01',
    end_date='2024-12-31'
)

# 获取最新N条数据
df = dm.get_latest_data('000001', MarketType.A_SHARE, n=10)

# 保存数据
dm.save_daily_data('000001', df, MarketType.A_SHARE)

# 追加数据
dm.save_daily_data('000001', new_df, MarketType.A_SHARE, mode='append')

# 检查文件是否存在
exists = dm.exists('000001', MarketType.A_SHARE)

# 删除数据
dm.delete_data('000001', MarketType.A_SHARE)

# 获取股票列表
stocks = dm.get_stock_list(MarketType.A_SHARE)

# 清除缓存
dm.clear_cache()
```

## 文件路径

DataManager会自动处理文件路径，但你也可以了解路径规则：

```python
# A股日线数据
data/unified/a_stock/daily/000001.parquet

# 港股日线数据
data/unified/hk_stock/daily/00700.parquet

# 美股日线数据
data/unified/us_stock/daily/AAPL.parquet
```

## 最佳实践

1. **使用统一脚本下载**：优先使用 `download_stock_data.py`
2. **使用DataManager管理数据**：提供缓存、验证、错误处理
3. **使用Parquet格式**：高效的列式存储，保留数据类型
4. **定期备份数据**：重要的历史数据应定期备份
5. **检查数据完整性**：使用DataManager的验证功能

## 故障排查

### 数据无法读取

```python
# 检查文件是否存在
from stock_trading_system.data import DataManager, MarketType

dm = DataManager()
if dm.exists('000001', MarketType.A_SHARE):
    print("数据文件存在")
else:
    print("数据文件不存在")
```

### 数据格式错误

```python
# DataManager会自动验证数据格式
# 如果验证失败，会记录警告日志

import logging
logging.basicConfig(level=logging.DEBUG)

dm = DataManager()
df = dm.get_daily_data('000001', MarketType.A_SHARE)
```

### 查看缓存信息

```python
dm = DataManager()
info = dm.get_cache_info()
print(info)
# 输出: {'cached_files': 10, 'cache_enabled': True}
```

## 相关文档

- [README.md](README.md) - 项目总览
- [examples/data_api_demo.py](examples/data_api_demo.py) - 数据API示例
- [examples/unified_crawler_example.py](examples/unified_crawler_example.py) - 爬虫使用示例

## 迁移旧项目

如果你之前使用的是旧版本的项目结构：

1. 运行数据迁移脚本
2. 更新代码中的导入路径
3. 使用新的UnifiedCrawler替代旧的爬虫
4. 测试所有功能

迁移完成后，旧的目录可以安全删除。
