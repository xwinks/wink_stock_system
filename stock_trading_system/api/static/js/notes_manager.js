/**
 * Notes Manager Component
 * 笔记管理组件 - 管理全局笔记和股票笔记
 */

function notesManager() {
    return {
        // 全局笔记数据
        globalNotes: [],

        // 股票笔记数据
        selectedMarket: 'a_stock',
        selectedSymbol: '',
        stockList: [],
        stockNotes: [],

        // 全局笔记表单
        globalNoteForm: {
            show: false,
            isEditing: false,
            editMode: true,
            id: null,
            title: '',
            date: '',
            content: '',
            tagsInput: '',
            tags: []
        },

        // 股票笔记表单
        stockNoteForm: {
            show: false,
            isEditing: false,
            editMode: true,
            id: null,
            title: '',
            date: '',
            content: '',
            tagsInput: '',
            tags: []
        },

        // 删除确认模态框
        deleteModal: {
            show: false,
            noteType: null, // 'global' or 'stock'
            noteId: null
        },

        // 提示消息
        toast: {
            show: false,
            message: '',
            type: 'success',
            timeout: null
        },

        /**
         * 初始化
         */
        async init() {
            console.log('Notes Manager initialized');
            // 设置默认日期为今天
            const today = new Date().toISOString().split('T')[0];
            this.globalNoteForm.date = today;
            this.stockNoteForm.date = today;

            // 检查 URL 参数
            const urlParams = new URLSearchParams(window.location.search);
            const urlSymbol = urlParams.get('symbol');
            const urlMarket = urlParams.get('market');

            // 加载数据
            await this.loadGlobalNotes();
            await this.loadStockList();

            // 如果 URL 中有 symbol 和 market 参数，自动选中该股票
            if (urlSymbol && urlMarket) {
                this.selectedMarket = urlMarket;
                this.selectedSymbol = urlSymbol;
                // 重新加载股票列表（如果市场不同）
                await this.loadStockList();
                // 自动加载该股票的笔记
                await this.loadStockNotes();
                console.log(`Auto-loaded notes for ${urlMarket}/${urlSymbol}`);
            }
        },

        /**
         * 加载全局笔记
         */
        async loadGlobalNotes() {
            try {
                const response = await fetch('/api/notes/global');
                if (response.ok) {
                    this.globalNotes = await response.json();
                    // 为每个笔记添加展开状态
                    this.globalNotes.forEach(note => {
                        note.expanded = false;
                    });
                    console.log(`Loaded ${this.globalNotes.length} global notes`);
                } else {
                    this.showToast('加载全局笔记失败', 'error');
                }
            } catch (error) {
                console.error('Error loading global notes:', error);
                this.showToast('加载全局笔记失败: ' + error.message, 'error');
            }
        },

        /**
         * 加载股票列表
         */
        async loadStockList() {
            try {
                const response = await fetch(`/api/data/stocks?market=${this.selectedMarket}`);
                if (response.ok) {
                    const data = await response.json();
                    this.stockList = data || [];
                    console.log(`Loaded ${this.stockList.length} stocks for ${this.selectedMarket}`);
                }
            } catch (error) {
                console.error('Error loading stock list:', error);
            }
        },

        /**
         * 加载股票笔记
         */
        async loadStockNotes() {
            if (!this.selectedSymbol) {
                this.stockNotes = [];
                return;
            }

            try {
                const response = await fetch(`/api/notes/stocks/${this.selectedMarket}/${this.selectedSymbol}`);
                if (response.ok) {
                    this.stockNotes = await response.json();
                    // 为每个笔记添加展开状态
                    this.stockNotes.forEach(note => {
                        note.expanded = false;
                    });
                    console.log(`Loaded ${this.stockNotes.length} notes for ${this.selectedSymbol}`);
                } else {
                    this.showToast('加载股票笔记失败', 'error');
                }
            } catch (error) {
                console.error('Error loading stock notes:', error);
                this.showToast('加载股票笔记失败: ' + error.message, 'error');
            }
        },

        // ==================== 全局笔记相关方法 ====================

        /**
         * 显示创建全局笔记表单
         */
        showCreateGlobalNote() {
            this.globalNoteForm = {
                show: true,
                isEditing: false,
                editMode: true,
                id: null,
                title: '',
                date: new Date().toISOString().split('T')[0],
                content: '',
                tagsInput: '',
                tags: []
            };
        },

        /**
         * 编辑全局笔记
         */
        editGlobalNote(note) {
            this.globalNoteForm = {
                show: true,
                isEditing: true,
                editMode: true,
                id: note.id,
                title: note.title || '',
                date: note.date,
                content: note.content || '',
                tagsInput: (note.tags || []).join(', '),
                tags: note.tags || []
            };
            // 收起笔记
            note.expanded = false;
        },

        /**
         * 取消全局笔记编辑
         */
        cancelGlobalNote() {
            this.globalNoteForm.show = false;
            this.globalNoteForm.isEditing = false;
        },

        /**
         * 创建全局笔记
         */
        async createGlobalNote() {
            if (!this.globalNoteForm.content.trim()) {
                this.showToast('请输入笔记内容', 'error');
                return;
            }

            try {
                // 处理标签
                const tags = this.parseTags(this.globalNoteForm.tagsInput);

                const noteData = {
                    title: this.globalNoteForm.title,
                    content: this.globalNoteForm.content,
                    tags: tags
                };

                const response = await fetch('/api/notes/global', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(noteData)
                });

                if (response.ok) {
                    const note = await response.json();
                    note.expanded = false;
                    this.globalNotes.unshift(note);
                    this.showToast('全局笔记已创建', 'success');
                    this.cancelGlobalNote();
                } else {
                    const error = await response.json();
                    this.showToast('创建失败: ' + (error.detail || '未知错误'), 'error');
                }
            } catch (error) {
                console.error('Error creating global note:', error);
                this.showToast('创建失败: ' + error.message, 'error');
            }
        },

        /**
         * 更新全局笔记
         */
        async updateGlobalNote() {
            if (!this.globalNoteForm.content.trim()) {
                this.showToast('请输入笔记内容', 'error');
                return;
            }

            try {
                // 处理标签
                const tags = this.parseTags(this.globalNoteForm.tagsInput);

                const noteData = {
                    title: this.globalNoteForm.title,
                    content: this.globalNoteForm.content,
                    tags: tags
                };

                const response = await fetch(`/api/notes/global/${this.globalNoteForm.id}`, {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(noteData)
                });

                if (response.ok) {
                    const updatedNote = await response.json();
                    // 更新本地数据
                    const index = this.globalNotes.findIndex(n => n.id === this.globalNoteForm.id);
                    if (index !== -1) {
                        updatedNote.expanded = false;
                        this.globalNotes[index] = updatedNote;
                    }
                    this.showToast('全局笔记已更新', 'success');
                    this.cancelGlobalNote();
                } else {
                    const error = await response.json();
                    this.showToast('更新失败: ' + (error.detail || '未知错误'), 'error');
                }
            } catch (error) {
                console.error('Error updating global note:', error);
                this.showToast('更新失败: ' + error.message, 'error');
            }
        },

        /**
         * 确认删除全局笔记
         */
        confirmDeleteGlobalNote(note) {
            this.deleteModal = {
                show: true,
                noteType: 'global',
                noteId: note.id
            };
            note.expanded = false;
        },

        // ==================== 股票笔记相关方法 ====================

        /**
         * 显示创建股票笔记表单
         */
        showCreateStockNote() {
            this.stockNoteForm = {
                show: true,
                isEditing: false,
                editMode: true,
                id: null,
                title: '',
                date: new Date().toISOString().split('T')[0],
                content: '',
                tagsInput: '',
                tags: []
            };
        },

        /**
         * 编辑股票笔记
         */
        editStockNote(note) {
            this.stockNoteForm = {
                show: true,
                isEditing: true,
                editMode: true,
                id: note.id,
                title: note.title || '',
                date: note.date,
                content: note.content || '',
                tagsInput: (note.tags || []).join(', '),
                tags: note.tags || []
            };
            // 收起笔记
            note.expanded = false;
        },

        /**
         * 取消股票笔记编辑
         */
        cancelStockNote() {
            this.stockNoteForm.show = false;
            this.stockNoteForm.isEditing = false;
        },

        /**
         * 创建股票笔记
         */
        async createStockNote() {
            if (!this.stockNoteForm.content.trim()) {
                this.showToast('请输入笔记内容', 'error');
                return;
            }

            try {
                // 处理标签
                const tags = this.parseTags(this.stockNoteForm.tagsInput);

                const noteData = {
                    title: this.stockNoteForm.title,
                    content: this.stockNoteForm.content,
                    tags: tags
                };

                const response = await fetch(`/api/notes/stocks/${this.selectedMarket}/${this.selectedSymbol}`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(noteData)
                });

                if (response.ok) {
                    const note = await response.json();
                    note.expanded = false;
                    this.stockNotes.unshift(note);
                    this.showToast('股票笔记已创建', 'success');
                    this.cancelStockNote();
                } else {
                    const error = await response.json();
                    this.showToast('创建失败: ' + (error.detail || '未知错误'), 'error');
                }
            } catch (error) {
                console.error('Error creating stock note:', error);
                this.showToast('创建失败: ' + error.message, 'error');
            }
        },

        /**
         * 更新股票笔记
         */
        async updateStockNote() {
            if (!this.stockNoteForm.content.trim()) {
                this.showToast('请输入笔记内容', 'error');
                return;
            }

            try {
                // 处理标签
                const tags = this.parseTags(this.stockNoteForm.tagsInput);

                const noteData = {
                    title: this.stockNoteForm.title,
                    content: this.stockNoteForm.content,
                    tags: tags
                };

                const response = await fetch(`/api/notes/stocks/${this.selectedMarket}/${this.selectedSymbol}/${this.stockNoteForm.id}`, {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(noteData)
                });

                if (response.ok) {
                    const updatedNote = await response.json();
                    // 更新本地数据
                    const index = this.stockNotes.findIndex(n => n.id === this.stockNoteForm.id);
                    if (index !== -1) {
                        updatedNote.expanded = false;
                        this.stockNotes[index] = updatedNote;
                    }
                    this.showToast('股票笔记已更新', 'success');
                    this.cancelStockNote();
                } else {
                    const error = await response.json();
                    this.showToast('更新失败: ' + (error.detail || '未知错误'), 'error');
                }
            } catch (error) {
                console.error('Error updating stock note:', error);
                this.showToast('更新失败: ' + error.message, 'error');
            }
        },

        /**
         * 确认删除股票笔记
         */
        confirmDeleteStockNote(note) {
            this.deleteModal = {
                show: true,
                noteType: 'stock',
                noteId: note.id
            };
            note.expanded = false;
        },

        // ==================== 通用方法 ====================

        /**
         * 确认删除
         */
        async confirmDelete() {
            const { noteType, noteId } = this.deleteModal;

            try {
                let url;
                if (noteType === 'global') {
                    url = `/api/notes/global/${noteId}`;
                } else {
                    url = `/api/notes/stocks/${this.selectedMarket}/${this.selectedSymbol}/${noteId}`;
                }

                const response = await fetch(url, {
                    method: 'DELETE'
                });

                if (response.ok) {
                    // 从本地数据中删除
                    if (noteType === 'global') {
                        this.globalNotes = this.globalNotes.filter(n => n.id !== noteId);
                        this.showToast('全局笔记已删除', 'success');
                    } else {
                        this.stockNotes = this.stockNotes.filter(n => n.id !== noteId);
                        this.showToast('股票笔记已删除', 'success');
                    }
                } else {
                    const error = await response.json();
                    this.showToast('删除失败: ' + (error.detail || '未知错误'), 'error');
                }
            } catch (error) {
                console.error('Error deleting note:', error);
                this.showToast('删除失败: ' + error.message, 'error');
            } finally {
                this.cancelDelete();
            }
        },

        /**
         * 取消删除
         */
        cancelDelete() {
            this.deleteModal.show = false;
            this.deleteModal.noteType = null;
            this.deleteModal.noteId = null;
        },

        /**
         * 切换笔记展开/收起
         */
        toggleExpand(note) {
            note.expanded = !note.expanded;
        },

        /**
         * 获取笔记预览文本
         */
        getPreview(content) {
            if (!content) return '暂无内容';
            // 移除Markdown标记，返回纯文本预览
            const preview = content
                .replace(/#{1,6}\s/g, '')
                .replace(/\*\*/g, '')
                .replace(/\*/g, '')
                .replace(/`/g, '')
                .replace(/\n/g, ' ')
                .trim();
            return preview.length > 100 ? preview.substring(0, 100) + '...' : preview;
        },

        /**
         * 渲染Markdown
         */
        renderMarkdown(content) {
            if (!content) return '<p class="text-gray-500">暂无内容</p>';
            try {
                return marked.parse(content);
            } catch (error) {
                console.error('Error rendering markdown:', error);
                return `<p>${content}</p>`;
            }
        },

        /**
         * 解析标签
         */
        parseTags(tagsInput) {
            if (!tagsInput) return [];
            return tagsInput
                .split(',')
                .map(tag => tag.trim())
                .filter(tag => tag.length > 0);
        },

        /**
         * 获取标签样式（基于标签名称生成颜色）
         */
        getTagStyle(tag) {
            // 使用标签名称的哈希值生成颜色
            let hash = 0;
            for (let i = 0; i < tag.length; i++) {
                hash = tag.charCodeAt(i) + ((hash << 5) - hash);
            }

            // 定义一些好看的颜色
            const colors = [
                { bg: 'rgba(59, 130, 246, 0.2)', border: 'rgba(59, 130, 246, 0.5)', text: '#60a5fa' }, // blue
                { bg: 'rgba(34, 197, 94, 0.2)', border: 'rgba(34, 197, 94, 0.5)', text: '#4ade80' }, // green
                { bg: 'rgba(249, 115, 22, 0.2)', border: 'rgba(249, 115, 22, 0.5)', text: '#fb923c' }, // orange
                { bg: 'rgba(168, 85, 247, 0.2)', border: 'rgba(168, 85, 247, 0.5)', text: '#c084fc' }, // purple
                { bg: 'rgba(236, 72, 153, 0.2)', border: 'rgba(236, 72, 153, 0.5)', text: '#f472b6' }, // pink
                { bg: 'rgba(20, 184, 166, 0.2)', border: 'rgba(20, 184, 166, 0.5)', text: '#2dd4bf' }, // teal
                { bg: 'rgba(234, 179, 8, 0.2)', border: 'rgba(234, 179, 8, 0.5)', text: '#facc15' }, // yellow
                { bg: 'rgba(239, 68, 68, 0.2)', border: 'rgba(239, 68, 68, 0.5)', text: '#f87171' }  // red
            ];

            const color = colors[Math.abs(hash) % colors.length];
            return `background-color: ${color.bg}; border-color: ${color.border}; color: ${color.text};`;
        },

        /**
         * 显示提示消息
         */
        showToast(message, type = 'success') {
            this.toast.message = message;
            this.toast.type = type;
            this.toast.show = true;

            // 清除之前的定时器
            if (this.toast.timeout) {
                clearTimeout(this.toast.timeout);
            }

            // 3秒后自动隐藏
            this.toast.timeout = setTimeout(() => {
                this.toast.show = false;
            }, 3000);
        }
    };
}
