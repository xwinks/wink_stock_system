# 笔记功能和股票名称显示 - 设计方案

## 需求概述

### 1. 股票名称显示
- 在所有出现股票代码的地方同时显示名称
- 包括：快速选择按钮、标题、表格等

### 2. 笔记功能
- **自由文本笔记**：Markdown 格式，记录分析、观察、策略
- **交易记录**：结构化记录（日期、类型、价格、数量、备注）
- **持仓追踪**：手动记录持仓情况

### 3. 界面设计
- 在股价查看器右侧添加可折叠侧边栏
- 三个标签页：笔记、交易、持仓

### 4. 数据存储
- 笔记：Markdown 文件
- 交易记录：Parquet/JSON
- 持仓追踪：Parquet/JSON

---

## 架构设计

### 界面架构

```
┌─────────────────────────────────────────────────────────┐
│                    股价查看器                           │
├────────────────────────────┬────────────────────────────┤
│                            │                            │
│     主图表区域 (70%)       │    侧边栏 (30%)           │
│                            │                            │
│  - 市场选择               │  ┌──────────────────────┐ │
│  - 股票搜索               │  │ [笔记] [交易] [持仓] │ │
│  - 快速选择按钮           │  ├──────────────────────┤ │
│  - K线图表                │  │                      │ │
│  - 统计信息               │  │   标签页内容          │ │
│  - 历史数据表格           │  │                      │ │
│                            │  │                      │ │
│                            │  └──────────────────────┘ │
└────────────────────────────┴────────────────────────────┘
```

### 数据文件结构

```
data/
├── unified/              # 现有股价数据
│   ├── a_stock/
│   ├── hk_stock/
│   └── us_stock/
│
├── notes/                # 新增：笔记数据
│   ├── global/           # 全局笔记
│   │   └── global_notes.md
│   └── stocks/           # 每只股票的笔记
│       ├── a_stock_000001.md
│       ├── a_stock_000002.md
│       ├── hk_stock_00700.md
│       └── us_stock_AAPL.md
│
└── trading/              # 新增：交易记录
    ├── transactions.parquet  # 交易记录
    └── positions.parquet     # 持仓记录
```

---

## 数据模型

### 交易记录 (transactions.parquet)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | str | 唯一标识 (UUID) |
| date | datetime | 交易日期 |
| symbol | str | 股票代码 |
| market | str | 市场类型 (a_stock/hk_stock/us_stock) |
| type | str | 交易类型 (buy/sell) |
| price | float | 成交价格 |
| quantity | int | 数量 |
| amount | float | 金额 (price * quantity) |
| notes | str | 简短反思/备注 |
| created_at | datetime | 记录创建时间 |

### 持仓记录 (positions.parquet)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | str | 唯一标识 (UUID) |
| symbol | str | 股票代码 |
| market | str | 市场类型 |
| quantity | int | 持仓数量 |
| avg_cost | float | 平均成本 |
| current_price | float | 当前价格（手动更新） |
| notes | str | 备注信息 |
| updated_at | datetime | 更新时间 |

---

## API 设计

### 笔记相关

```
GET  /api/notes/{market}/{symbol}
     → 获取股票笔记 (返回 Markdown 文本)

POST /api/notes/{market}/{symbol}
     → 保存股票笔记 (body: {content: "markdown text"})

GET  /api/notes/global
     → 获取全局笔记

POST /api/notes/global
     → 保存全局笔记
```

### 交易记录相关

```
GET    /api/trading/transactions
       → 获取所有交易记录
       ?market=a_stock&symbol=000001  # 可选筛选

GET    /api/trading/transactions/{market}/{symbol}
       → 获取特定股票的交易记录

POST   /api/trading/transactions
       → 添加交易记录
       body: {date, type, price, quantity, notes}

DELETE /api/trading/transactions/{id}
       → 删除交易记录
```

### 持仓相关

```
GET   /api/trading/positions
      → 获取所有持仓

GET   /api/trading/positions/{market}/{symbol}
      → 获取特定股票的持仓

POST  /api/trading/positions
      → 添加/更新持仓
      body: {symbol, market, quantity, avg_cost, current_price, notes}

DELETE /api/trading/positions/{id}
      → 删除持仓
```

---

## 前端组件设计

### 侧边栏 Alpine.js 组件

