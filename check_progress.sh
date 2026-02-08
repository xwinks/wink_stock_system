#!/bin/bash
# 快速检查下载进度

clear
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  数据下载进度"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
date "+时间: %H:%M:%S"
echo ""

daily_count=$(ls -1 data/unified/a_share/daily/*.parquet 2>/dev/null | wc -l | tr -d ' ')
minute_count=$(ls -1 data/a_stock_minute_baostock/5min/*.parquet 2>/dev/null | wc -l | tr -d ' ')
daily_pct=$(awk "BEGIN {printf \"%.1f\", $daily_count / 6573 * 100}")
minute_pct=$(awk "BEGIN {printf \"%.1f\", $minute_count / 5186 * 100}")

echo "📈 日线: $daily_count / 6573 ($daily_pct%)"
echo "📈 分钟: $minute_count / 5186 ($minute_pct%)"
echo ""

daily_running=$(pgrep -f "download_stock_data.py --market A_SHARE --index all" > /dev/null && echo "✅" || echo "⏹️")
minute_running=$(pgrep -f "download_a_stock_minute_data.py --frequency 5min --index all" > /dev/null && echo "✅" || echo "⏹️")

echo "状态: 日线[$daily_running] 分钟[$minute_running]"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
