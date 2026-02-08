#!/bin/bash
# 5分钟数据自动监控和重启脚本
# 每20分钟检测一次，如果程序卡住则自动重启

set -euo pipefail

# ==================== 配置参数 ====================
DOWNLOAD_SCRIPT="download_a_stock_minute_baostock.py"
DOWNLOAD_ARGS="--index all --period 5min --start 2019-01-01"
LOG_FILE="logs/download_5min_auto.log"
PID_FILE="logs/download_5min.pid"
MONITOR_LOG="logs/monitor_5min_auto.log"
CHECK_INTERVAL=1200  # 20分钟（秒）
STUCK_TIMEOUT=1800   # 30分钟无更新视为卡住
DATA_DIR="data/a_stock_minute_baostock/5min"

# ==================== 工具函数 ====================

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$MONITOR_LOG"
}

get_file_count() {
    ls "$DATA_DIR"/*.parquet 2>/dev/null | wc -l | tr -d ' ' || echo "0"
}

get_last_file_time() {
    ls -lt "$DATA_DIR"/*.parquet 2>/dev/null | head -1 | awk '{print $6, $7, $8}' || echo ""
}

is_process_running() {
    if [ ! -f "$PID_FILE" ]; then
        return 1
    fi
    local pid=$(cat "$PID_FILE" 2>/dev/null || echo "")
    if [ -z "$pid" ]; then
        return 1
    fi
    ps -p "$pid" > /dev/null 2>&1
}

is_process_stuck() {
    # 检查1：进程是否存在
    if ! is_process_running; then
        return 0  # 进程不存在，需要重启
    fi

    # 检查2：日志文件是否在更新
    if [ -f "$LOG_FILE" ]; then
        local last_log_update=$(stat -f "%m" "$LOG_FILE" 2>/dev/null || stat -c "%Y" "$LOG_FILE" 2>/dev/null)
        local current_time=$(date +%s)
        local log_age=$((current_time - last_log_update))

        if [ "$log_age" -gt "$STUCK_TIMEOUT" ]; then
            log "⚠️  日志文件已 $((log_age / 60)) 分钟未更新，可能卡住"
            return 0
        fi
    fi

    # 检查3：数据文件是否在增长
    if [ -d "$DATA_DIR" ]; then
        local last_data_update=$(find "$DATA_DIR" -name "*.parquet" -type f -printf '%T@\n' 2>/dev/null | sort -rn | head -1)
        if [ -n "$last_data_update" ]; then
            local current_time=$(date +%s)
            local data_age=$(echo "$current_time - $last_data_update" | bc 2>/dev/null || echo "0")

            if [ "$(echo "$data_age > $STUCK_TIMEOUT" | bc 2>/dev/null || echo "0")" -eq 1 ]; then
                log "⚠️  数据文件已 $(echo "$data_age / 60" | bc 2>/dev/null | cut -d. -f1) 分钟未更新，可能卡住"
                return 0
            fi
        fi
    fi

    return 1  # 程序正常
}

kill_process() {
    if [ -f "$PID_FILE" ]; then
        local pid=$(cat "$PID_FILE" 2>/dev/null || echo "")
        if [ -n "$pid" ]; then
            log "🔄 正在停止进程 $pid ..."
            kill "$pid" 2>/dev/null || true
            sleep 5

            # 如果进程还在运行，强制杀死
            if ps -p "$pid" > /dev/null 2>&1; then
                log "⚠️  强制停止进程 $pid"
                kill -9 "$pid" 2>/dev/null || true
            fi
        fi
        rm -f "$PID_FILE"
    fi

    # 清理可能残留的进程
    pkill -f "$DOWNLOAD_SCRIPT" 2>/dev/null || true
    sleep 2
}

start_download() {
    log "🚀 启动下载程序..."

    # 创建日志目录
    mkdir -p logs
    mkdir -p "$DATA_DIR"

    # 启动下载程序（后台运行）
    nohup python3 "$DOWNLOAD_SCRIPT" $DOWNLOAD_ARGS >> "$LOG_FILE" 2>&1 &
    local pid=$!
    echo $pid > "$PID_FILE"

    log "✅ 下载程序已启动 (PID: $pid)"
    log "   日志文件: $LOG_FILE"
    log "   数据目录: $DATA_DIR"
}

show_status() {
    local total=5186
    local downloaded=$(get_file_count)
    local progress=$(echo "scale=2; $downloaded * 100 / $total" | bc 2>/dev/null || echo "0")

    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "📊 5分钟数据下载状态"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "已下载: $downloaded / $total ($progress%)"
    echo "数据目录: $DATA_DIR"

    if is_process_running; then
        local pid=$(cat "$PID_FILE" 2>/dev/null || echo "")
        echo "进程状态: ✅ 运行中 (PID: $pid)"
    else
        echo "进程状态: ❌ 未运行"
    fi

    if [ -f "$LOG_FILE" ]; then
        echo "日志文件: $LOG_FILE"
        local last_log_update=$(stat -f "%Sm" -t "%Y-%m-%d %H:%M:%S" "$LOG_FILE" 2>/dev/null || stat -c "%y" "$LOG_FILE" 2>/dev/null | cut -d'.' -f1)
        echo "最后更新: $last_log_update"
    fi

    local last_file=$(get_last_file_time)
    if [ -n "$last_file" ]; then
        echo "最新文件: $last_file"
    fi

    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
}

# ==================== 主循环 ====================

main() {
    log "=================================================="
    log "🤖 自动监控程序启动"
    log "检查间隔: $((CHECK_INTERVAL / 60)) 分钟"
    log "卡住阈值: $((STUCK_TIMEOUT / 60)) 分钟"
    log "=================================================="

    # 首次启动
    if ! is_process_running; then
        log "检测到下载程序未运行，启动中..."
        start_download
        sleep 10
    fi

    # 主监控循环
    while true; do
        # 显示当前状态
        show_status

        # 检查是否卡住
        if is_process_stuck; then
            log "⚠️  检测到程序可能卡住，准备重启..."
            kill_process
            sleep 5
            start_download
        else
            log "✅ 程序运行正常"
        fi

        # 等待下一次检查
        log "⏰ 下次检查时间: $(date -d "+$CHECK_INTERVAL seconds" '+%Y-%m-%d %H:%M:%S' 2>/dev/null || date -v +$((CHECK_INTERVAL / 60))M '+%Y-%m-%d %H:%M:%S')"
        sleep "$CHECK_INTERVAL"
    done
}

# 信号处理
trap 'log "收到退出信号，正在清理..."; kill_process; exit 0' INT TERM

# 运行主程序
main
