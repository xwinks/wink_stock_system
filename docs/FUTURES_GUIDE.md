# 期货功能使用指南

## 概述

股票交易系统现已支持中国期货和美国期货的数据获取、存储和展示功能。

## 支持的期货市场

### 中国期货 (FUTURES_CN)
- **数据源**: AkShare
- **覆盖范围**: 82 个主力连续合约
- **包含类别**:
  - 商品期货：黄金(AU0)、铜(CU0)、螺纹钢(RB0)、原油(CL0)等
  - 股指期货：沪深300(IF0)、中证500(IC0)、上证50(IH0)等
- **交易所**: 上期所(SHFE)、大商所(DCE)、郑商所(CZCE)、中金所(CFFEX)

### 美国期货 (FUTURES_US)
- **数据源**: yFinance
- **覆盖范围**: 15 个主要期货合约
- **包含类别**:
  - 商品期货：WTI原油(CL=F)、黄金(GC=F)、白银(SI=F)、铜(HG=F)、玉米(ZC=F)、小麦(ZW=F)、大豆(ZS=F)、天然气(NG=F)
  - 股指期货：E-mini标普500(ES=F)、E-mini纳斯达克100(NQ=F)、E-mini道琼斯(YM=F)、E-mini罗素2000(RTY=F)
  - 国债期货：10年期国债(ZN=F)、5年期国债(ZF=F)、2年期国债(ZT=F)

## 数据结构

### 目录结构
```
data/unified/
├── cn_futures/
│   └── daily/
│       ├── AU0.parquet  (黄金主力连续)
│       ├── CU0.parquet  (铜主力连续)
│       └── ...
├── us_futures/
│   └── daily/
│       ├── CL=F.parquet  (WTI原油)
│       ├── GC=F.parquet  (黄金)
│       └── ...
└── meta/
    ├── cn_futures_list.parquet  (中国期货列表)
    └── us_futures_list.parquet  (美国期货列表)
```

### 数据格式

期货数据使用与股票相同的统一格式：
- **标准列**: date, open, high, low, close, volume
- **扩展列** (中国期货): hold (持仓量), settle (结算价)

## Python API 使用

### 1. 获取期货数据

```python
from stock_trading_system.data import UnifiedCrawler, DataManager, MarketType

# 中国期货
crawler = UnifiedCrawler(market=MarketType.FUTURES_CN)
df = crawler.fetch_daily_data('AU0', '2024-01-01', '2024-12-31')

# 美国期货
crawler = UnifiedCrawler(market=MarketType.FUTURES_US)
df = crawler.fetch_daily_data('CL=F', '2024-01-01', '2024-12-31')
```

### 2. 保存期货数据

```python
dm = DataManager()
dm.save_daily_data('AU0', df, MarketType.FUTURES_CN)
```

### 3. 读取期货数据

```python
dm = DataManager()
df = dm.get_daily_data('AU0', MarketType.FUTURES_CN)
```

### 4. 获取期货列表

```python
crawler = UnifiedCrawler(market=MarketType.FUTURES_CN)
futures_list = crawler.get_stock_list(index_filter='all')

# 或者从 DataManager
dm = DataManager()
futures_list = dm.get_stock_list(MarketType.FUTURES_CN)
```

## 命令行工具

### 下载期货数据

```bash
# 下载中国期货（所有主力合约）
python scripts/download_futures_data.py --market FUTURES_CN

# 下载美国期货（所有合约）
python scripts/download_futures_data.py --market FUTURES_US

# 下载所有期货
python scripts/download_futures_data.py --all

# 下载单个期货合约
python scripts/download_futures_data.py --market FUTURES_CN --symbol AU0

# 指定时间范围
python scripts/download_futures_data.py --market FUTURES_CN --start 2020-01-01 --end 2024-12-31

# 下载特定类别
python scripts/download_futures_data.py --market FUTURES_US --index commodity
```

