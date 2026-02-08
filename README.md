# Stock Trading System

A comprehensive stock trading system with data crawling, backtesting, and web-based visualization.

## Features

- **Multi-Market Support**: A-Share (China), HK-Stock, US-Stock
- **Data Crawling**: Automated stock data download with batch mode
- **Unified Data Structure**: Consistent data organization across all markets
- **Parquet Storage**: Efficient data storage using Parquet format
- **Backtesting**: Strategy backtesting with performance analysis
- **Web Dashboard**: Interactive charts using TradingView Lightweight Charts
- **REST API**: FastAPI-based API for data access
- **Notes Management**: Markdown-based stock notes and global notes with auto-save
- **Trading Records**: Track buy/sell transactions with automatic amount calculation
- **Position Management**: Manage portfolio positions with profit/loss tracking

## Installation

```bash
# Install dependencies
uv sync

# Activate virtual environment
source .venv/bin/activate  # On Linux/Mac
# or
.venv\Scripts\activate  # On Windows
```

## Quick Start

### 1. Download Stock Data

Use the unified download script to fetch stock data:

```bash
# A-Share (CSI 300)
python scripts/download_stock_data.py --market A_SHARE

# HK Stocks (Hang Seng Index)
python scripts/download_stock_data.py --market HK_STOCK --index hsi

# US Stocks (S&P 500)
python scripts/download_stock_data.py --market US_STOCK --index sp500

# All markets
python scripts/download_stock_data.py --all

# Single stock with date range
python scripts/download_stock_data.py --market A_SHARE --symbol 000001 --start 2020-01-01 --end 2024-12-31
```

### 2. Start the API Server

```bash
uv run uvicorn stock_trading_system.api.server:app --reload --host 127.0.0.1 --port 8000
```

Access the dashboard at: http://127.0.0.1:8000/dashboard

## Data Structure

The system uses a unified data structure for all markets:

```
data/
└── unified/
    ├── a_stock/
    │   └── daily/
    │       ├── 000001.parquet
    │       └── ...
    ├── hk_stock/
    │   └── daily/
    │       ├── 00700.parquet
    │       └── ...
    ├── us_stock/
    │   └── daily/
    │       ├── AAPL.parquet
    │       └── ...
    └── meta/
        └── *_stock_list.parquet
```

For detailed documentation, see [DATA_STRUCTURE.md](DATA_STRUCTURE.md)

## Usage Examples

### Using DataManager in Python

```python
from stock_trading_system.data import DataManager, UnifiedCrawler, MarketType

# Download data
crawler = UnifiedCrawler(market=MarketType.A_SHARE)
df = crawler.fetch_daily_data('000001', '2024-01-01', '2024-12-31')

# Save and load data
dm = DataManager()
dm.save_daily_data('000001', df, MarketType.A_SHARE)
df = dm.get_daily_data('000001', MarketType.A_SHARE)

# Check if data exists
if dm.exists('000001', MarketType.A_SHARE):
    print("Data available")
```

### Using the API

```bash
# Get stock data
curl http://127.0.0.1:8000/api/data/A_SHARE/000001

# Get stock list
curl http://127.0.0.1:8000/api/stocks/A_SHARE

# Notes API
curl http://127.0.0.1:8000/api/notes/stocks/a_stock/000001
curl -X POST http://127.0.0.1:8000/api/notes/stocks/a_stock/000001 \
  -H "Content-Type: application/json" \
  -d '{"content": "# 分析笔记\n\n看好此股票"}'

# Trading API
curl http://127.0.0.1:8000/api/trading/transactions/a_stock/000001
curl -X POST http://127.0.0.1:8000/api/trading/transactions \
  -H "Content-Type: application/json" \
  -d '{"symbol":"000001","market":"a_stock","type":"buy","price":10.5,"quantity":1000}'

# Positions API
curl http://127.0.0.1:8000/api/trading/positions
curl -X POST http://127.0.0.1:8000/api/trading/positions \
  -H "Content-Type: application/json" \
  -d '{"symbol":"000001","market":"a_stock","quantity":1000,"avg_cost":10.5}'
```

