#!/bin/bash
# 数据下载进度监控脚本

echo "=================================================="
echo "数据下载进度监控"
echo "=================================================="
echo ""

# 检查进程状态
echo "1. 下载进程状态："
echo "   日线数据："
ps aux | grep "download_stock_data.py" | grep -v grep || echo "   ❌ 未运行"
echo "   分钟数据："
ps aux | grep "download_a_stock_minute_data.py" | grep -v grep || echo "   ❌ 未运行"
echo ""

# 统计已下载文件
echo "2. 已下载文件统计："
daily_count=$(ls -1 data/unified/a_share/daily/*.parquet 2>/dev/null | wc -l | tr -d ' ')
minute_count=$(ls -1 data/a_stock_minute_baostock/5min/*.parquet 2>/dev/null | wc -l | tr -d ' ')

echo "   日线数据：$daily_count / 300"
echo "   分钟数据：$minute_count / 300"
echo ""

# 数据大小
echo "3. 数据大小："
du -sh data/unified/a_share/daily/ 2>/dev/null | sed 's/^/   /'
du -sh data/a_stock_minute_baostock/5min/ 2>/dev/null | sed 's/^/   /'
echo ""

# 最新下载的文件
echo "4. 最新下载的日线数据（前5个）："
ls -lt data/unified/a_share/daily/*.parquet 2>/dev/null | head -5 | awk '{print "   " $9 " (" $5 ")"}'
echo ""

echo "5. 最新下载的分钟数据（前5个）："
ls -lt data/a_stock_minute_baostock/5min/*.parquet 2>/dev/null | head -5 | awk '{print "   " $9 " (" $5 ")"}'
echo ""

# 查看日志尾部
echo "6. 最新日志（日线数据）："
tail -3 logs/data_download.log 2>/dev/null | sed 's/^/   /' || echo "   暂无日志"
echo ""

echo "7. 最新日志（分钟数据）："
tail -3 logs/minute_download.log 2>/dev/null | sed 's/^/   /' || echo "   暂无日志"
echo ""

echo "=================================================="
echo "提示：使用 'watch -n 10 scripts/monitoring/check_download_progress.sh' 实时监控"
echo "=================================================="
