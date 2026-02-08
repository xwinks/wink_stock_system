/**
 * Backtest Viewer - 策略回测查看器
 * 运行策略回测并展示结果
 */

function backtestViewer() {
    return {
        isOnline: true,
        running: false,
        errorMessage: '',
        settings: {
            market: 'a_stock',
            symbol: '000001',
            strategy: 'MACDStrategy',
            startDate: new Date(Date.now() - 365 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
            endDate: new Date().toISOString().split('T')[0],
            initialCapital: 100000,
            commissionRate: 0.03
        },
        results: null,
        trades: [],
        equityCurve: [],
        _resizeObserver: null,

        async init() {
            console.log('Backtest Viewer initialized');
            this.setDefaultDates();
            this.checkURLParams();
            await this.$nextTick();

            // 设置 ResizeObserver 监听容器尺寸变化
            const container = document.querySelector('.chart-container');
            if (container) {
                this._resizeObserver = new ResizeObserver(() => {
                    if (this.equityCurve.length > 0) {
                        this.drawChart();
                    }
                });
                this._resizeObserver.observe(container);
            }
        },

        setDefaultDates() {
            const end = new Date();
            const start = new Date();
            start.setDate(start.getDate() - 365);
            this.settings.endDate = end.toISOString().split('T')[0];
            this.settings.startDate = start.toISOString().split('T')[0];
        },

        checkURLParams() {
            const params = new URLSearchParams(window.location.search);
            if (params.get('symbol')) this.settings.symbol = params.get('symbol');
            if (params.get('market')) this.settings.market = params.get('market');
        },

        async runBacktest() {
            if (!this.settings.symbol) {
                this.errorMessage = '请输入股票代码';
                setTimeout(() => this.errorMessage = '', 3000);
                return;
            }

            this.running = true;
            this.errorMessage = '';
            this.results = null;
            this.trades = [];
            this.equityCurve = [];

            try {
                let symbol = this.settings.symbol;
                let params = {};
                
                if (this.settings.strategy === 'MACDStrategy') {
                    params = { fast_period: 12, slow_period: 26, signal_period: 9 };
                } else if (this.settings.strategy === 'MovingAverageStrategy') {
                    params = { short_period: 5, long_period: 20 };
                } else if (this.settings.strategy === 'BollingerBandsStrategy') {
                    params = { period: 20, std_dev: 2 };
                }

                const payload = {
                    strategy: this.settings.strategy,
                    symbol: symbol,
                    params: params,
                    start_date: this.settings.startDate,
                    end_date: this.settings.endDate,
                    initial_capital: parseFloat(this.settings.initialCapital)
                };

                const response = await fetch('/api/backtest/run', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });

                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.detail || '请求失败');
                }

                const data = await response.json();
                this.results = data;

                if (data.trades && Array.isArray(data.trades)) {
                    this.trades = data.trades;
                }

                if (data.equity_curve && Array.isArray(data.equity_curve)) {
                    this.equityCurve = data.equity_curve;
                    console.log('Loaded equity curve:', this.equityCurve.length, 'points');
                    
                    await this.$nextTick();
                    setTimeout(() => {
                        this.drawChart();
                    }, 100);
                }

            } catch (error) {
                console.error('Backtest failed:', error);
                this.errorMessage = `回测失败: ${error.message}`;
                setTimeout(() => this.errorMessage = '', 5000);
            } finally {
                this.running = false;
            }
        },

        drawChart() {
            const canvas = document.getElementById('equity-chart');
            if (!canvas) {
                console.error('Canvas not found');
                return;
            }

            const container = canvas.parentElement;
            const containerWidth = container.clientWidth;
            const containerHeight = container.clientHeight;
            
            console.log('Container size:', containerWidth, 'x', containerHeight);

            const ctx = canvas.getContext('2d');
            const dpr = window.devicePixelRatio || 1;
            
            // 设置 canvas 的实际像素尺寸
            canvas.width = containerWidth * dpr;
            canvas.height = containerHeight * dpr;
            
            // 重置变换矩阵并设置缩放
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            
            const padding = { top: 40, right: 20, bottom: 40, left: 80 };
            const chartWidth = containerWidth - padding.left - padding.right;
            const chartHeight = containerHeight - padding.top - padding.bottom;

            // 清空画布
            ctx.clearRect(0, 0, containerWidth, containerHeight);

            if (this.equityCurve.length === 0) {
                ctx.fillStyle = '#9ca3af';
                ctx.font = '16px sans-serif';
                ctx.textAlign = 'center';
                ctx.fillText('暂无数据', containerWidth / 2, containerHeight / 2);
                return;
            }

            // 提取数据并转换为时间戳
            const data = this.equityCurve.map(d => ({
                date: d.date,
                timestamp: new Date(d.date).getTime(),
                value: parseFloat(d.equity)
            }));

            // 计算时间范围
            const minTime = data[0].timestamp;
            const maxTime = data[data.length - 1].timestamp;
            const timeRange = maxTime - minTime || 1;

            // 计算数值范围
            const values = data.map(d => d.value);
            const minVal = Math.min(...values);
            const maxVal = Math.max(...values);
            const valueRange = maxVal - minVal || 1;
            const paddedMin = minVal - valueRange * 0.1;
            const paddedMax = maxVal + valueRange * 0.1;
            const paddedRange = paddedMax - paddedMin;

            // 绘制背景网格
            ctx.strokeStyle = 'rgba(75, 85, 99, 0.3)';
            ctx.lineWidth = 1;

            // 水平网格线（固定5条）
            for (let i = 0; i <= 5; i++) {
                const y = padding.top + (chartHeight / 5) * i;
                ctx.beginPath();
                ctx.moveTo(padding.left, y);
                ctx.lineTo(containerWidth - padding.right, y);
                ctx.stroke();
            }

            // 垂直网格线（固定6条）
            for (let i = 0; i <= 6; i++) {
                const x = padding.left + (chartWidth / 6) * i;
                ctx.beginPath();
                ctx.moveTo(x, padding.top);
                ctx.lineTo(x, containerHeight - padding.bottom);
                ctx.stroke();
            }

            // 绘制 Y 轴标签
            ctx.fillStyle = '#9ca3af';
            ctx.font = '12px sans-serif';
            ctx.textAlign = 'right';
            ctx.textBaseline = 'middle';

            for (let i = 0; i <= 5; i++) {
                const value = paddedMax - (paddedRange / 5) * i;
                const y = padding.top + (chartHeight / 5) * i;
                ctx.fillText('¥' + value.toLocaleString('zh-CN', { maximumFractionDigits: 0 }), padding.left - 10, y);
            }

            // 绘制 X 轴标签
            ctx.textAlign = 'center';
            ctx.textBaseline = 'top';

            for (let i = 0; i <= 6; i++) {
                const timestamp = minTime + (timeRange / 6) * i;
                const date = new Date(timestamp);
                const x = padding.left + (chartWidth / 6) * i;
                
                let dateStr;
                if (timeRange > 365 * 24 * 60 * 60 * 1000) {
                    dateStr = date.toISOString().substring(0, 7);
                } else {
                    dateStr = date.toISOString().substring(5, 10);
                }
                
                ctx.fillText(dateStr, x, containerHeight - padding.bottom + 10);
            }

            // 绘制填充区域
            ctx.beginPath();
            ctx.moveTo(padding.left, containerHeight - padding.bottom);

            for (let i = 0; i < data.length; i++) {
                const x = padding.left + ((data[i].timestamp - minTime) / timeRange) * chartWidth;
                const y = padding.top + chartHeight - ((data[i].value - paddedMin) / paddedRange) * chartHeight;
                ctx.lineTo(x, y);
            }

            ctx.lineTo(padding.left + chartWidth, containerHeight - padding.bottom);
            ctx.closePath();

            const gradient = ctx.createLinearGradient(0, padding.top, 0, containerHeight - padding.bottom);
            gradient.addColorStop(0, 'rgba(59, 130, 246, 0.3)');
            gradient.addColorStop(1, 'rgba(59, 130, 246, 0.05)');
            ctx.fillStyle = gradient;
            ctx.fill();

            // 绘制折线
            ctx.beginPath();
            ctx.strokeStyle = '#3b82f6';
            ctx.lineWidth = 2;
            ctx.lineJoin = 'round';

            for (let i = 0; i < data.length; i++) {
                const x = padding.left + ((data[i].timestamp - minTime) / timeRange) * chartWidth;
                const y = padding.top + chartHeight - ((data[i].value - paddedMin) / paddedRange) * chartHeight;
                
                if (i === 0) {
                    ctx.moveTo(x, y);
                } else {
                    ctx.lineTo(x, y);
                }
            }
            ctx.stroke();

            // 绘制起点和终点标记
            const startX = padding.left;
            const startY = padding.top + chartHeight - ((data[0].value - paddedMin) / paddedRange) * chartHeight;
            const endX = padding.left + chartWidth;
            const endY = padding.top + chartHeight - ((data[data.length - 1].value - paddedMin) / paddedRange) * chartHeight;

            ctx.fillStyle = '#3b82f6';
            ctx.beginPath();
            ctx.arc(startX, startY, 4, 0, Math.PI * 2);
            ctx.fill();

            ctx.beginPath();
            ctx.arc(endX, endY, 4, 0, Math.PI * 2);
            ctx.fill();

            console.log('✓ Chart drawn successfully, canvas size:', canvas.width, 'x', canvas.height);
        },

        loadTemplate(template) {
            switch (template) {
                case 'ma_crossover':
                    this.settings.strategy = 'MovingAverageStrategy';
                    this.settings.symbol = '000001';
                    this.settings.market = 'a_stock';
                    break;
                case 'macd_default':
                    this.settings.strategy = 'MACDStrategy';
                    this.settings.symbol = '000001';
                    this.settings.market = 'a_stock';
                    break;
                case 'bollinger_default':
                    this.settings.strategy = 'BollingerBandsStrategy';
                    this.settings.symbol = '000001';
                    this.settings.market = 'a_stock';
                    break;
            }
        },

        formatPercent(value) {
            if (value === undefined || value === null || isNaN(value)) return '-';
            return value.toFixed(2) + '%';
        },

        formatNumber(value, decimals = 2) {
            if (value === undefined || value === null || isNaN(value)) return '-';
            return parseFloat(value).toFixed(decimals);
        },

        formatCurrency(value) {
            if (value === undefined || value === null || isNaN(value)) return '-';
            return '¥' + parseFloat(value).toLocaleString('zh-CN', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });
        },

        formatPrice(price) {
            if (isNaN(price)) return '-';
            const numPrice = parseFloat(price);
            if (numPrice >= 1000) {
                return numPrice.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
            }
            if (numPrice >= 10) {
                return numPrice.toFixed(2);
            }
            return numPrice.toFixed(4);
        },

        formatDate(dateStr) {
            if (!dateStr) return '-';
            const date = new Date(dateStr);
            return date.toLocaleDateString('zh-CN', {
                year: 'numeric',
                month: '2-digit',
                day: '2-digit'
            });
        }
    };
}
