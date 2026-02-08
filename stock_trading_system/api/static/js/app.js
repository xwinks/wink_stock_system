/**
 * Stock Trading System Dashboard Application
 * Powered by Alpine.js and TradingView Lightweight Charts
 */

function dashboard() {
    return {
        // State
        isOnline: true,
        loading: false,
        selectedMarket: 'a_stock',
        symbolInput: '',
        selectedSymbol: '',
        startDate: getDefaultStartDate(),
        endDate: getDefaultEndDate(),
        stockList: [],
        chartData: [],
        chartType: 'candlestick',
        errorMessage: '',
        stats: null,

        // Chart instance
        chart: null,
        candlestickSeries: null,
        volumeSeries: null,

        /**
         * Initialize dashboard
         */
        async init() {
            // Check API health
            await this.checkHealth();

            // Load initial stock list
            await this.loadStockList();
        },

        /**
         * Check API health status
         */
        async checkHealth() {
            try {
                const response = await fetch('/health');
                this.isOnline = response.ok;
            } catch (error) {
                console.error('Health check failed:', error);
                this.isOnline = false;
            }
        },

        /**
         * Load stock list for selected market
         */
        async loadStockList() {
            try {
                this.loading = true;
                this.errorMessage = '';

                const response = await fetch(`/api/data/stocks?market=${this.selectedMarket}`);

                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }

                const data = await response.json();
                this.stockList = data || [];

                console.log(`Loaded ${this.stockList.length} stocks for ${this.selectedMarket}`);
            } catch (error) {
                console.error('Failed to load stock list:', error);
                this.errorMessage = `Failed to load stock list: ${error.message}`;
                this.stockList = [];
            } finally {
                this.loading = false;
            }
        },

        /**
         * Handle market change
         */
        async onMarketChange() {
            await this.loadStockList();
            this.clearChart();
        },

        /**
         * Search for a symbol
         */
        async searchSymbol() {
            if (!this.symbolInput.trim()) {
                this.errorMessage = 'Please enter a symbol';
                return;
            }

            await this.selectStock(this.symbolInput.trim());
        },

        /**
         * Select a stock and load its data
         */
        async selectStock(symbol) {
            try {
                this.loading = true;
                this.errorMessage = '';
                this.selectedSymbol = symbol;

                const startDate = this.startDate || getDefaultStartDate();
                const endDate = this.endDate || getDefaultEndDate();

                const url = `/api/data/daily/${symbol}?market=${this.selectedMarket}&start_date=${startDate}&end_date=${endDate}`;
                const response = await fetch(url);

                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }

                const data = await response.json();

                console.log('API Response data:', data);
                if (data && data.length > 0) {
                    console.log('First data item:', data[0]);
                    console.log('Date field:', data[0].date);
                    console.log('Date type:', typeof data[0].date);

                    // Test date conversion
                    const testTimestamp = this.parseDateToTimestamp(data[0].date);
                    console.log('Test timestamp conversion:', data[0].date, '->', testTimestamp);
                }

                if (!data || data.length === 0) {
                    throw new Error('No data available for this symbol');
                }

                // Process data for chart
                this.chartData = this.processChartData(data);

                // Calculate statistics
                this.calculateStats(data);

                // Render chart
                this.renderChart();

                console.log(`Loaded ${data.length} data points for ${symbol}`);
            } catch (error) {
                console.error('Failed to load stock data:', error);
                this.errorMessage = `Failed to load data for ${symbol}: ${error.message}`;
                this.clearChart();
            } finally {
                this.loading = false;
            }
        },

        /**
         * Parse date to Unix timestamp (seconds)
         */
        parseDateToTimestamp(dateStr) {
            if (!dateStr) return null;

            // Try direct parsing first
            let date = new Date(dateStr);
            let timestamp = date.getTime() / 1000;

            // If failed, try other formats
            if (isNaN(timestamp)) {
                // Try format: YYYY-MM-DD
                if (typeof dateStr === 'string' && dateStr.match(/^\d{4}-\d{2}-\d{2}$/)) {
                    const parts = dateStr.split('-');
                    date = new Date(parts[0], parts[1] - 1, parts[2]);
                    timestamp = date.getTime() / 1000;
                }
                // Try format: YYYYMMDD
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
         * Process API data for chart
         */
        processChartData(data) {
            const processed = [];

            for (let i = 0; i < data.length; i++) {
                const item = data[i];
                const time = this.parseDateToTimestamp(item.date);

                // Skip invalid dates
                if (!time || isNaN(time)) {
                    console.warn('Invalid date:', item.date, 'at index', i);
                    continue;
                }

                processed.push({
                    time: time,
                    open: parseFloat(item.open) || 0,
                    high: parseFloat(item.high) || 0,
                    low: parseFloat(item.low) || 0,
                    close: parseFloat(item.close) || 0,
                    value: parseFloat(item.volume) || 0,
                    color: this.getVolumeColor(item.open, item.close)
                });
            }

            console.log('Processed', processed.length, 'data points from', data.length, 'raw records');
            console.log('Sample processed data:', processed.slice(0, 3));

            return processed;
        },

        /**
         * Get volume color based on price movement
         */
        getVolumeColor(open, close) {
            return parseFloat(close) >= parseFloat(open) ? 'rgba(38, 166, 154, 0.5)' : 'rgba(239, 83, 80, 0.5)';
        },

        /**
         * Calculate statistics from data
         */
        calculateStats(data) {
            if (!data || data.length === 0) {
                this.stats = {
                    open: null,
                    high: null,
                    low: null,
                    close: null,
                    volume: null
                };
                return;
            }

            const latest = data[data.length - 1];

            // Safe parse function
            const safeParse = (value) => {
                const parsed = parseFloat(value);
                return isNaN(parsed) ? null : parsed;
            };

            this.stats = {
                open: safeParse(latest?.open),
                high: safeParse(latest?.high),
                low: safeParse(latest?.low),
                close: safeParse(latest?.close),
                volume: safeParse(latest?.volume)
            };
        },

        /**
         * Render chart using TradingView Lightweight Charts
         */
        renderChart() {
            const container = document.getElementById('chart-container');
            if (!container) {
                console.error('Chart container not found');
                return;
            }

            // Check if LightweightCharts is loaded
            if (typeof LightweightCharts === 'undefined') {
                console.error('LightweightCharts is not loaded');
                this.errorMessage = '图表库未加载，请刷新页面';
                return;
            }

            // Clear existing chart
            if (this.chart) {
                this.chart.remove();
                this.chart = null;
            }
            container.innerHTML = '';

            // Create new chart
            try {
                this.chart = LightweightCharts.createChart(container, {
                    width: container.clientWidth || 800, // 提供默认宽度
                    height: 500,
                    layout: {
                        background: { color: '#1a1a2e' },
                        textColor: '#d1d4dc',
                    },
                    grid: {
                        vertLines: { color: 'rgba(42, 46, 57, 0.5)' },
                        horzLines: { color: 'rgba(42, 46, 57, 0.5)' },
                    },
                    crosshair: {
                        mode: LightweightCharts.CrosshairMode.Normal,
                    },
                    rightPriceScale: {
                        borderColor: 'rgba(197, 203, 206, 0.8)',
                    },
                    timeScale: {
                        borderColor: 'rgba(197, 203, 206, 0.8)',
                        timeVisible: true,
                        secondsVisible: false,
                    },
                });

                // Add candlestick series
                if (this.chartType === 'candlestick') {
                    this.candlestickSeries = this.chart.addCandlestickSeries({
                        upColor: 'rgba(38, 166, 154, 1)',
                        downColor: 'rgba(239, 83, 80, 1)',
                        borderDownColor: 'rgba(239, 83, 80, 1)',
                        borderUpColor: 'rgba(38, 166, 154, 1)',
                        wickDownColor: 'rgba(239, 83, 80, 1)',
                        wickUpColor: 'rgba(38, 166, 154, 1)',
                    });

                    const candlestickData = this.chartData.map(item => ({
                        time: item.time,
                        open: item.open,
                        high: item.high,
                        low: item.low,
                        close: item.close
                    }));

                    this.candlestickSeries.setData(candlestickData);
                }

                // Add volume series
                this.volumeSeries = this.chart.addHistogramSeries({
                    color: 'rgba(76, 175, 80, 0.5)',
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

                const volumeData = this.chartData.map(item => ({
                    time: item.time,
                    value: item.value,
                    color: item.color
                }));

                this.volumeSeries.setData(volumeData);

                // Fit content
                this.chart.timeScale().fitContent();

                console.log('Chart rendered successfully');

                // 添加 ResizeObserver 监听容器大小变化
                if (typeof ResizeObserver !== 'undefined') {
                    const resizeObserver = new ResizeObserver((entries) => {
                        for (let entry of entries) {
                            const { width, height } = entry.contentRect;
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
                }
            } catch (error) {
                console.error('Failed to render chart:', error);
                this.errorMessage = `图表渲染失败: ${error.message}`;
            }

            // Handle resize
            window.addEventListener('resize', () => {
                if (this.chart) {
                    this.chart.applyOptions({
                        width: container.clientWidth,
                    });
                }
            });
        },

        /**
         * Toggle chart type
         */
        toggleChartType() {
            this.chartType = this.chartType === 'candlestick' ? 'line' : 'candlestick';
            if (this.chartData.length > 0) {
                this.renderChart();
            }
        },

        /**
         * Clear chart
         */
        clearChart() {
            if (this.chart) {
                this.chart.remove();
                this.chart = null;
            }
            this.chartData = [];
            this.stats = null;
        },

        /**
         * Format price
         */
        formatPrice(price) {
            if (price === null || price === undefined || isNaN(price)) return '-';
            const numPrice = parseFloat(price);
            return numPrice.toFixed(2);
        },

        /**
         * Format volume
         */
        formatVolume(volume) {
            if (volume === null || volume === undefined || isNaN(volume)) return '-';
            const numVolume = parseFloat(volume);

            if (numVolume >= 100000000) {
                return (numVolume / 100000000).toFixed(2) + '亿';
            } else if (numVolume >= 10000) {
                return (numVolume / 10000).toFixed(2) + '万';
            }
            return numVolume.toLocaleString('zh-CN');
        }
    };
}

/**
 * Get default start date (1 year ago)
 */
function getDefaultStartDate() {
    const date = new Date();
    date.setFullYear(date.getFullYear() - 1);
    return date.toISOString().split('T')[0];
}

/**
 * Get default end date (today)
 */
function getDefaultEndDate() {
    const date = new Date();
    return date.toISOString().split('T')[0];
}

// Make Alpine component available globally
document.addEventListener('alpine:init', () => {
    Alpine.data('dashboard', dashboard);
});
