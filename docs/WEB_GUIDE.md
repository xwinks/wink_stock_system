# Web界面使用指南

股票交易系统现在包含三个Web页面，用于查看股票数据和运行策略回测。

## 启动服务器

```bash
# 进入项目目录
cd /Users/wink/Desktop/my_ai_agent/stock_trading_system

# 启动服务器
python stock_trading_system/api/server.py
```

服务器将在 `http://127.0.0.1:8000` 启动

## 页面导航

### 1. 首页 /dashboard
- **URL**: http://127.0.0.1:8000/dashboard
- **功能**: 原有的股票数据仪表板
- **特性**:
  - 市场选择（A股、港股、美股）
  - 股票搜索
  - K线图/折线图展示
  - 统计信息显示

### 2. 股价查看器 /stock-viewer
- **URL**: http://127.0.0.1:8000/stock-viewer
- **功能**: 增强的股票数据查看页面
- **特性**:
  - ✨ 更现代的UI设计（玻璃态效果）
  - 📊 交互式K线图（TradingView Lightweight Charts）
  - 📈 实时统计信息展示
  - 📅 自定义日期范围
  - 📥 数据导出功能（CSV格式）
  - 🔍 快速股票选择
  - 📊 历史数据表格

**使用方法**:
1. 选择市场（A股/港股/美股）
2. 输入股票代码或从快速选择列表中选择
3. 设置开始和结束日期
4. 点击"搜索"按钮
5. 查看图表和统计数据
6. 可切换K线图/折线图
7. 导出数据到CSV

### 3. 策略回测 /backtest
- **URL**: http://127.0.0.1:8000/backtest
- **功能**: 运行策略回测并分析结果
- **特性**:
  - 🎯 多种策略选择（MACD、均线、布林带）
  - ⚙️ 完整的参数配置
  - 📊 详细的回测结果展示
  - 💰 净值曲线图表
  - 📋 交易记录列表
  - 🎨 快速回测模板

**支持的策略**:
- **MACD策略** (MACDStrategy): 基于MACD指标的趋势跟踪
- **均线策略** (MAStrategy): 双均线交叉策略
- **布林带策略** (BollingerStrategy): 均值回归策略

**使用方法**:
1. 选择市场和输入股票代码
2. 选择回测策略
3. 设置日期范围、初始资金、手续费率
4. 点击"运行回测"按钮
5. 查看回测结果：
   - 总收益率
   - 夏普比率
   - 最大回撤
   - 交易次数
   - 胜率
   - 盈利因子
   - 净值曲线
   - 交易记录

**快速模板**:
- **均线交叉**: 经典双均线策略
- **MACD默认**: 标准MACD参数
- **布林带**: 均值回归策略

## API端点

### 数据API
- `GET /api/data/stocks?market={market}` - 获取股票列表
- `GET /api/data/daily/{symbol}?market={market}&start_date={date}&end_date={date}` - 获取历史数据
- `GET /api/data/latest/{symbol}?market={market}` - 获取最新数据

### 回测API
- `POST /api/backtest/run` - 运行回测
  ```json
  {
    "strategy": "MACDStrategy",
    "symbol": "000001",
    "market": "a_stock",
    "start_date": "2023-01-01",
    "end_date": "2024-01-01",
    "initial_capital": 100000,
    "commission_rate": 0.0003
  }
  ```
- `GET /api/backtest/results/{task_id}` - 获取回测结果
- `GET /api/backtest/history` - 获取回测历史

## 技术栈

- **后端**: FastAPI + Python
- **前端**: Alpine.js + Tailwind CSS
- **图表**: TradingView Lightweight Charts
- **数据**: Pandas + Parquet

## 注意事项

1. **数据准备**: 使用前请先下载股票数据
   ```bash
   python scripts/download_stock_data.py --market A_SHARE
   ```

2. **浏览器兼容**: 推荐使用Chrome、Firefox、Edge等现代浏览器

3. **性能**: 大量数据可能影响图表性能，建议缩小日期范围

4. **API文档**: 访问 http://127.0.0.1:8000/docs 查看完整API文档

## 快速开始示例

### 查看股票数据
1. 访问 http://127.0.0.1:8000/stock-viewer
2. 选择"A股"
3. 输入"000001"或从快速列表选择
4. 点击"搜索"
5. 查看K线图和统计信息

### 运行策略回测
1. 访问 http://127.0.0.1:8000/backtest
2. 输入股票代码"000001"
3. 选择策略"MACD策略"
4. 点击"运行回测"
5. 查看回测结果和净值曲线

## 故障排查

### 问题：无法连接服务器
**解决**: 确认服务器已启动，访问 http://127.0.0.1:8000/health

### 问题：没有数据显示
**解决**:
1. 检查数据是否已下载
2. 查看浏览器控制台错误信息
3. 确认股票代码和日期范围正确

### 问题：回测失败
**解决**:
1. 检查股票代码是否存在
2. 确认日期范围内有数据
3. 查看服务器日志获取详细错误信息

## 下一步

- 添加更多技术指标
- 实现多股票组合回测
- 添加策略优化功能
- 实现实时数据更新
- 添加用户系统保存策略配置