```javascript
function notesSidebar() {
    return {
        showSidebar: true,
        activeTab: 'notes',  // 'notes' | 'transactions' | 'positions'

        // 笔记相关
        currentStockNotes: '',
        globalNotes: '',
        notesEditMode: 'edit',  // 'edit' | 'preview'

        // 交易记录相关
        transactions: [],
        newTransaction: {
            date: new Date().toISOString().split('T')[0],
            type: 'buy',
            price: '',
            quantity: '',
            notes: ''
        },

        // 持仓相关
        positions: [],
        newPosition: {
            symbol: '',
            quantity: '',
            avg_cost: '',
            current_price: '',
            notes: ''
        },

        // 方法
        async loadNotes(market, symbol) { ... },
        async saveNotes(market, symbol, content) { ... },
        async loadTransactions(market, symbol) { ... },
        async addTransaction() { ... },
        async deleteTransaction(id) { ... },
        async loadPositions() { ... },
        async addPosition() { ... },
        async deletePosition(id) { ... },
        toggleSidebar() { ... }
    };
}
```

### HTML 结构

```html
<!-- 可折叠侧边栏 -->
<div x-data="notesSidebar()" class="sidebar">
    <!-- 折叠/展开按钮 -->
    <button @click="toggleSidebar()" class="toggle-btn">
        <span x-show="showSidebar">◀</span>
        <span x-show="!showSidebar">📝</span>
    </button>

    <div x-show="showSidebar" class="sidebar-content">
        <!-- 标签页导航 -->
        <div class="tab-nav">
            <button @click="activeTab = 'notes'"
                    :class="{'active': activeTab === 'notes'}">
                笔记
            </button>
            <button @click="activeTab = 'transactions'"
                    :class="{'active': activeTab === 'transactions'}">
                交易
            </button>
            <button @click="activeTab = 'positions'"
                    :class="{'active': activeTab === 'positions'}">
                持仓
            </button>
        </div>

        <!-- 笔记标签页 -->
        <div x-show="activeTab === 'notes'" class="tab-content">
            <h3>当前股票笔记</h3>
            <div class="notes-editor">
                <textarea x-model="currentStockNotes"
                          @blur="saveNotes()"
                          placeholder="在此输入 Markdown 笔记..."></textarea>
            </div>

            <h3>全局笔记</h3>
            <div class="global-notes-preview">
                <div x-html="renderMarkdown(globalNotes)"></div>
            </div>
        </div>

        <!-- 交易记录标签页 -->
        <div x-show="activeTab === 'transactions'" class="tab-content">
            <!-- 添加交易表单 -->
            <form @submit.prevent="addTransaction()">
                <input type="date" x-model="newTransaction.date" required>
                <select x-model="newTransaction.type">
                    <option value="buy">买入</option>
                    <option value="sell">卖出</option>
                </select>
                <input type="number" x-model="newTransaction.price"
                       placeholder="价格" step="0.01" required>
                <input type="number" x-model="newTransaction.quantity"
                       placeholder="数量" required>
                <textarea x-model="newTransaction.notes"
                          placeholder="反思总结"></textarea>
                <button type="submit">添加记录</button>
            </form>

            <!-- 交易列表 -->
            <table class="transactions-table">
                <thead>
                    <tr>
                        <th>日期</th>
                        <th>类型</th>
                        <th>价格</th>
                        <th>数量</th>
                        <th>备注</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody>
                    <template x-for="tx in transactions">
                        <tr>
                            <td x-text="tx.date"></td>
                            <td :class="tx.type === 'buy' ? 'buy' : 'sell'"
                                x-text="tx.type === 'buy' ? '买入' : '卖出'"></td>
                            <td x-text="tx.price"></td>
                            <td x-text="tx.quantity"></td>
                            <td x-text="tx.notes"></td>
                            <td>
                                <button @click="deleteTransaction(tx.id)">删除</button>
                            </td>
                        </tr>
                    </template>
                </tbody>
            </table>
        </div>

        <!-- 持仓标签页 -->
        <div x-show="activeTab === 'positions'" class="tab-content">
            <!-- 添加持仓表单 -->
            <form @submit.prevent="addPosition()">
                <input type="text" x-model="newPosition.symbol"
                       placeholder="股票代码" required>
                <input type="number" x-model="newPosition.quantity"
                       placeholder="持仓数量" required>
                <input type="number" x-model="newPosition.avg_cost"
                       placeholder="平均成本" step="0.01" required>
                <input type="number" x-model="newPosition.current_price"
                       placeholder="当前价格" step="0.01">
                <textarea x-model="newPosition.notes"
                          placeholder="备注"></textarea>
                <button type="submit">添加持仓</button>
            </form>

            <!-- 持仓列表 -->
            <table class="positions-table">
                <thead>
                    <tr>
                        <th>股票</th>
                        <th>数量</th>
                        <th>平均成本</th>
                        <th>当前价格</th>
                        <th>备注</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody>
                    <template x-for="pos in positions">
                        <tr>
                            <td x-text="pos.symbol"></td>
                            <td x-text="pos.quantity"></td>
                            <td x-text="pos.avg_cost"></td>
                            <td x-text="pos.current_price"></td>
                            <td x-text="pos.notes"></td>
                            <td>
                                <button @click="deletePosition(pos.id)">删除</button>
                            </td>
                        </tr>
                    </template>
                </tbody>
            </table>
        </div>
    </div>
</div>
```

