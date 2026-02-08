#!/bin/bash
# 实时监控全部A股数据下载进度

monitor_count=0
while true; do
    clear
    echo "=================================================="
    echo "  全部A股数据下载实时监控 - 第 $((monitor_count + 1)) 次"
    echo "=================================================="
    echo ""
    date "+时间： %Y-%m-%d %H:%M:%S"
    echo ""
    
    # 进程状态
    echo "【进程状态】"
    daily_pid=$(ps aux | grep "download_stock_data.py --market A_SHARE --index all" | grep -v grep | awk '{print $2}')
    minute_pid=$(ps aux | grep "download_a_stock_minute_data.py --frequency 5min --index all" | grep -v grep | awk '{print $2}')
    
    if [ -n "$daily_pid" ]; then
        echo "  ✅ 日线数据下载运行中 (PID: $daily_pid)"
    else
        echo "  ⏹️  日线数据下载已停止"
    fi
    
    if [ -n "$minute_pid" ]; then
        echo "  ✅ 分钟数据下载运行中 (PID: $minute_pid)"
    else
        echo "  ⏹️  分钟数据下载已停止"
    fi
    echo ""
    
    # 文件统计
    echo "【下载进度】"
    daily_count=$(ls -1 data/unified/a_share/daily/*.parquet 2>/dev/null | wc -l | tr -d ' ')
    minute_count=$(ls -1 data/a_stock_minute_baostock/5min/*.parquet 2>/dev/null | wc -l | tr -d ' ')
    
    daily_pct=$(echo "scale=2; $daily_count / 6573 * 100" | bc 2>/dev/null || echo "0")
    minute_pct=$(echo "scale=2; $minute_count / 5186 * 100" | bc 2>/dev/null || echo "0")
    
    echo "  日线数据： $daily_count / 6573 ($daily_pct%)"
    echo "  分钟数据： $minute_count / 5186 ($minute_pct%)"
    echo ""
    
    # 数据大小
    echo "【数据大小】"
    daily_size=$(du -sh data/unified/a_share/daily/ 2>/dev/null | awk '{print $1}')
    minute_size=$(du -sh data/a_stock_minute_baostock/5min/ 2>/dev/null | awk '{print $1}')
    
    echo "  日线数据： $daily_size"
    echo "  分钟数据： $minute_size"
    echo ""
    
    # 日线数据日志
    echo "【日线数据最新日志】"
    tail -3 logs/all_daily_download.log 2>/dev/null | sed 's/^/  /' || echo "  暂无日志"
    echo ""
    
    # 分钟数据日志
    echo "【分钟数据最新日志】"
    tail -3 logs/all_minute_download.log 2>/dev/null | sed 's/^/  /' || echo "  暂无日志"
    echo ""
    
    echo "=================================================="
    echo "监控间隔：30秒 | 按 Ctrl+C 停止监控"
    echo "=================================================="
    
    monitor_count=$((monitor_count + 1))
    
    # 检查是否两个进程都结束了
    if [ -z "$daily_pid" ] && [ -z "$minute_pid" ]; then
        echo ""
        echo "🎉 所有下载任务已完成！"
        echo ""
        echo "最终统计："
        echo "  日线数据： $daily_count 只股票"
        echo "  分钟数据： $minute_count 只股票"
        echo ""
        break
    fi
    
    sleep 30
done
