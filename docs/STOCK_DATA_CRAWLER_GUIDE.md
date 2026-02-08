# 股票数据爬虫系统使用指南

## 概述

本系统支持 A股、港股、美股的日线数据爬取，已优化以下功能：

1. ✅ 自动保存股票名称到数据文件中
2. ✅ 支持全市场股票数据爬取（全部A股、港股、美股）
3. ✅ 提供持续运行的监控程序，自动更新数据
4. ✅ 智能增量更新，只下载缺失的数据

## 修改内容

### 1. 股票名称保存

数据文件现在包含 `stock_name` 列，保存股票的中文名称：

```python
# 数据文件列结构
Columns: ['open', 'high', 'low', 'close', 'volume', 'stock_name']
```

示例数据：
```
                open      high       low     close      volume stock_name
date
2024-01-02  6.207079  6.225803  6.178993  6.178993  22066700.0       浦发银行
```

### 2. 全市场支持

- **A股**: 支持全部A股、沪深300、中证500
- **港股**: 支持恒生指数成分股、全部港股
- **美股**: 支持标普500、纳斯达克100、主要美股

### 3. 新增持续监控程序

提供 `stock_monitor.py` 程序，支持定时自动更新数据。

## 使用方法

### 方法一：使用下载脚本（一次性下载）

#### 下载单只股票

```bash
# 下载A股单只股票
python scripts/download_stock_data.py --market A_SHARE --symbol 600000

# 下载港股单只股票
python scripts/download_stock_data.py --market HK_STOCK --symbol 00700.HK

# 下载美股单只股票
python scripts/download_stock_data.py --market US_STOCK --symbol AAPL
```

#### 批量下载（指定指数）

```bash
# 下载沪深300成分股
python scripts/download_stock_data.py --market A_SHARE --index hs300

# 下载中证500成分股
python scripts/download_stock_data.py --market A_SHARE --index zz500

# 下载全部A股
python scripts/download_stock_data.py --market A_SHARE --index all

# 下载恒生指数成分股
python scripts/download_stock_data.py --market HK_STOCK --index hsi

# 下载标普500成分股
python scripts/download_stock_data.py --market US_STOCK --index sp500
```

#### 下载所有市场

```bash
# 下载A股、港股、美股的默认指数成分股
python scripts/download_stock_data.py --all
```

#### 指定时间范围

```bash
# 指定时间范围下载
python scripts/download_stock_data.py --market A_SHARE --index hs300 --start-date 2020-01-01 --end-date 2024-12-31
```

### 方法二：使用持续监控程序（推荐）

#### 单次运行

```bash
# 下载所有市场的数据（单次运行）
python scripts/stock_monitor.py --once --all-markets

# 下载全部A股数据
python scripts/stock_monitor.py --once --market A_SHARE --index all

# 增量更新（只更新最新30天的数据）
python scripts/stock_monitor.py --once --all-markets --incremental
```

#### 持续运行（定时更新）

```bash
# 每6小时自动更新一次（使用增量更新）
python scripts/stock_monitor.py --interval 21600 --all-markets

# 自定义更新间隔（单位：秒）
python scripts/stock_monitor.py --interval 3600 --market A_SHARE --index all
```

#### 后台运行模式

```bash
# 使用 nohup 在后台运行
nohup python scripts/stock_monitor.py --interval 21600 --all-markets > logs/monitor.out 2>&1 &

# 或使用 screen/tmux
screen -S stock_monitor
python scripts/stock_monitor.py --interval 21600 --all-markets
# 按 Ctrl+A+D 分离会话
```

## 指数筛选器说明

### A股

- `hs300`: 沪深300成分股（默认）
- `zz500`: 中证500成分股
- `all`: 全部A股

### 港股

- `hsi`: 恒生指数成分股（默认）
- `all`: 全部港股

### 美股

- `sp500`: 标普500成分股（默认）
- `nasdaq100`: 纳斯达克100成分股
- `all`: 主要美股（标普500）

## 数据存储结构

```
data/unified/
├── a_stock/
│   └── daily/
│       ├── 600000.parquet  # 浦发银行
│       ├── 000001.parquet  # 平安银行
│       └── ...
├── hk_stock/
│   └── daily/
│       ├── 00700.HK.parquet  # 腾讯控股
│       └── ...
├── us_stock/
│   └── daily/
│       ├── AAPL.parquet  # 苹果
│       └── ...
└── meta/
    ├── a_stock_list.parquet  # A股列表
    ├── hk_stock_list.parquet  # 港股列表
    └── us_stock_list.parquet  # 美股列表
```

## 查看数据

### 使用 Python

```python
import pandas as pd
from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType

# 初始化数据管理器
dm = DataManager()

# 读取股票数据
df = dm.get_daily_data('600000', MarketType.A_SHARE)

# 查看数据和股票名称
print(df.head())
print(f"股票名称: {df['stock_name'].iloc[0]}")
```

### 使用命令行

```bash
# 快速查看数据文件
python3 -c "import pandas as pd; df = pd.read_parquet('data/unified/a_stock/daily/600000.parquet'); print(df.head())"
```

## 日志文件

- 下载日志: `data_download.log`
- 监控日志: `logs/stock_monitor.log`

## 常见问题

### Q1: 如何查看已下载的股票列表？

```python
from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType

dm = DataManager()
stocks = dm.get_stock_list(MarketType.A_SHARE)
print(f"共 {len(stocks)} 只股票")
for stock in stocks[:10]:
    print(f"{stock['code']} - {stock['name']}")
```

### Q2: 如何更新已有股票的数据？

使用 `--incremental` 参数进行增量更新：

```bash
python scripts/stock_monitor.py --once --all-markets --incremental
```

### Q3: 如何停止持续监控程序？

按 `Ctrl+C` 停止程序，或查找进程并终止：

```bash
ps aux | grep stock_monitor
kill <PID>
```

### Q4: 数据存储空间不足怎么办？

1. 只下载需要的指数成分股，而不是全市场
2. 使用增量更新模式
3. 定期清理旧数据

## 性能建议

1. **首次下载**: 建议在非高峰时段进行，可能需要较长时间
2. **增量更新**: 使用持续监控程序，设置合理的更新间隔（建议6小时）
3. **网络要求**: 稳定的网络连接，API调用有失败重试机制

## 依赖安装

```bash
pip install baostock  # A股数据源
pip install yfinance  # 港股和美股数据源
pip install pyarrow   # Parquet文件格式支持
```

## 技术支持

如有问题，请查看日志文件：
- `data_download.log`
- `logs/stock_monitor.log`
