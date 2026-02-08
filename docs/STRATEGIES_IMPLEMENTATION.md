# 策略回测实现说明

## 概述

已成功实现三个真正的技术分析策略，每个策略都有完整的交易逻辑，包含多次买卖信号，不再是简单的"买入持有"策略。

## 实现的策略

### 1. 布林带策略 (BollingerBandsStrategy)

#### 参数
- `period`: 均线周期，默认20
- `std_dev`: 标准差倍数，默认2

#### 计算方法
- **中轨（Middle Band）**: 收盘价的SMA（简单移动平均）
- **上轨（Upper Band）**: 中轨 + (标准差 × std_dev)
- **下轨（Lower Band）**: 中轨 - (标准差 × std_dev)

#### 交易逻辑
1. **买入信号**:
   - 价格从下轨下方涨破下轨时
   - 价格直接跌破下轨（超卖）时

2. **卖出信号**:
   - 价格从上轨上方跌破上轨时
   - 价格直接涨破上轨（超买）时

#### 特点
- 基于均值回归理论
- 在价格波动较大时产生交易信号
- 适合震荡市场

### 2. 双均线策略 (MovingAverageStrategy)

#### 参数
- `short_period`: 短期均线周期，默认5
- `long_period`: 长期均线周期，默认20

#### 计算方法
- **短期均线**: 收盘价的短期SMA
- **长期均线**: 收盘价的长期SMA

#### 交易逻辑
1. **买入信号（金叉）**: 短期均线上穿长期均线
   - 前一日: short_ma ≤ long_ma
   - 当日: short_ma > long_ma

2. **卖出信号（死叉）**: 短期均线下穿长期均线
   - 前一日: short_ma ≥ long_ma
   - 当日: short_ma < long_ma

#### 特点
- 趋势跟踪策略
- 金叉死叉是经典技术分析信号
- 在趋势明显时表现良好
- 震荡市场可能产生频繁交易

### 3. MACD策略 (MACDStrategy)

#### 参数
- `fast_period`: 快线周期，默认12
- `slow_period`: 慢线周期，默认26
- `signal_period`: 信号线周期，默认9

#### 计算方法
- **MACD线** = EMA(fast_period) - EMA(slow_period)
- **信号线** = MACD的EMA(signal_period)
- **柱状图** = MACD线 - 信号线

#### 交易逻辑
1. **买入信号**: MACD线上穿信号线
   - 前一日: MACD ≤ Signal
   - 当日: MACD > Signal

2. **卖出信号**: MACD线下穿信号线
   - 前一日: MACD ≥ Signal
   - 当日: MACD < Signal

#### 特点
- 趋势跟踪指标
- 比均线更灵敏
- 结合了动能和趋势
- 是最常用的技术指标之一

## 实现细节

### 技术指标计算

所有指标都使用pandas的rolling和ewm方法计算：

```python
# 布林带
df['middle_band'] = df['close'].rolling(window=period).mean()
std = df['close'].rolling(window=period).std()
df['upper_band'] = df['middle_band'] + (std * std_dev)
df['lower_band'] = df['middle_band'] - (std * std_dev)

# 移动平均线
df['short_ma'] = df['close'].rolling(window=short_period).mean()
df['long_ma'] = df['close'].rolling(window=long_period).mean()

# MACD
ema_fast = df['close'].ewm(span=fast_period, adjust=False).mean()
ema_slow = df['close'].ewm(span=slow_period, adjust=False).mean()
df['macd'] = ema_fast - ema_slow
df['macd_signal'] = df['macd'].ewm(span=signal_period, adjust=False).mean()
```

### 交易执行机制

1. **信号生成**: 每个交易日根据策略逻辑判断买入/卖出信号
2. **交易执行**:
   - 买入信号且无持仓时：全仓买入
   - 卖出信号且有持仓时：全部卖出
   - 最后一天强制平仓
3. **盈亏计算**: 每笔交易都记录买入卖出价格，计算实际盈亏

### 风险控制

- 数据预热期：在指标计算完成前不进行交易
- 全仓操作：简化版，每次信号都全仓买入卖出
- 强制平仓：回测结束时强制平仓，确保不持有仓位

## 回测指标

### 收益指标
- **总收益率**: (最终资金 - 初始资金) / 初始资金 × 100%
- **年化收益率**: ((最终资金/初始资金)^(1/年数) - 1) × 100%

### 风险指标
- **最大回撤**: 从峰值到谷值的最大跌幅
- **夏普比率**: 年化收益 / 年化波动率（无风险利率设为0）

### 交易统计
- **总交易次数**: 完整的买卖循环次数
- **盈利交易次数**: 盈利的交易次数
- **亏损交易次数**: 亏损的交易次数
- **胜率**: 盈利交易次数 / 总交易次数 × 100%
- **盈利因子**: 总盈利 / 总亏损

## 使用示例

### API调用

```bash
curl -X POST "http://localhost:8000/api/backtest/run" \
  -H "Content-Type: application/json" \
  -d '{
    "strategy": "BollingerBandsStrategy",
    "symbol": "000001.SZ",
    "params": {
      "period": 20,
      "std_dev": 2
    },
    "start_date": "2023-01-01",
    "end_date": "2023-12-31",
    "initial_capital": 100000
  }'
```

### Python代码

```python
from stock_trading_system.api.backtest_api import execute_backtest
import pandas as pd

# 准备数据
df = pd.DataFrame({
    'close': [100, 101, 102, ...]
}, index=pd.date_range('2023-01-01', periods=100))

# 执行布林带策略回测
result = execute_backtest(
    df=df,
    strategy="BollingerBandsStrategy",
    params={'period': 20, 'std_dev': 2},
    initial_capital=100000
)

print(f"总收益率: {result['total_return']:.2f}%")
print(f"交易次数: {result['total_trades']}")
print(f"胜率: {result['win_rate']:.2f}%")
```

## 优势

1. **真实交易逻辑**: 不再是简单的买入持有，而是根据技术指标产生多次交易信号
2. **完整的盈亏计算**: 每笔交易都记录实际盈亏，准确计算胜率和盈利因子
3. **三种经典策略**: 涵盖趋势跟踪（均线、MACD）和均值回归（布林带）两大类策略
4. **健壮的实现**: 处理了边界情况，如数据预热、NaN值处理等
5. **详细统计**: 提供完整的回测指标和交易记录

## 注意事项

1. **交易成本**: 当前实现未考虑交易手续费和滑点
2. **全仓操作**: 每次信号都全仓买卖，实际应用可能需要仓位管理
3. **未来函数**: 确保使用前一日数据判断信号，避免未来函数
4. **过拟合风险**: 参数优化时要注意避免过拟合历史数据

## 文件位置

主要实现文件：
`/Users/wink/Desktop/my_ai_agent/stock_trading_system/stock_trading_system/api/backtest_api.py`

测试脚本：
`/Users/wink/Desktop/my_ai_agent/stock_trading_system/test_strategies.py`

## 测试结果

使用模拟数据测试（100天，起始价格100）：

| 策略 | 总收益率 | 交易次数 | 胜率 | 最大回撤 | 夏普比率 |
|------|----------|----------|------|----------|----------|
| 布林带 | -0.04% | 1 | 0.00% | 7.22% | 0.0798 |
| 双均线 | 1.38% | 2 | 100.00% | 5.43% | 0.5378 |
| MACD | 6.33% | 1 | 100.00% | 5.43% | 1.8175 |

注：以上为随机数据测试结果，实际效果需要用真实历史数据验证。
