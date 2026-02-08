/**
 * Stock Viewer - 股价查看器
 * 股票数据查看和图表展示
 */

function stockViewer() {
    return {
        // 状态
        isOnline: true,
        loading: false,
        selectedMarket: 'a_stock',
        selectedSymbol: null,
        symbolInput: '',
        stockName: '',
        stockList: [],

        // 侧边栏实例
        sidebar: null,

        // 日期范围
        startDate: new Date(Date.now() - 90 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 默认90天
        endDate: new Date().toISOString().split('T')[0],

        // 图表
        chartType: 'candlestick',
        selectedPeriod: 'daily',
        chartData: [],
        chart: null,
        candlestickSeries: null,
        lineSeries: null,
        volumeSeries: null,
        selectedMAs: [],  // 选中的移动平均线周期
        maSeries: {},     // 移动平均线系列 {5: series, 20: series, ...}

        // 统计 - 初始化为安全的默认值
        currentStats: {
            open: null,
            high: null,
            low: null,
            close: null,
            volume: null
        },
        priceChange: null,
        priceChangePercent: null,
        dateRange: { start: '', end: '' },

        // 错误
        errorMessage: '',

        /**
         * 初始化
         */
        async init() {
            console.log('Stock Viewer initialized');

            // 获取侧边栏实例
            this.sidebar = window.notesSidebar ? window.notesSidebar() : null;

            // 设置默认日期
            this.setDefaultDates();

            // 等待 LightweightCharts 库加载完成
            await this.waitForLibrary();

            // 等待 DOM 完全渲染（Alpine.js 的 x-cloak 移除后）
            await this.$nextTick();

            // 再次等待，确保布局完成
            await new Promise(resolve => setTimeout(resolve, 100));

            // 初始化图表
            this.initChart();

            // 加载股票列表
            await this.loadStockList();

            // 检查URL参数
            this.checkURLParams();

            // 监听窗口大小变化
            window.addEventListener('resize', () => {
                if (this.chart) {
                    const container = document.getElementById('stock-chart');
                    if (container) {
                        this.chart.applyOptions({
                            width: container.clientWidth
                        });
                    }
                }
            });

            // 强制触发一次 resize 确保图表宽度正确
            setTimeout(() => {
                const container = document.getElementById('stock-chart');
                if (container && this.chart) {
                    console.log('Forcing chart resize to:', container.clientWidth);
                    this.chart.applyOptions({
                        width: container.clientWidth
                    });
                    this.chart.timeScale().fitContent();
                }
            }, 200);
        },

        /**
         * 等待 LightweightCharts 库加载
         */
        waitForLibrary() {
            return new Promise((resolve) => {
                const checkLibrary = () => {
                    if (typeof LightweightCharts !== 'undefined' &&
                        LightweightCharts.createChart &&
                        typeof LightweightCharts.createChart === 'function') {
                        console.log('LightweightCharts library loaded successfully');
                        resolve();
                    } else {
                        console.log('Waiting for LightweightCharts...');
                        setTimeout(checkLibrary, 100);
                    }
                };
                checkLibrary();
            });
        },

        /**
         * 设置默认日期
         */
        setDefaultDates() {
            const end = new Date();
            const start = new Date();
            start.setDate(start.getDate() - 90); // 默认90天

            this.endDate = end.toISOString().split('T')[0];
            this.startDate = start.toISOString().split('T')[0];
        },

        /**
         * 检查URL参数
         */
        checkURLParams() {
            const params = new URLSearchParams(window.location.search);
            const symbol = params.get('symbol');
            const market = params.get('market');

            if (symbol) {
                this.selectedSymbol = symbol;
                this.symbolInput = symbol;
            }
            if (market) {
                this.selectedMarket = market;
            }

            if (symbol && market) {
                this.loadStockData();
            }
        },

        /**
         * 加载股票列表
         */
        async loadStockList() {
            try {
                const response = await fetch(`/api/data/stocks?market=${this.selectedMarket}`);
                const data = await response.json();

                if (data.stocks && data.stocks.length > 0) {
                    // 确保每个股票都有 name 字段
                    this.stockList = data.stocks.map(stock => ({
                        ...stock,
                        name: stock.name || stock.symbol || ''
                    }));
                    console.log(`Loaded ${this.stockList.length} stocks`);
                }
            } catch (error) {
                console.error('Failed to load stock list:', error);
                this.errorMessage = `加载股票列表失败: ${error.message}`;
                setTimeout(() => this.errorMessage = '', 5000);
            }
        },

        /**
         * 搜索股票
         */
        async searchSymbol() {
            if (!this.symbolInput.trim()) {
                this.errorMessage = '请输入股票代码';
                setTimeout(() => this.errorMessage = '', 3000);
                return;
            }

            this.selectedSymbol = this.symbolInput.trim().toUpperCase();
            await this.loadStockData();
        },

        /**
         * 选择股票
         */
        selectStock(symbol) {
            this.selectedSymbol = symbol;
            this.symbolInput = symbol;
            this.loadStockData();
        },

        /**
         * 市场变化
         */
        onMarketChange() {
            this.selectedSymbol = null;
            this.symbolInput = '';
            this.stockList = [];
            this.chartData = [];
            this.loadStockList();
        },

        /**
         * 加载股票数据
         */
        async loadStockData() {
            if (!this.selectedSymbol) {
                this.errorMessage = '请选择或输入股票代码';
                setTimeout(() => this.errorMessage = '', 3000);
                return;
            }

            this.loading = true;
            this.errorMessage = '';

            try {
                // 判断是否为分钟级别数据
                const minutePeriods = ['5min', '15min', '30min', '1h', '4h'];
                const isMinuteData = minutePeriods.includes(this.selectedPeriod);

                let url;
                if (isMinuteData) {
                    // 使用分钟数据API
                    url = `/api/data/minute/${this.selectedSymbol}?period=${this.selectedPeriod}&market=${this.selectedMarket}&start_date=${this.startDate}&end_date=${this.endDate}`;
                } else {
                    // 使用日线数据API（支持转换为周线、月线、年线）
                    url = `/api/data/daily/${this.selectedSymbol}/convert?period=${this.selectedPeriod}&market=${this.selectedMarket}&start_date=${this.startDate}&end_date=${this.endDate}`;

                    // 如果选择了移动平均线，添加到URL（仅日线支持）
                    if (this.selectedMAs.length > 0) {
                        url += `&ma=${this.selectedMAs.join(',')}`;
                    }
                }

                console.log('Fetching:', url);

                const response = await fetch(url);
                const data = await response.json();

                console.log('Response data:', data);
                console.log('First data item:', data[0]);

                // 后端返回的是数组格式：[{...}, {...}]
                if (Array.isArray(data) && data.length > 0) {
                    // 标准化数据格式：分钟数据使用datetime，日线数据使用date
                    this.chartData = data.map(item => ({
                        ...item,
                        // 统一使用date字段，如果是分钟数据的datetime则转换
                        date: item.date || item.datetime || item.time
                    }));

                    // 验证日期格式
                    if (this.chartData[0].date) {
                        const testTime = new Date(this.chartData[0].date).getTime() / 1000;
                        console.log('Test time conversion:', this.chartData[0].date, '->', testTime);
                    }

                    this.updateChart();

                    // 只有日线数据才支持移动平均线
                    if (!isMinuteData) {
                        this.updateMASeries();
                    } else {
                        // 分钟数据清除所有移动平均线
                        this.clearMASeries();
                    }

                    this.calculateStats();
                    this.updateStockName();

                    // 加载笔记和交易记录
                    await this.loadSidebarData();

                    // 数据加载后强制 resize
                    setTimeout(() => {
                        const container = document.getElementById('stock-chart');
                        if (container && this.chart) {
                            console.log('Post-data load resize to:', container.clientWidth);
                            this.chart.applyOptions({
                                width: container.clientWidth
                            });
                            this.chart.timeScale().fitContent();
                        }
                    }, 100);
                } else {
                    this.errorMessage = '未找到数据，请检查股票代码和日期范围';
                    setTimeout(() => this.errorMessage = '', 5000);
                }
            } catch (error) {
                console.error('Failed to load stock data:', error);
                this.errorMessage = `加载数据失败: ${error.message}`;
                setTimeout(() => this.errorMessage = '', 5000);
            } finally {
                this.loading = false;
            }
        },

        /**
         * 清除所有移动平均线系列
         */
        clearMASeries() {
            for (const period of Object.keys(this.maSeries)) {
                this.removeMASeries(parseInt(period));
            }
        },

        /**
         * 加载侧边栏数据（笔记和交易记录）
         */
        async loadSidebarData() {
            // 尝试获取侧边栏组件并加载数据
            try {
                // 通过 Alpine 的 store 或者全局变量获取侧边栏实例
                const sidebarComponents = document.querySelectorAll('.sidebar');
                if (sidebarComponents.length > 0) {
                    const sidebarEl = sidebarComponents[0];
                    const sidebarAlpine = Alpine.$data(sidebarEl);

                    if (sidebarAlpine) {
                        // 加载笔记
                        if (typeof sidebarAlpine.loadNotes === 'function') {
                            await sidebarAlpine.loadNotes(this.selectedMarket, this.selectedSymbol);
                        }
                        // 加载交易记录
                        if (typeof sidebarAlpine.loadTransactions === 'function') {
                            await sidebarAlpine.loadTransactions(this.selectedMarket, this.selectedSymbol);
                        }
                    }
                }
            } catch (error) {
                console.error('Failed to load sidebar data:', error);
                // 不显示错误，因为这是非关键功能
            }
        },

        /**
         * 更新股票名称
         */
        updateStockName() {
            const stock = this.stockList.find(s => s.symbol === this.selectedSymbol);
            if (stock && stock.name) {
                // 显示 "名称 代码" 格式，例如 "平安银行 000001"
                this.stockName = `${stock.name} ${stock.symbol}`;
            } else {
                this.stockName = this.selectedSymbol || '';
            }
        },

        /**
         * 初始化图表
         */
        initChart() {
            try {
                const container = document.getElementById('stock-chart');
                console.log('Looking for chart container...');
                console.log('Container found:', container);
                console.log('Container dimensions:', container ? { width: container.clientWidth, height: container.clientHeight } : 'N/A');

                if (!container) {
                    console.error('Chart container not found');
                    this.errorMessage = '图表容器未找到';
                    setTimeout(() => this.errorMessage = '', 3000);
                    return;
                }

                // 检查 LightweightCharts 是否可用
                if (typeof LightweightCharts === 'undefined') {
                    console.error('LightweightCharts is not loaded');
                    this.errorMessage = '图表库未加载，请刷新页面重试';
                    setTimeout(() => this.errorMessage = '', 5000);
                    return;
                }

                console.log('Initializing chart with LightweightCharts version:', LightweightCharts.version || 'unknown');

                // 重置所有 series
                this.candlestickSeries = null;
                this.lineSeries = null;
                this.volumeSeries = null;

                // 如果已经存在图表，先移除
                if (this.chart) {
                    console.log('Removing existing chart...');
                    this.chart.remove();
                }

                this.chart = LightweightCharts.createChart(container, {
                    width: container.clientWidth || 800, // 提供默认宽度
                    height: 500,
                    layout: {
                        background: { type: 'solid', color: 'transparent' },
                        textColor: '#d1d5db',
                    },
                    grid: {
                        vertLines: { color: 'rgba(75, 85, 99, 0.3)' },
                        horzLines: { color: 'rgba(75, 85, 99, 0.3)' },
                    },
                    crosshair: {
                        mode: LightweightCharts.CrosshairMode.Normal,
                    },
                    rightPriceScale: {
                        borderColor: '#4b5563',
                    },
                    timeScale: {
                        borderColor: '#4b5563',
                        timeVisible: true,
                        secondsVisible: false,
                    },
                    // 默认不自动缩放，让数据决定范围
                    autoScale: false,
                });

                console.log('Chart object created:', this.chart);

                // 检查 chart 是否创建成功
                if (!this.chart || typeof this.chart.addCandlestickSeries !== 'function') {
                    throw new Error('Chart creation failed or addCandlestickSeries not available');
                }

                // K线系列
                this.candlestickSeries = this.chart.addCandlestickSeries({
                    upColor: '#22c55e',
                    downColor: '#ef4444',
                    borderVisible: false,
                    wickUpColor: '#22c55e',
                    wickDownColor: '#ef4444',
                });

                // 折线系列
                this.lineSeries = this.chart.addLineSeries({
                    color: '#3b82f6',
                    lineWidth: 2,
                    priceLineVisible: false,
                });

                // 成交量系列
                this.volumeSeries = this.chart.addHistogramSeries({
                    color: '#3b82f6',
                    priceFormat: {
                        type: 'volume',
                    },
                    priceScaleId: '',
                });

                this.chart.priceScale('').applyOptions({
                    scaleMargins: {
                        top: 0.8,
                        bottom: 0,
                    },
                });

                console.log('Chart initialized successfully');
                console.log('Candlestick series:', this.candlestickSeries);
                console.log('Line series:', this.lineSeries);
                console.log('Volume series:', this.volumeSeries);

                // 添加 ResizeObserver 监听容器大小变化
                this.setupResizeObserver(container);
            } catch (error) {
                console.error('Failed to initialize chart:', error);
                this.errorMessage = `图表初始化失败: ${error.message}`;
                setTimeout(() => this.errorMessage = '', 5000);
            }
        },

        /**
         * 设置 ResizeObserver 监听容器大小变化
         */
        setupResizeObserver(container) {
            // 使用 ResizeObserver 监听容器大小变化
            if (typeof ResizeObserver !== 'undefined') {
                const resizeObserver = new ResizeObserver((entries) => {
                    for (let entry of entries) {
                        const { width, height } = entry.contentRect;
                        console.log('Container resized to:', width, 'x', height);

                        if (this.chart && width > 0) {
                            this.chart.applyOptions({
                                width: width,
                                height: height || 500
                            });

                            // 调整大小后重新适应内容
                            setTimeout(() => {
                                this.chart.timeScale().fitContent();
                            }, 10);
                        }
                    }
                });

                resizeObserver.observe(container);
                console.log('ResizeObserver setup for chart container');
            }
        },

        /**
         * 解析日期为 Unix 时间戳（秒）
         */
        parseDateToTimestamp(dateStr) {
            if (!dateStr) return null;

            // 尝试直接解析
            let date = new Date(dateStr);
            let timestamp = date.getTime() / 1000;

            // 如果转换失败，尝试其他格式
            if (isNaN(timestamp)) {
                // 尝试格式：YYYY-MM-DD
                if (typeof dateStr === 'string' && dateStr.match(/^\d{4}-\d{2}-\d{2}$/)) {
                    const parts = dateStr.split('-');
                    date = new Date(parts[0], parts[1] - 1, parts[2]);
                    timestamp = date.getTime() / 1000;
                }
                // 尝试格式：YYYYMMDD
                else if (typeof dateStr === 'string' && dateStr.match(/^\d{8}$/)) {
                    const year = dateStr.substring(0, 4);
                    const month = dateStr.substring(4, 6);
                    const day = dateStr.substring(6, 8);
                    date = new Date(year, month - 1, day);
                    timestamp = date.getTime() / 1000;
                }
            }

            return timestamp;
        },

        /**
         * 更新图表
         */
        updateChart() {
            if (!this.chart || this.chartData.length === 0) {
                console.warn('Chart not initialized or no data available');
                return;
            }

            // 检查所有必要的 series 是否已初始化
            if (!this.candlestickSeries || !this.lineSeries || !this.volumeSeries) {
                console.error('Chart series not initialized');
                console.error('candlestickSeries:', this.candlestickSeries);
                console.error('lineSeries:', this.lineSeries);
                console.error('volumeSeries:', this.volumeSeries);
                this.errorMessage = '图表初始化失败，请刷新页面重试';
                setTimeout(() => this.errorMessage = '', 3000);
                return;
            }

            // 安全解析数字
            const safeParse = (value) => {
                const parsed = parseFloat(value);
                return isNaN(parsed) ? 0 : parsed;
            };

            // 转换数据格式为 LightweightCharts 需要的格式
            const candlestickData = [];
            const lineData = [];
            const volumeData = [];

            for (let i = 0; i < this.chartData.length; i++) {
                const item = this.chartData[i];
                const time = this.parseDateToTimestamp(item.date);

                // 跳过无效时间
                if (!time || isNaN(time)) {
                    console.warn('Invalid date:', item.date, 'at index', i);
                    continue;
                }

                const open = safeParse(item.open);
                const high = safeParse(item.high);
                const low = safeParse(item.low);
                const close = safeParse(item.close);
                const volume = safeParse(item.volume);

                // 跳过无效价格数据
                if (close <= 0) continue;

                candlestickData.push({
                    time: time,
                    open: open,
                    high: high,
                    low: low,
                    close: close,
                });

                lineData.push({
                    time: time,
                    value: close,
                });

                volumeData.push({
                    time: time,
                    value: volume,
                    color: close >= open ? 'rgba(34, 197, 94, 0.5)' : 'rgba(239, 68, 68, 0.5)',
                });
            }

            console.log('Chart type:', this.chartType);
            console.log('Candlestick data points:', candlestickData.length);
            console.log('Line data points:', lineData.length);
            console.log('Volume data points:', volumeData.length);
            console.log('Sample candlestick data:', candlestickData.slice(0, 3));
            console.log('Sample line data:', lineData.slice(0, 3));

            // 显示时间范围
            if (candlestickData.length > 0) {
                const firstTime = new Date(candlestickData[0].time * 1000);
                const lastTime = new Date(candlestickData[candlestickData.length - 1].time * 1000);
                console.log('Data time range:', firstTime.toISOString(), 'to', lastTime.toISOString());
            }

            try {
                if (this.chartType === 'candlestick') {
                    this.candlestickSeries.setData(candlestickData);
                    this.lineSeries.setData([]);
                } else {
                    this.lineSeries.setData(lineData);
                    this.candlestickSeries.setData([]);
                }

                this.volumeSeries.setData(volumeData);

                // 方法1：自动调整时间轴以适应所有数据
                this.chart.timeScale().fitContent();

                // 方法2：使用 setTimeout 确保在下一帧执行
                setTimeout(() => {
                    // 再次调用 fitContent 确保视图正确
                    this.chart.timeScale().fitContent();
                }, 10);

                // 方法3：直接设置可见范围到最新的数据
                setTimeout(() => {
                    const timeScale = this.chart.timeScale();
                    const visibleRange = timeScale.getVisibleRange();
                    if (visibleRange) {
                        // 如果有数据，调整右边界以显示最新数据
                        timeScale.setVisibleLogicalRange({
                            from: 0,
                            to: candlestickData.length > 0 ? candlestickData.length - 1 : 0
                        });
                    }
                }, 50);

                console.log('Chart updated successfully');
            } catch (error) {
                console.error('Failed to update chart:', error);
                this.errorMessage = `更新图表失败: ${error.message}`;
                setTimeout(() => this.errorMessage = '', 5000);
            }
        },

        /**
         * 设置图表类型
         */
        setChartType(type) {
            this.chartType = type;
            this.updateChart();
        },

        /**
         * 设置K线周期
         */
        async setPeriod(period) {
            if (this.selectedPeriod === period) {
                return; // 周期未改变，不做处理
            }

            console.log(`Changing period from ${this.selectedPeriod} to ${period}`);
            this.selectedPeriod = period;

            // 如果已选择股票，重新加载数据
            if (this.selectedSymbol) {
                await this.loadStockData();
            }
        },

        /**
         * 切换移动平均线显示
         */
        async toggleMA(period) {
            const index = this.selectedMAs.indexOf(period);
            if (index > -1) {
                // 移除移动平均线
                this.selectedMAs.splice(index, 1);
                this.removeMASeries(period);
            } else {
                // 添加移动平均线
                this.selectedMAs.push(period);
            }

            // 如果有选中的股票，重新加载数据（确保包含移动平均线数据）
            if (this.selectedSymbol) {
                await this.loadStockData();
            }

            console.log('Selected MAs:', this.selectedMAs);
        },

        /**
         * 移除移动平均线系列
         */
        removeMASeries(period) {
            if (this.maSeries[period]) {
                try {
                    this.chart.removeSeries(this.maSeries[period]);
                    delete this.maSeries[period];
                    console.log(`Removed MA${period} series`);
                } catch (error) {
                    console.error(`Failed to remove MA${period} series:`, error);
                }
            }
        },

        /**
         * 获取移动平均线颜色
         */
        getMAColor(period) {
            const maColors = {
                5: '#FFD700',    // 金色
                20: '#00CED1',   // 深青色
                60: '#FF69B4',   // 热粉色
                200: '#9370DB',  // 紫色
                250: '#FF6347'   // 番茄红
            };
            return maColors[period] || '#FFFFFF';
        },

        /**
         * 更新移动平均线系列
         */
        updateMASeries() {
            if (!this.chart || this.chartData.length === 0) {
                return;
            }

            const maColors = {
                5: '#FFD700',    // 金色
                20: '#00CED1',   // 深青色
                60: '#FF69B4',   // 热粉色
                200: '#9370DB',  // 紫色
                250: '#FF6347'   // 番茄红
            };

            // 对每个选中的移动平均线周期
            for (const period of this.selectedMAs) {
                const maKey = `ma${period}`;

                // 检查数据中是否有这个移动平均线
                if (!this.chartData[0] || this.chartData[0][maKey] === undefined) {
                    console.warn(`MA${period} data not found in response`);
                    continue;
                }

                // 准备移动平均线数据
                const maData = [];
                for (const item of this.chartData) {
                    if (item[maKey] !== null && item[maKey] !== undefined) {
                        maData.push({
                            time: this.parseDateToTimestamp(item.date),
                            value: parseFloat(item[maKey])
                        });
                    }
                }

                console.log(`MA${period} data points:`, maData.length);

                // 如果系列不存在，创建它
                if (!this.maSeries[period]) {
                    this.maSeries[period] = this.chart.addLineSeries({
                        color: maColors[period] || '#FFFFFF',
                        lineWidth: 1,
                        priceLineVisible: false,
                        lastValueVisible: false,  // 隐藏最后一个值的标签
                        title: ''  // 空标题，不显示尾部的标签
                    });
                    console.log(`Created MA${period} series`);
                }

                // 设置数据
                try {
                    this.maSeries[period].setData(maData);
                    console.log(`Updated MA${period} with ${maData.length} points`);
                } catch (error) {
                    console.error(`Failed to update MA${period}:`, error);
                }
            }

            // 移除未选中的移动平均线
            for (const period of Object.keys(this.maSeries)) {
                if (!this.selectedMAs.includes(parseInt(period))) {
                    this.removeMASeries(parseInt(period));
                }
            }
        },

        /**
         * 重置图表视图
         */
        resetChartView() {
            if (!this.chart) {
                console.warn('Chart not initialized');
                return;
            }

            console.log('Resetting chart view...');
            this.chart.timeScale().fitContent();

            // 使用多个延迟确保视图正确重置
            setTimeout(() => {
                this.chart.timeScale().fitContent();
            }, 10);

            setTimeout(() => {
                this.chart.timeScale().fitContent();
            }, 100);

            console.log('Chart view reset');
        },

        /**
         * 计算统计数据
         */
        calculateStats() {
            if (!this.chartData || this.chartData.length === 0) {
                // 重置为 null
                this.currentStats = {
                    open: null,
                    high: null,
                    low: null,
                    close: null,
                    volume: null
                };
                this.priceChange = null;
                this.priceChangePercent = null;
                this.dateRange = { start: '', end: '' };
                return;
            }

            const latest = this.chartData[this.chartData.length - 1];
            const previous = this.chartData.length > 1 ? this.chartData[this.chartData.length - 2] : latest;

            // 安全地解析数字
            const safeParse = (value) => {
                const parsed = parseFloat(value);
                return isNaN(parsed) ? null : parsed;
            };

            this.currentStats = {
                open: safeParse(latest?.open),
                high: safeParse(latest?.high),
                low: safeParse(latest?.low),
                close: safeParse(latest?.close),
                volume: safeParse(latest?.volume)
            };

            // 计算涨跌
            const closePrice = this.currentStats.close;
            const prevClose = safeParse(previous?.close);

            if (closePrice !== null && prevClose !== null && prevClose !== 0) {
                this.priceChange = closePrice - prevClose;
                this.priceChangePercent = (this.priceChange / prevClose) * 100;
            } else {
                this.priceChange = null;
                this.priceChangePercent = null;
            }

            // 日期范围
            this.dateRange = {
                start: this.chartData[0]?.date ? this.formatDate(this.chartData[0].date) : '',
                end: latest?.date ? this.formatDate(latest.date) : ''
            };
        },

        /**
         * 格式化价格
         */
        formatPrice(price) {
            if (price === null || price === undefined || isNaN(price)) return '-';
            const numPrice = parseFloat(price);
            if (numPrice >= 1000) {
                return numPrice.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
            }
            if (numPrice >= 10) {
                return numPrice.toFixed(2);
            }
            return numPrice.toFixed(4);
        },

        /**
         * 格式化成交量
         */
        formatVolume(volume) {
            if (volume === null || volume === undefined || isNaN(volume)) return '-';
            const numVolume = parseFloat(volume);

            if (numVolume >= 100000000) {
                return (numVolume / 100000000).toFixed(2) + '亿';
            }
            if (numVolume >= 10000) {
                return (numVolume / 10000).toFixed(2) + '万';
            }
            return numVolume.toLocaleString('zh-CN');
        },

        /**
         * 格式化百分比
         */
        formatPercent(value) {
            if (value === null || value === undefined || isNaN(value)) return '-';
            return value.toFixed(2) + '%';
        },

        /**
         * 格式化日期
         */
        formatDate(dateStr) {
            if (!dateStr) return '-';
            const date = new Date(dateStr);
            return date.toLocaleDateString('zh-CN', {
                year: 'numeric',
                month: '2-digit',
                day: '2-digit'
            });
        },

        /**
         * 导出数据
         */
        exportData() {
            if (this.chartData.length === 0) {
                this.errorMessage = '没有数据可导出';
                setTimeout(() => this.errorMessage = '', 3000);
                return;
            }

            // 转换为CSV
            const headers = ['日期', '开盘价', '最高价', '最低价', '收盘价', '成交量'];
            const rows = this.chartData.map(item => [
                this.formatDate(item.date),
                item.open,
                item.high,
                item.low,
                item.close,
                item.volume
            ]);

            let csv = headers.join(',') + '\n';
            rows.forEach(row => {
                csv += row.join(',') + '\n';
            });

            // 创建下载链接 - 文件名包含周期信息
            const periodNames = {
                '5min': '5分钟',
                '15min': '15分钟',
                '30min': '30分钟',
                '1h': '1小时',
                '4h': '4小时',
                'daily': '日线',
                'weekly': '周线',
                'monthly': '月线',
                'yearly': '年线'
            };
            const periodName = periodNames[this.selectedPeriod] || '日线';
            const filename = `${this.selectedSymbol}_${periodName}_${this.startDate}_${this.endDate}.csv`;

            const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
            const link = document.createElement('a');
            const url = URL.createObjectURL(blob);

            link.setAttribute('href', url);
            link.setAttribute('download', filename);
            link.style.visibility = 'hidden';
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        }
    };
}
