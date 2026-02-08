#!/bin/bash
# 实时监控爬虫进度的脚本

DATA_DIR="data/a_stock_minute_baostock/5min"
TOTAL=5186

while true; do
    clear
    current=$(ls "$DATA_DIR"/*.parquet 2>/dev/null | wc -l | tr -d ' ')
    progress=$(echo "scale=2; $current * 100 / $TOTAL" | bc 2>/dev/null || echo "0")

    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "📊 5分钟数据下载实时监控"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "已下载: $current / $TOTAL ($progress%)"
    echo "当前时间: $(date '+%Y-%m-%d %H:%M:%S')"
    echo ""

    # 检查进程
    if [ -f logs/download_5min.pid ]; then
        pid=$(cat logs/download_5min.pid 2>/dev/null)
        if ps -p "$pid" > /dev/null 2>&1; then
            echo "爬虫状态: ✅ 运行中 (PID: $pid)"
            elapsed=$(ps -p "$pid" -o etime= | tr -d ' ')
            echo "运行时长: $elapsed"
        else
            echo "爬虫状态: ❌ 未运行"
        fi
    else
        echo "爬虫状态: ❌ 未运行"
    fi

    echo ""
    echo "最新文件:"
    ls -lt "$DATA_DIR"/*.parquet 2>/dev/null | head -3 | awk '{print "  " $6, $7, $8, $9}'
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "按 Ctrl+C 退出"
    echo ""

    sleep 30
done
