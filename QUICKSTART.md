# 股票回测系统 - 快速开始指南

## 🚀 快速启动

### 方法1：运行快速启动脚本（推荐）

```bash
cd stock_trading_system
python3 run_backtest.py
```

这将运行一个基础的回测示例，使用模拟数据展示系统的完整功能。

### 方法2：运行特定策略

```bash
# 使用MA策略
python3 run_backtest.py --strategy ma

# 使用MACD策略
python3 run_backtest.py --strategy macd
```

### 方法3：运行参数优化

```bash
python3 run_backtest.py --optimize
```

这将使用网格搜索找到最优的MA策略参数组合。

## 📁 项目结构

```
stock_trading_system/
├── core/              # 核心模块（引擎、投资组合、订单执行）
├── strategies/        # 交易策略（MA、MACD）
├── indicators/        # 技术指标计算
├── data/             # 数据加载模块
├── analysis/         # 性能分析和参数优化
├── utils/            # 工具函数
├── examples/         # 使用示例
├── tests/            # 测试用例
└── run_backtest.py   # 快速启动脚本
```

## 💡 基本使用

### 1. 使用自己的数据

准备CSV格式数据文件，包含以下列：
- `date`: 日期
- `open`: 开盘价
- `high`: 最高价
- `low`: 最低价
- `close`: 收盘价
- `volume`: 成交量

示例：
```python
from stock_trading_system import BacktestEngine, MAStrategy
from stock_trading_system.data.loader import DataLoader

# 加载数据
loader = DataLoader('data/000001.csv')
data = loader.load()

# 创建策略
strategy = MAStrategy({'short_window': 5, 'long_window': 20})

# 运行回测
engine = BacktestEngine(strategy)
results = engine.run(data)

# 查看结果
print(f"总收益率: {results['final_value'] / results['initial_cash'] - 1:.2%}")
print(f"夏普比率: {results['sharpe_ratio']:.2f}")
print(f"最大回撤: {results['max_drawdown']:.2%}")
```

### 2. 参数优化

```python
from stock_trading_system import Optimizer, MAStrategy

# 定义参数网格
param_grid = {
    'short_window': [5, 10, 15],
    'long_window': [20, 30, 40]
}

# 创建优化器
optimizer = Optimizer(
    strategy_class=MAStrategy,
    data=data,
    initial_cash=100000
)

# 运行优化
results = optimizer.grid_search(param_grid, metric='sharpe_ratio')

# 查看最优参数
best_params = results.iloc[0]['params']
print(f"最优参数: {best_params}")
```

### 3. 批量回测

```python
# 测试多只股票
stock_list = ['000001', '000002', '600000']
for stock_code in stock_list:
    data = DataLoader(f'data/{stock_code}.csv').load()
    results = BacktestEngine(MAStrategy()).run(data)
    print(f"{stock_code}: {results['final_value'] / results['initial_cash'] - 1:.2%}")
```

## 🎯 内置策略

### 1. MA策略（双均线交叉）

```python
from stock_trading_system import MAStrategy

strategy = MAStrategy({
    'short_window': 5,    # 短期均线
    'long_window': 20,    # 长期均线
    'ma_type': 'sma'      # 均线类型：'sma' 或 'ema'
})
```

### 2. MACD策略

```python
from stock_trading_system import MACDStrategy

strategy = MACDStrategy({
    'fast': 12,      # 快线周期
    'slow': 26,      # 慢线周期
    'signal': 9      # 信号线周期
})
```

## 📊 查看更多示例

`examples/`目录包含更详细的使用示例：

- `basic_backtest.py` - 基础回测
- `ma_strategy_example.py` - MA策略详解
- `macd_strategy_example.py` - MACD策略详解
- `optimization_example.py` - 参数优化详解
- `batch_backtest.py` - 批量回测

## 🧪 运行测试

```bash
# 运行所有测试
pytest stock_trading_system/tests/

# 运行特定测试
pytest stock_trading_system/tests/test_ma_strategy.py -v

# 查看测试覆盖率
pytest stock_trading_system/tests/ --cov=stock_trading_system --cov-report=html
```

## 📚 完整文档

详细文档请查看：
- `docs/TRADING_SYSTEM_README.md` - 系统总览
- `docs/architecture.md` - 架构设计
- `docs/strategy_guide.md` - 策略开发指南
- `docs/api_reference.md` - API参考

## ❓ 常见问题

**Q: 如何添加自己的策略？**

A: 继承`BaseStrategy`类并实现`generate_signals`方法：

```python
from stock_trading_system import BaseStrategy
import pandas as pd

class MyStrategy(BaseStrategy):
    def __init__(self, params=None):
        default_params = {'period': 20}
        params = {**default_params, **(params or {})}
        super().__init__(params)

    def generate_signals(self, data):
        signals = data.copy()
        signals['signal'] = 0  # 默认无信号

        # 实现你的策略逻辑
        # signals['signal'] = ...  # 1=买入, -1=卖出, 0=持有

        return signals
```

**Q: 如何使用真实股票数据？**

A: 将你的CSV数据文件放在`data/`目录下，确保包含必要的列（date, open, high, low, close, volume），然后使用DataLoader加载。

**Q: 系统支持哪些技术指标？**

A: 系统内置了以下技术指标：
- SMA（简单移动平均）
- EMA（指数移动平均）
- MACD（移动平均收敛散度）
- RSI（相对强弱指标）
- Bollinger Bands（布林带）

可以通过`IndicatorCalculator`类使用这些指标。

## 🤝 贡献

欢迎贡献代码、报告问题或提出改进建议！

## 📄 许可

MIT License