## Migration from Old Structure

If you have data in the old directory structure (`data/baostock/`, `data/hk_stock/`, `data/us_stock/`), use the migration script:

```bash
# Dry run (check what will be done)
python scripts/migrate_to_unified.py --dry-run

# Perform migration
python scripts/migrate_to_unified.py

# Migrate and delete old files
python scripts/migrate_to_unified.py --cleanup
```

## API Documentation

Interactive API documentation available at:
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

### New Features in Web Interface

#### Stock Viewer with Notes Sidebar (http://127.0.0.1:8000/stock-viewer)

The stock viewer now includes a powerful sidebar with three main features:

1. **Notes Tab**:
   - Per-stock Markdown notes with edit/preview modes
   - Global notes for overall trading strategy
   - Auto-save with 1-second debounce
   - Real-time Markdown rendering using marked.js

2. **Transactions Tab**:
   - Add buy/sell transaction records
   - Automatic amount calculation (price × quantity)
   - View transaction history
   - Delete transactions

3. **Positions Tab**:
   - Track portfolio positions
   - View quantity, average cost, and current price
   - Automatic profit/loss calculation
   - Add, update, or delete positions

**Features**:
- Quick selection buttons now show stock names (e.g., "000001 平安银行")
- Auto-load notes and transactions when switching stocks
- Collapsible sidebar for more screen space
- Toast notifications for user feedback
- Responsive design matching existing UI style

#### Data Storage

```
data/
├── notes/
│   ├── stocks/
│   │   ├── a_stock_000001.md
│   │   ├── hk_stock_00700.md
│   │   └── us_stock_AAPL.md
│   └── global/
│       └── global_notes.md
└── trading/
    ├── transactions/
    │   └── transactions.parquet
    └── positions/
        └── positions.parquet
```

## Index Filters

### A-Share
- `hs300` - CSI 300 (default)
- `zz500` - CSI 500
- `all` - All A-shares

### HK Stocks
- `hsi` - Hang Seng Index constituents (default)
- `all` - All HK stocks

### US Stocks
- `sp500` - S&P 500 (default)
- `nasdaq100` - NASDAQ 100
- `all` - Major US stocks

## Technology Stack

- **Backend**: FastAPI, Python 3.10+
- **Data**: Pandas, PyArrow
- **Data Sources**: AKShare (A-Share), yFinance (HK/US)
- **Frontend**: Alpine.js, TradingView Lightweight Charts, Marked.js
- **Storage**: Parquet format for trading data, Markdown files for notes
- **Testing**: Pytest with comprehensive test coverage

## Project Structure

```
stock_trading_system/
├── stock_trading_system/
│   ├── api/              # FastAPI web API
│   ├── data/             # Data management modules
│   │   ├── unified_crawler.py    # Unified data crawler
│   │   ├── data_manager.py        # Data manager
│   │   └── baostock_crawler.py    # Legacy A-share crawler
│   ├── core/             # Trading engine
│   ├── strategies/       # Trading strategies
│   └── indicators/       # Technical indicators
├── scripts/              # Utility scripts
│   ├── download_stock_data.py     # Unified download script
│   └── migrate_to_unified.py      # Data migration script
├── examples/             # Usage examples
├── data/                 # Data storage
│   └── unified/          # Unified data structure
└── tests/                # Test files
```

## Testing

Run the test suite:

```bash
# Run all tests
uv run pytest tests/

# Run specific test files
uv run pytest tests/test_notes_api.py -v
uv run pytest tests/test_trading_api.py -v

# Run with coverage
uv run pytest tests/ --cov=stock_trading_system --cov-report=html
```

Test coverage includes:
- 20 tests for Notes API (read/write markdown files)
- 35 tests for Trading API (transactions and positions CRUD)
- Integration tests for full workflows
- Error handling and edge cases

## Documentation

- [DATA_STRUCTURE.md](DATA_STRUCTURE.md) - Data structure and management
- [QUICKSTART.md](QUICKSTART.md) - Quick start guide

## License

MIT License
