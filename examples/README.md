# 股票交易系统 - 使用示例

本目录包含股票交易系统的完整使用示例，涵盖从基础回测到高级策略优化的各个方面。

## 目录结构

```
examples/
├── README.md                       # 本文件
├── basic_backtest.py              # 基础回测示例
├── ma_strategy_example.py         # 移动平均线策略详细示例
├── macd_strategy_example.py       # MACD策略示例
├── optimization_example.py        # 参数优化示例
└── batch_backtest.py              # 批量回测示例
```

## 示例说明

### 1. basic_backtest.py - 基础回测示例

**适合人群：** 初学者，第一次使用系统

**功能特点：**
- 完整的回测流程演示
- 从数据加载到结果输出的完整示例
- 详细的步骤说明和中文注释
- 清晰的结果展示

**运行方式：**
```bash
cd stock_trading_system/examples
python basic_backtest.py
```

**输出内容：**
- 基本指标（收益率、夏普比率、最大回撤等）
- 交易统计（交易次数、胜率、盈亏比等）
- 风险指标（波动率、连续亏损等）
- 交易详情（前10笔交易记录）

---

### 2. ma_strategy_example.py - 移动平均线策略详细示例

**适合人群：** 想深入了解MA策略的用户

**功能特点：**
- 测试多种均线参数组合
- 对比SMA和EMA的表现
- 参数组合的全面对比分析
- 可视化图表生成（如果安装了matplotlib）
- 找出最佳参数组合

**运行方式：**
```bash
cd stock_trading_system/examples
python ma_strategy_example.py
```

**主要函数：**
- `run_single_backtest()` - 运行单次回测
- `compare_parameter_combinations()` - 对比不同参数
- `display_best_parameters()` - 显示最佳参数
- `visualize_results()` - 生成可视化图表

**输出文件：**
- `results/ma_strategy_comparison.csv` - 参数对比表
- `results/ma_strategy_comparison.png` - 可视化图表

---

### 3. macd_strategy_example.py - MACD策略示例

**适合人群：** 想了解MACD指标和策略的用户

**功能特点：**
- MACD指标原理详解
- 经典参数(12, 26, 9)的回测
- 不同MACD参数组合对比
- MACD vs MA策略对比
- MACD信号质量分析

**运行方式：**
```bash
cd stock_trading_system/examples
python macd_strategy_example.py
```

**主要函数：**
- `explain_macd()` - MACD指标原理说明
- `example_1_basic_macd_backtest()` - 基础MACD回测
- `example_2_macd_parameter_comparison()` - 参数对比
- `example_3_macd_vs_ma()` - 与MA策略对比
- `example_4_signal_analysis()` - 信号质量分析

**学习要点：**
- MACD适合趋势市场，不适合震荡市场
- 经典参数适用于大多数情况
- MACD比MA更敏感，交易频率更高

---

### 4. optimization_example.py - 参数优化示例

**适合人群：** 需要寻找最优参数的用户

**功能特点：**
- 网格搜索参数优化
- 多目标优化对比
- 参数精细调优（粗搜索+细搜索）
- 综合优化分析和敏感性分析
- 最佳参数验证

**运行方式：**
```bash
cd stock_trading_system/examples
python optimization_example.py
```

**主要函数：**
- `example_1_basic_grid_search()` - 基础网格搜索
- `example_2_multi_objective_optimization()` - 多目标优化
- `example_3_fine_tuning()` - 精细调优
- `example_4_comprehensive_optimization()` - 综合优化

**输出文件：**
- `results/optimization_full_results.csv` - 完整优化结果

**优化目标：**
- `sharpe_ratio` - 夏普比率（默认）
- `total_return` - 总收益率
- `max_drawdown` - 最大回撤（越小越好）

---

### 5. batch_backtest.py - 批量回测示例

**适合人群：** 需要测试多只股票的用户

**功能特点：**
- 多只股票批量回测
- 策略在股票池上的表现评估
- 多策略对比
- 股票筛选功能
- 批量回测报告生成

**运行方式：**
```bash
cd stock_trading_system/examples
python batch_backtest.py
```

**主要函数：**
- `batch_backtest_stocks()` - 批量回测主函数
- `analyze_batch_results()` - 结果分析
- `generate_batch_report()` - 生成报告
- `example_1_single_strategy_batch()` - 单策略批量
- `example_2_multi_strategy_comparison()` - 多策略对比
- `example_3_screening_stocks()` - 股票筛选

**输出文件：**
- `results/batch_backtest_[strategy]_results.csv` - 完整结果
- `results/batch_backtest_[strategy]_summary.txt` - 汇总报告
- `results/screened_stocks.csv` - 筛选结果

---

## 数据准备

所有示例都需要股票数据文件，请确保数据文件存放在正确的位置：

```
stock_trading_system/data/
└── 000001.csv    # 示例数据文件
```

数据文件格式要求：
- CSV格式
- 包含列：date, open, high, low, close, volume
- 日期格式：YYYY-MM-DD

可以通过以下方式获取数据：
1. 使用项目的数据爬虫
2. 从其他数据源下载并转换为CSV格式

---

## 运行环境要求

**必需依赖：**
- Python 3.7+
- pandas
- numpy

**可选依赖：**
- matplotlib - 用于生成可视化图表

安装matplotlib：
```bash
pip install matplotlib
```

---

## 使用建议

### 学习路径

1. **初学者：** 从 `basic_backtest.py` 开始
   - 了解基本的回测流程
   - 熟悉系统架构
   - 理解各项指标的含义

2. **进阶用户：** 运行 `ma_strategy_example.py` 和 `macd_strategy_example.py`
   - 深入了解不同策略
   - 学习参数调整方法
   - 掌握策略对比技巧

3. **高级用户：** 使用 `optimization_example.py` 和 `batch_backtest.py`
   - 寻找最优参数
   - 批量测试多只股票
   - 构建自己的交易系统

### 常见问题

**Q: 如何修改数据文件路径？**
A: 在示例代码中修改 `data_file` 变量，指向你的CSV文件。

**Q: 如何调整初始资金？**
A: 修改 `BacktestEngine` 的 `initial_cash` 参数。

**Q: 如何测试其他策略？**
A: 参考 `ma_strategy_example.py` 或 `macd_strategy_example.py`，替换策略类即可。

**Q: 批量回测时如何指定股票列表？**
A: 修改 `batch_backtest.py` 中的 `stock_list` 变量。

**Q: 优化示例运行时间太长怎么办？**
A: 减小参数网格的搜索空间，或者跳过 `example_4_comprehensive_optimization()`。

---

## 扩展阅读

- **策略开发：** 参考 `stock_trading_system/strategies/` 目录
- **指标计算：** 参考 `stock_trading_system/indicators/` 目录
- **核心模块：** 参考 `stock_trading_system/core/` 目录
- **完整文档：** 参考项目根目录的 `docs/` 目录

---

## 贡献指南

如果你想添加新的示例：

1. 在 `examples/` 目录创建新的Python文件
2. 遵循现有示例的代码风格和注释规范
3. 提供详细的中文注释和说明
4. 更新本README文件

---

## 版本历史

- **v1.0** (2024-01-23)
  - 初始版本
  - 包含5个完整示例
  - 支持MA和MACD策略
  - 参数优化和批量回测功能

---

## 许可证

本示例代码遵循项目的主许可证。

---

## 联系方式

如有问题或建议，请通过以下方式联系：
- 提交Issue到项目仓库
- 查看项目文档获取更多信息

---

**祝您使用愉快！**