---

## 股票名称显示增强

### 需要修改的位置

1. **快速选择按钮**
   ```html
   <!-- 原来：只显示代码 -->
   <button x-text="stock.symbol"></button>

   <!-- 修改后：显示代码+名称 -->
   <button x-text="`${stock.symbol} ${stock.name || ''}`"></button>
   ```

2. **图表标题区域**
   ```html
   <!-- 原来已有 -->
   <h2 x-text="selectedSymbol"></h2>
   <p x-text="stockName"></p>
   ```

3. **交易记录和持仓表格**
   - 显示 `symbol + name` 格式

---

## 数据流和交互

### 笔记自动切换流程

```
用户选择股票 (000001)
    ↓
触发 loadStockData()
    ↓
加载股价数据完成
    ↓
自动加载该股票的笔记
    → 文件路径: data/notes/stocks/a_stock_000001.md
    ↓
    ├─ 文件存在 → 读取内容并显示
    └─ 文件不存在 → 创建空笔记
    ↓
显示在侧边栏"笔记"标签页
```

### 笔记保存流程

```
用户编辑笔记
    ↓
失焦或 1 秒无操作 (debounce)
    ↓
保存到 data/notes/stocks/a_stock_000001.md
    ↓
显示 toast 提示
```

### 交易记录添加流程

```
用户填写交易表单
    ↓
点击"添加记录"
    ↓
前端验证
    ↓
发送 POST 请求到 /api/trading/transactions
    ↓
后端保存到 transactions.parquet
    ↓
刷新交易列表
```

---

## 错误处理

### 前端错误处理

- **笔记保存失败**
  - 显示 toast 提示
  - 保留编辑内容，允许重试

- **API 请求失败**
  - 显示错误消息
  - 自动重试（最多 3 次）

- **网络错误**
  - 显示离线提示
  - 数据缓存到 localStorage

### 后端错误处理

- **文件读写错误**
  - 返回 500 错误
  - 记录日志

- **数据验证错误**
  - 返回 400 错误
  - 包含详细的错误信息

- **文件不存在**
  - 笔记：返回空内容（200）
  - 其他：返回 404

---

## 实施计划

### 阶段 1：后端基础设施
1. 创建数据模型和文件结构
2. 实现 Notes API（读写 Markdown）
3. 实现 Trading API（交易记录和持仓）
4. 单元测试

### 阶段 2：前端界面
1. 创建侧边栏组件
2. 实现笔记编辑器
3. 实现交易记录表单和表格
4. 实现持仓管理界面
5. 股票名称显示增强

### 阶段 3：集成和优化
1. 集成到股价查看器
2. 实现自动加载和保存逻辑
3. 错误处理和用户反馈
4. 端到端测试

### 阶段 4：文档和部署
1. 更新用户文档
2. 准备部署
3. 用户测试和反馈

---

## 技术栈

- **后端**: FastAPI, Python 3.10+
- **数据存储**: Parquet, Markdown
- **前端**: Alpine.js, Tailwind CSS
- **Markdown 渲染**: marked.js
- **图表**: TradingView Lightweight Charts (已有)

---

## 待讨论事项

- [ ] Markdown 编辑器是否需要实时预览？
- [ ] 是否需要支持代码高亮？
- [ ] 是否需要导出笔记为 PDF？
- [ ] 是否需要笔记搜索功能？
- [ ] 持仓是否需要自动计算盈亏？（当前需求为手动记录）
