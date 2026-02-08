/**
 * Notes Sidebar Component
 * 笔记侧边栏组件 - 支持日期-based的笔记条目、交易记录、持仓管理
 */

function notesSidebar() {
    return {
        // 侧边栏状态
        showSidebar: true,
        activeTab: 'notes',  // 'notes', 'transactions', 'positions'

        // 笔记相关 - 新的日期-based条目系统
        stockNotes: [],  // 股票笔记列表
        globalNotesList: [],  // 全局笔记列表
        currentNote: null,  // 当前编辑的笔记
        isEditing: false,  // 是否处于编辑模式
        editMode: false,  // 编辑/预览切换
        showNewNoteForm: false,  // 显示新建笔记表单

        // 新建笔记表单
        newNote: {
            title: '',
            content: '',
            tags: []
        },

        // 交易记录相关
        transactions: [],
        newTransaction: {
            date: new Date().toISOString().split('T')[0],
            type: 'buy',
            price: '',
            quantity: '',
            notes: ''
        },

        // 持仓记录相关
        positions: [],
        newPosition: {
            symbol: '',
            quantity: '',
            avg_cost: '',
            current_price: '',
            notes: ''
        },

        // 当前选中的股票（从主组件获取）
        currentMarket: 'a_stock',
        currentSymbol: null,

        // 提示消息
        toastMessage: '',
        toastType: 'success',  // 'success', 'error', 'info'
        toastTimeout: null,

        /**
         * 初始化
         */
        async init() {
            console.log('Notes Sidebar initialized');
            // 加载全局笔记
            await this.loadGlobalNotes();
        },

        /**
         * 切换侧边栏显示
         */
        toggleSidebar() {
            this.showSidebar = !this.showSidebar;
        },

        /**
         * 切换标签页
         */
        switchTab(tab) {
            this.activeTab = tab;
            // 切换到交易或持仓标签时，自动加载数据
            if (tab === 'transactions' && this.currentSymbol) {
                this.loadTransactions(this.currentMarket, this.currentSymbol);
            } else if (tab === 'positions') {
                this.loadPositions();
            }
        },

        // ==================== 笔记相关方法 ====================

        /**
         * 加载股票笔记列表
         */
        async loadNotes(market, symbol) {
            this.currentMarket = market;
            this.currentSymbol = symbol;

            if (!symbol) {
                this.stockNotes = [];
                return;
            }

            try {
                const response = await fetch(`/api/notes/stocks/${market}/${symbol}`);
                if (response.ok) {
                    this.stockNotes = await response.json();
                    console.log(`Loaded ${this.stockNotes.length} notes for ${market}/${symbol}`);
                } else {
                    console.error('Failed to load notes:', response.status);
                    this.showToast('加载笔记失败', 'error');
                }
            } catch (error) {
                console.error('Error loading notes:', error);
                this.showToast('加载笔记失败: ' + error.message, 'error');
            }
        },

        /**
         * 加载全局笔记列表
         */
        async loadGlobalNotes() {
            try {
                const response = await fetch('/api/notes/global');
                if (response.ok) {
                    this.globalNotesList = await response.json();
                    console.log(`Loaded ${this.globalNotesList.length} global notes`);
                }
            } catch (error) {
                console.error('Error loading global notes:', error);
            }
        },

        /**
         * 显示新建笔记表单
         */
        showNewNote() {
            this.newNote = {
                title: '',
                content: '',
                tags: []
            };
            this.showNewNoteForm = true;
            this.isEditing = false;
            this.editMode = true;
        },

        /**
         * 取消新建/编辑笔记
         */
        cancelNote() {
            this.showNewNoteForm = false;
            this.currentNote = null;
            this.isEditing = false;
            this.editMode = false;
            this.newNote = {
                title: '',
                content: '',
                tags: []
            };
        },

        /**
         * 创建新笔记
         */
        async createNote() {
            if (!this.newNote.content.trim()) {
                this.showToast('请输入笔记内容', 'error');
                return;
            }

            try {
                // 处理标签：将逗号分隔的字符串转换为数组
                const tags = this.newNote.tags
                    ? this.newNote.tags.split(',').map(t => t.trim()).filter(t => t)
                    : [];

                const noteData = {
                    title: this.newNote.title,
                    content: this.newNote.content,
                    tags: tags
                };

                const url = this.currentSymbol
                    ? `/api/notes/stocks/${this.currentMarket}/${this.currentSymbol}`
                    : '/api/notes/global';

                const response = await fetch(url, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(noteData)
                });

                if (response.ok) {
                    const note = await response.json();
                    if (this.currentSymbol) {
                        this.stockNotes.unshift(note);
                    } else {
                        this.globalNotesList.unshift(note);
                    }
                    this.showToast('笔记已创建', 'success');
                    this.cancelNote();
                    console.log('Note created:', note);
                } else {
                    const error = await response.json();
                    this.showToast('创建失败: ' + (error.detail || '未知错误'), 'error');
                }
            } catch (error) {
                console.error('Error creating note:', error);
                this.showToast('创建失败: ' + error.message, 'error');
            }
        },

        /**
         * 编辑笔记
         */
        editNote(note) {
            this.currentNote = note;
            this.newNote = {
                title: note.title || '',
                content: note.content || '',
                // 将标签数组转换为逗号分隔的字符串用于显示
                tags: note.tags && note.tags.length > 0 ? note.tags.join(', ') : ''
            };
            this.showNewNoteForm = true;
            this.isEditing = true;
            this.editMode = true;
        },

        /**
         * 更新笔记
         */
        async updateNote() {
            if (!this.currentNote || !this.newNote.content.trim()) {
                this.showToast('请输入笔记内容', 'error');
                return;
            }

            try {
                // 处理标签：将逗号分隔的字符串转换为数组
                const tags = this.newNote.tags
                    ? this.newNote.tags.split(',').map(t => t.trim()).filter(t => t)
                    : [];

                const noteData = {
                    title: this.newNote.title,
                    content: this.newNote.content,
                    tags: tags
                };

                const url = this.currentSymbol
                    ? `/api/notes/stocks/${this.currentMarket}/${this.currentSymbol}/${this.currentNote.id}`
                    : `/api/notes/global/${this.currentNote.id}`;

                const response = await fetch(url, {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(noteData)
                });

                if (response.ok) {
                    const updatedNote = await response.json();
                    // 更新本地列表
                    if (this.currentSymbol) {
                        const index = this.stockNotes.findIndex(n => n.id === this.currentNote.id);
                        if (index !== -1) {
                            this.stockNotes[index] = updatedNote;
                        }
                    } else {
                        const index = this.globalNotesList.findIndex(n => n.id === this.currentNote.id);
                        if (index !== -1) {
                            this.globalNotesList[index] = updatedNote;
                        }
                    }
                    this.showToast('笔记已更新', 'success');
                    this.cancelNote();
                    console.log('Note updated:', updatedNote);
                } else {
                    const error = await response.json();
                    this.showToast('更新失败: ' + (error.detail || '未知错误'), 'error');
                }
            } catch (error) {
                console.error('Error updating note:', error);
                this.showToast('更新失败: ' + error.message, 'error');
            }
        },

        /**
         * 删除笔记
         */
        async deleteNote(noteId) {
            if (!confirm('确定要删除这条笔记吗？')) {
                return;
            }

            try {
                const url = this.currentSymbol
                    ? `/api/notes/stocks/${this.currentMarket}/${this.currentSymbol}/${noteId}`
                    : `/api/notes/global/${noteId}`;

                const response = await fetch(url, {
                    method: 'DELETE'
                });

                if (response.ok) {
                    if (this.currentSymbol) {
                        this.stockNotes = this.stockNotes.filter(n => n.id !== noteId);
                    } else {
                        this.globalNotesList = this.globalNotesList.filter(n => n.id !== noteId);
                    }
                    this.showToast('笔记已删除', 'success');
                    console.log('Note deleted:', noteId);
                } else {
                    const error = await response.json();
                    this.showToast('删除失败: ' + (error.detail || '未知错误'), 'error');
                }
            } catch (error) {
                console.error('Error deleting note:', error);
                this.showToast('删除失败: ' + error.message, 'error');
            }
        },

        /**
         * 切换笔记展开/折叠
         */
        toggleNoteExpand(note) {
            note.expanded = !note.expanded;
        },

        /**
         * 获取笔记预览文本（前100个字符）
         */
        getNotePreview(content) {
            if (!content) return '';
            return content.length > 100 ? content.substring(0, 100) + '...' : content;
        },

        /**
         * 渲染Markdown（使用marked.js）
         */
        renderMarkdown(markdown) {
            if (typeof marked !== 'undefined') {
                return marked.parse(markdown);
            }
            // 简单的fallback：保留换行
            return markdown.replace(/\n/g, '<br>');
        },

        /**
         * 格式化标签显示
         */
        formatTags(tags) {
            if (!tags || tags.length === 0) return '';
            return tags.map(tag => `<span class="bg-blue-600/30 text-blue-300 px-2 py-1 rounded text-xs">${tag}</span>`).join(' ');
        },

        // ==================== 交易记录相关方法 ====================

        /**
         * 加载交易记录
         */
        async loadTransactions(market, symbol) {
            this.currentMarket = market;
            this.currentSymbol = symbol;

            if (!symbol) {
                this.transactions = [];
                return;
            }

            try {
                const response = await fetch(`/api/trading/transactions/${market}/${symbol}`);
                if (response.ok) {
                    this.transactions = await response.json();
                    console.log(`Loaded ${this.transactions.length} transactions for ${market}/${symbol}`);
                } else {
                    console.error('Failed to load transactions:', response.status);
                    this.showToast('加载交易记录失败', 'error');
                }
            } catch (error) {
                console.error('Error loading transactions:', error);
                this.showToast('加载交易记录失败: ' + error.message, 'error');
            }
        },

        /**
         * 添加交易记录
         */
        async addTransaction() {
            // 验证输入
            if (!this.newTransaction.date || !this.newTransaction.price || !this.newTransaction.quantity) {
                this.showToast('请填写完整的交易信息', 'error');
                return;
            }

            const price = parseFloat(this.newTransaction.price);
            const quantity = parseInt(this.newTransaction.quantity);

            if (isNaN(price) || isNaN(quantity) || price <= 0 || quantity <= 0) {
                this.showToast('价格和数量必须为正数', 'error');
                return;
            }

            try {
                const transactionData = {
                    date: new Date(this.newTransaction.date).toISOString(),
                    symbol: this.currentSymbol,
                    market: this.currentMarket,
                    type: this.newTransaction.type,
                    price: price,
                    quantity: quantity,
                    notes: this.newTransaction.notes
                };

                const response = await fetch('/api/trading/transactions', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(transactionData)
                });

                if (response.ok) {
                    const transaction = await response.json();
                    this.transactions.push(transaction);
                    this.showToast('交易记录已添加', 'success');
                    // 重置表单
                    this.newTransaction = {
                        date: new Date().toISOString().split('T')[0],
                        type: 'buy',
                        price: '',
                        quantity: '',
                        notes: ''
                    };
                    console.log('Transaction added:', transaction);
                } else {
                    const error = await response.json();
                    this.showToast('添加失败: ' + (error.detail || '未知错误'), 'error');
                }
            } catch (error) {
                console.error('Error adding transaction:', error);
                this.showToast('添加失败: ' + error.message, 'error');
            }
        },

        /**
         * 删除交易记录
         */
        async deleteTransaction(transactionId) {
            if (!confirm('确定要删除这条交易记录吗？')) {
                return;
            }

            try {
                const response = await fetch(`/api/trading/transactions/${transactionId}`, {
                    method: 'DELETE'
                });

                if (response.ok) {
                    this.transactions = this.transactions.filter(t => t.id !== transactionId);
                    this.showToast('交易记录已删除', 'success');
                    console.log('Transaction deleted:', transactionId);
                } else {
                    const error = await response.json();
                    this.showToast('删除失败: ' + (error.detail || '未知错误'), 'error');
                }
            } catch (error) {
                console.error('Error deleting transaction:', error);
                this.showToast('删除失败: ' + error.message, 'error');
            }
        },

        /**
         * 格式化交易类型显示
         */
        formatTransactionType(type) {
            return type === 'buy' ? '买入' : '卖出';
        },

        /**
         * 格式化金额
         */
        formatAmount(amount) {
            if (!amount) return '-';
            return parseFloat(amount).toLocaleString('zh-CN', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });
        },

        // ==================== 持仓记录相关方法 ====================

        /**
         * 加载持仓记录
         */
        async loadPositions() {
            try {
                const response = await fetch('/api/trading/positions');
                if (response.ok) {
                    this.positions = await response.json();
                    console.log(`Loaded ${this.positions.length} positions`);
                } else {
                    console.error('Failed to load positions:', response.status);
                    this.showToast('加载持仓记录失败', 'error');
                }
            } catch (error) {
                console.error('Error loading positions:', error);
                this.showToast('加载持仓记录失败: ' + error.message, 'error');
            }
        },

        /**
         * 添加或更新持仓
         */
        async addPosition() {
            // 验证输入
            if (!this.newPosition.symbol || !this.newPosition.quantity || !this.newPosition.avg_cost) {
                this.showToast('请填写完整的持仓信息', 'error');
                return;
            }

            const quantity = parseInt(this.newPosition.quantity);
            const avgCost = parseFloat(this.newPosition.avg_cost);
            const currentPrice = this.newPosition.current_price ? parseFloat(this.newPosition.current_price) : 0;

            if (isNaN(quantity) || isNaN(avgCost) || quantity < 0 || avgCost < 0) {
                this.showToast('数量和成本必须为非负数', 'error');
                return;
            }

            try {
                const positionData = {
                    symbol: this.newPosition.symbol,
                    market: this.currentMarket,
                    quantity: quantity,
                    avg_cost: avgCost,
                    current_price: currentPrice,
                    notes: this.newPosition.notes
                };

                const response = await fetch('/api/trading/positions', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(positionData)
                });

                if (response.ok) {
                    const position = await response.json();
                    // 检查是否已存在（更新）
                    const existingIndex = this.positions.findIndex(
                        p => p.symbol === position.symbol && p.market === position.market
                    );
                    if (existingIndex >= 0) {
                        this.positions[existingIndex] = position;
                    } else {
                        this.positions.push(position);
                    }
                    this.showToast('持仓记录已保存', 'success');
                    // 重置表单
                    this.newPosition = {
                        symbol: '',
                        quantity: '',
                        avg_cost: '',
                        current_price: '',
                        notes: ''
                    };
                    console.log('Position saved:', position);
                } else {
                    const error = await response.json();
                    this.showToast('保存失败: ' + (error.detail || '未知错误'), 'error');
                }
            } catch (error) {
                console.error('Error saving position:', error);
                this.showToast('保存失败: ' + error.message, 'error');
            }
        },

        /**
         * 删除持仓记录
         */
        async deletePosition(positionId) {
            if (!confirm('确定要删除这条持仓记录吗？')) {
                return;
            }

            try {
                const response = await fetch(`/api/trading/positions/${positionId}`, {
                    method: 'DELETE'
                });

                if (response.ok) {
                    this.positions = this.positions.filter(p => p.id !== positionId);
                    this.showToast('持仓记录已删除', 'success');
                    console.log('Position deleted:', positionId);
                } else {
                    const error = await response.json();
                    this.showToast('删除失败: ' + (error.detail || '未知错误'), 'error');
                }
            } catch (error) {
                console.error('Error deleting position:', error);
                this.showToast('删除失败: ' + error.message, 'error');
            }
        },

        /**
         * 计算持仓盈亏
         */
        calculateProfitLoss(position) {
            if (!position.current_price || position.current_price === 0) {
                return { profit: 0, profitPercent: 0 };
            }
            const profit = (position.current_price - position.avg_cost) * position.quantity;
            const profitPercent = ((position.current_price - position.avg_cost) / position.avg_cost) * 100;
            return {
                profit: profit,
                profitPercent: profitPercent
            };
        },

        /**
         * 获取盈亏样式类
         */
        getProfitClass(value) {
            return value >= 0 ? 'text-green-400' : 'text-red-400';
        },

        // ==================== 通用方法 ====================

        /**
         * 显示提示消息
         */
        showToast(message, type = 'info') {
            this.toastMessage = message;
            this.toastType = type;

            // 清除之前的定时器
            if (this.toastTimeout) {
                clearTimeout(this.toastTimeout);
            }

            // 3秒后自动隐藏
            this.toastTimeout = setTimeout(() => {
                this.toastMessage = '';
            }, 3000);
        },

        /**
         * 格式化日期时间
         */
        formatDateTime(dateStr) {
            if (!dateStr) return '-';
            const date = new Date(dateStr);
            return date.toLocaleString('zh-CN', {
                year: 'numeric',
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit'
            });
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
        }
    };
}