## REST API

### 获取期货列表

```bash
# 中国期货
curl http://127.0.0.1:8000/api/data/stocks?market=cn_futures

# 美国期货
curl http://127.0.0.1:8000/api/data/stocks?market=us_futures
```

### 获取期货日线数据

```bash
# 中国期货
curl http://127.0.0.1:8000/api/data/daily/AU0?market=cn_futures

# 美国期货
curl http://127.0.0.1:8000/api/data/daily/CL=F?market=us_futures

# 指定日期范围
curl "http://127.0.0.1:8000/api/data/daily/AU0?market=cn_futures&start_date=2024-01-01&end_date=2024-12-31"
```

### 获取最新数据

```bash
# 中国期货
curl http://127.0.0.1:8000/api/data/latest/AU0?market=cn_futures

# 美国期货
curl http://127.0.0.1:8000/api/data/latest/CL=F?market=us_futures
```

## API 文档

启动服务器后访问：
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## 主要合约代码

### 中国期货
| 代码 | 名称 | 交易所 |
|------|------|--------|
| AU0 | 黄金主力连续 | SHFE |
| CU0 | 铜主力连续 | SHFE |
| RB0 | 螺纹钢主力连续 | SHFE |
| AG0 | 白银主力连续 | SHFE |
| AL0 | 铝主力连续 | SHFE |
| ZN0 | 锌主力连续 | SHFE |
| NI0 | 镍主力连续 | SHFE |
| SC0 | 原油主力连续 | INE |
| FU0 | 燃料油主力连续 | SHFE |
| RU0 | 橡胶主力连续 | SHFE |
| IF0 | 沪深300股指期货 | CFFEX |
| IH0 | 上证50股指期货 | CFFEX |
| IC0 | 中证500股指期货 | CFFEX |
| T0 | 10年期国债期货 | CFFEX |
| TF0 | 5年期国债期货 | CFFEX |

### 美国期货
| 代码 | 名称 | 类别 |
|------|------|------|
| CL=F | WTI原油 | 商品 |
| GC=F | 黄金 | 商品 |
| SI=F | 白银 | 商品 |
| HG=F | 铜 | 商品 |
| ZC=F | 玉米 | 商品 |
| ZW=F | 小麦 | 商品 |
| ZS=F | 大豆 | 商品 |
| NG=F | 天然气 | 商品 |
| ES=F | E-mini标普500 | 股指 |
| NQ=F | E-mini纳斯达克100 | 股指 |
| YM=F | E-mini道琼斯 | 股指 |
| RTY=F | E-mini罗素2000 | 股指 |
| ZN=F | 10年期国债 | 国债 |
| ZF=F | 5年期国债 | 国债 |
| ZT=F | 2年期国债 | 国债 |

## 注意事项

1. **数据频率**: 期货数据为日线级别
2. **合约连续**: 使用主力连续合约（代码带0或=F）
3. **数据更新**: 需要定期运行下载脚本更新数据
4. **持仓量和结算价**: 中国期货包含持仓量和结算价信息，美国期货不包含
5. **交易时间**: 注意不同市场的交易时间差异

## 测试

运行测试脚本验证功能：

```bash
# 测试 API 可用性
python scripts/test_futures_apis.py

# 测试爬虫功能
python scripts/test_futures_crawler.py

# 测试数据存储
python scripts/test_futures_storage.py

# 测试 API 接口
python scripts/test_futures_api.py
```

## 下一步

- [ ] 添加期货到 Web 前端界面
- [ ] 实现期货策略回测功能
- [ ] 添加期货特有指标（如持仓量分析）
- [ ] 支持期货合约切换（非主力合约）
- [ ] 添加实时行情推送

## 技术栈

- **数据源**: AkShare (中国期货), yFinance (美国期货)
- **存储**: Parquet 格式
- **API**: FastAPI
- **数据处理**: Pandas, PyArrow
