#!/bin/bash
# 清理无用文件脚本

echo "=================================="
echo "开始清理无用文件..."
echo "=================================="

# 1. 清理Python缓存
echo "清理 Python 缓存文件..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
find . -name "*.pyc" -delete 2>/dev/null
find . -name "*.pyo" -delete 2>/dev/null
echo "✅ Python缓存已清理"

# 2. 清理测试覆盖率文件
echo "清理测试覆盖率文件..."
rm -f .coverage
echo "✅ .coverage已清理"

# 3. 清理根目录的空日志和旧日志
echo "清理根目录旧日志文件..."
rm -f data_download.log
rm -f download.log
rm -f download_5min.log
rm -f download_all_a_stocks.log
rm -f download_full_history.log
rm -f download_hk.log
rm -f download_hs300_5min.log
rm -f download_hs300_2019.log
rm -f download_hs300_full.log
rm -f futures_download.log
rm -f monitor_output.log
rm -f progress.log
echo "✅ 根目录日志已清理"

# 4. 清理logs目录中的旧日志（保留正在使用的）
echo "清理logs目录旧日志..."
cd logs
rm -f stock_monitor.log
rm -f monitor_startup.log
cd ..
echo "✅ logs目录旧日志已清理"

# 5. 清理系统文件
echo "清理系统文件..."
find . -name ".DS_Store" -delete 2>/dev/null
echo "✅ .DS_Store文件已清理"

echo ""
echo "=================================="
echo "清理完成！"
echo "=================================="
echo ""
echo "保留的日志文件："
echo "  - logs/download_5min_auto.log (5分钟下载日志)"
echo "  - logs/monitor_5min_auto.log (监控日志)"
echo "  - logs/download_5min.pid (进程PID)"
echo ""
