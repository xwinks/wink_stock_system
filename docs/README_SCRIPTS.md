# 脚本文件说明

## 当前使用的脚本

### 数据下载
- `download_a_stock_minute_baostock.py` - **正在使用** - 使用Baostock免费API下载5分钟数据

### 监控脚本
- `auto_monitor_5min.sh` - **正在使用** - 自动监控和重启下载进程
- `progress_monitor.sh` - **新创建** - 实时显示下载进度

### 工具脚本
- `cleanup.sh` - 清理临时文件和缓存
- `main.py` - 主程序入口

## 已归档的脚本 (archived_scripts/)

### 测试脚本
- `test_*.py` - 各种API和策略测试脚本

### 其他下载脚本
- `download_a_stock_minute_data.py` - 使用AkShare的下载器（支持1分钟数据）
- `download_a_stock_minute_tushare.py` - 使用Tushare Pro的下载器（需要付费token）
- `download_all_a_stocks.py` - A股日线数据下载
- `download_all_hk_stocks.py` - 港股数据下载
- `download_us_stocks.py` - 美股数据下载

### 监控脚本（旧版本）
- `monitor_5min.sh` - 被auto_monitor_5min.sh替代
- `monitor_all_stocks.sh` - 全股票监控
- `monitor_download.sh` - 下载监控
- `monitor_a_stock_realtime.py` - 实时监控
- `monitor_meituan.py` - 美团股票监控

### 其他
- `view_kline.py` - K线图查看器

## 恢复归档脚本

如果需要使用归档的脚本，可以：
```bash
cp archived_scripts/脚本名.py .
```
