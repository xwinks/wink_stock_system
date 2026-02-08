"""
持续运行的股票数据监控程序

自动下载和更新A股、港股、美股的日线数据。

功能：
1. 支持全市场股票数据爬取（A股、港股、美股）
2. 自动保存股票名称，方便展示
3. 支持定时更新和单次运行
4. 智能增量更新，只下载缺失的数据
5. 完善的错误处理和日志记录

Usage:
    # 单次运行 - 下载所有市场的数据
    python scripts/stock_monitor.py --once --all-markets

    # 持续运行 - 每6小时更新一次
    python scripts/stock_monitor.py --interval 21600 --all-markets

    # 只下载A股全市场数据
    python scripts/stock_monitor.py --once --market A_SHARE --index all

    # 增量更新（只更新最新数据）
    python scripts/stock_monitor.py --once --all-markets --incremental

    # 后台运行模式
    python scripts/stock_monitor.py --daemon --interval 21600 --all-markets
"""

import sys
import logging
import signal
import time
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List, Dict

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.data.unified_crawler import UnifiedCrawler, MarketType
from stock_trading_system.data.data_manager import DataManager

# 配置日志
LOG_DIR = project_root / 'logs'
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_DIR / 'stock_monitor.log')
    ]
)
logger = logging.getLogger(__name__)


class StockMonitor:
    """股票数据监控器"""

    def __init__(self):
        """初始化监控器"""
        self.running = True
        self.data_manager = DataManager()
        self.state_file = project_root / 'data' / 'monitor_state.json'

        # 确保状态文件目录存在
        self.state_file.parent.mkdir(parents=True, exist_ok=True)

        # 注册信号处理器
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """信号处理器"""
        logger.info(f"收到信号 {signum}，准备退出...")
        self.running = False

    def load_state(self) -> Dict:
        """加载监控状态"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"加载状态文件失败: {e}")
        return {}

    def save_state(self, state: Dict):
        """保存监控状态"""
        try:
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存状态文件失败: {e}")

    def update_market(
        self,
        market: MarketType,
        index_filter: Optional[str] = None,
        incremental: bool = False
    ) -> Dict[str, int]:
        """
        更新指定市场的数据

        Args:
            market: 市场类型
            index_filter: 指数筛选器
            incremental: 是否增量更新

        Returns:
            统计信息字典
        """
        logger.info("=" * 70)
        logger.info(f"开始更新 {market.value} 数据")
        logger.info(f"指数筛选: {index_filter or '默认'}")
        logger.info(f"增量模式: {'是' if incremental else '否'}")
        logger.info("=" * 70)

        stats = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'skipped': 0,
            'updated': 0
        }

        try:
            # 创建爬虫实例
            crawler = UnifiedCrawler(market=market)

            # 获取股票列表
            logger.info(f"正在获取 {market.value} 股票列表...")
            stocks = crawler.get_stock_list(index_filter=index_filter)

            if not stocks:
                logger.error("获取股票列表失败或列表为空")
                return stats

            stats['total'] = len(stocks)
            logger.info(f"获取到 {len(stocks)} 只股票")

            # 保存股票列表
            self.data_manager.save_stock_list(stocks, market)
            logger.info(f"已保存股票列表到元数据")

            # 确定日期范围
            end_date = datetime.now()
            start_date = None

            if incremental:
                # 增量模式：只更新最近的数据
                start_date = end_date - timedelta(days=30)  # 最近30天
                logger.info(f"增量模式：更新 {start_date.strftime('%Y-%m-%d')} 至今的数据")
            else:
                # 全量模式：从2015年开始
                start_date = datetime(2015, 1, 1)
                logger.info(f"全量模式：更新 {start_date.strftime('%Y-%m-%d')} 至今的数据")

            start_date_str = start_date.strftime('%Y-%m-%d')
            end_date_str = end_date.strftime('%Y-%m-%d')

            # 批量下载
            results = crawler.batch_fetch(
                symbols=[s['symbol'] for s in stocks],
                start_date=start_date_str,
                end_date=end_date_str,
                show_progress=True
            )

            # 创建股票名称映射
            stock_name_map = {s['symbol']: s.get('name', '') for s in stocks}

            # 保存数据
            for symbol, df in results.items():
                if not self.running:
                    logger.info("收到停止信号，中断保存")
                    break

                if df is not None and not df.empty:
                    try:
                        stock_name = stock_name_map.get(symbol, '')

                        # 检查是否需要更新
                        if incremental:
                            existing_data = self.data_manager.get_daily_data(symbol, market)
                            if not existing_data.empty:
                                latest_date = existing_data.index.max()
                                # 只保存最新的数据
                                new_data = df[df.index > latest_date]
                                if new_data.empty:
                                    stats['skipped'] += 1
                                    continue
                                stats['updated'] += 1

                                # 追加模式
                                self.data_manager.save_daily_data(
                                    symbol=symbol,
                                    data=new_data,
                                    market=market,
                                    mode='append',
                                    stock_name=stock_name
                                )
                            else:
                                # 新股票，覆盖模式
                                self.data_manager.save_daily_data(
                                    symbol=symbol,
                                    data=df,
                                    market=market,
                                    mode='overwrite',
                                    stock_name=stock_name
                                )
                        else:
                            # 全量更新，覆盖模式
                            self.data_manager.save_daily_data(
                                symbol=symbol,
                                data=df,
                                market=market,
                                mode='overwrite',
                                stock_name=stock_name
                            )

                        stats['success'] += 1
                        logger.debug(f"已保存: {symbol} - {stock_name}")

                    except Exception as e:
                        logger.error(f"保存失败: {symbol}, 错误: {e}")
                        stats['failed'] += 1
                else:
                    stats['skipped'] += 1
                    logger.debug(f"下载数据为空: {symbol}")

                # 添加短暂延迟，避免CPU占用过高
                time.sleep(0.01)

        except Exception as e:
            logger.error(f"更新 {market.value} 数据时发生错误: {e}", exc_info=True)

        return stats

    def run_once(
        self,
        markets: List[MarketType],
        index_filters: Optional[Dict[MarketType, str]] = None,
        incremental: bool = False
    ):
        """
        运行一次更新

        Args:
            markets: 要更新的市场列表
            index_filters: 各市场的指数筛选器
            incremental: 是否增量更新
        """
        logger.info("开始单次运行...")
        start_time = datetime.now()

        if index_filters is None:
            index_filters = {}

        all_stats = {}

        for market in markets:
            if not self.running:
                break

            index_filter = index_filters.get(market)
            stats = self.update_market(market, index_filter, incremental)
            all_stats[market.value] = stats

            # 显示统计信息
            logger.info("=" * 70)
            logger.info(f"{market.value} 更新完成")
            logger.info(
                f"总计: {stats['total']} | "
                f"成功: {stats['success']} | "
                f"失败: {stats['failed']} | "
                f"跳过: {stats['skipped']}"
            )
            if stats['updated'] > 0:
                logger.info(f"增量更新: {stats['updated']} 只股票")
            logger.info("=" * 70)

        # 保存状态
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        state = {
            'last_update': end_time.strftime('%Y-%m-%d %H:%M:%S'),
            'duration_seconds': duration,
            'markets_updated': [m.value for m in markets],
            'statistics': all_stats
        }

        self.save_state(state)

        logger.info("=" * 70)
        logger.info(f"所有更新完成！总耗时: {duration:.1f} 秒")
        logger.info("=" * 70)

    def run_loop(
        self,
        interval: int,
        markets: List[MarketType],
        index_filters: Optional[Dict[MarketType, str]] = None,
        incremental: bool = True
    ):
        """
        持续运行，定时更新

        Args:
            interval: 更新间隔（秒）
            markets: 要更新的市场列表
            index_filters: 各市场的指数筛选器
            incremental: 是否增量更新
        """
        logger.info(f"启动持续监控模式，更新间隔: {interval} 秒 ({interval/3600:.1f} 小时)")

        while self.running:
            try:
                self.run_once(markets, index_filters, incremental)

                # 等待下一次更新
                logger.info(f"等待 {interval} 秒后进行下一次更新...")
                logger.info(f"下次更新时间: {(datetime.now() + timedelta(seconds=interval)).strftime('%Y-%m-%d %H:%M:%S')}")

                # 分段等待，以便能及时响应停止信号
                wait_steps = max(1, interval // 60)  # 最多每60秒检查一次
                sleep_time = interval / wait_steps

                for _ in range(wait_steps):
                    if not self.running:
                        break
                    time.sleep(sleep_time)

            except Exception as e:
                logger.error(f"监控循环发生错误: {e}", exc_info=True)
                logger.info(f"等待 60 秒后重试...")
                time.sleep(60)

        logger.info("监控程序已停止")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description='股票数据持续监控程序',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 单次运行 - 下载所有市场的数据
  python scripts/stock_monitor.py --once --all-markets

  # 持续运行 - 每6小时更新一次
  python scripts/stock_monitor.py --interval 21600 --all-markets

  # 只下载A股全市场数据
  python scripts/stock_monitor.py --once --market A_SHARE --index all

  # 增量更新（只更新最新数据）
  python scripts/stock_monitor.py --once --all-markets --incremental

指数筛选器说明:
  A股: hs300 (沪深300), zz500 (中证500), all (全部A股)
  港股: hsi (恒生指数), all (全部港股)
  美股: sp500 (标普500), nasdaq100 (纳斯达克100), all (主要美股)
        '''
    )

    parser.add_argument(
        '--once',
        action='store_true',
        help='单次运行模式（运行一次后退出）'
    )

    parser.add_argument(
        '--daemon',
        action='store_true',
        help='后台运行模式'
    )

    parser.add_argument(
        '--interval',
        type=int,
        default=21600,
        help='更新间隔（秒），默认 21600 秒（6小时）'
    )

    parser.add_argument(
        '--market',
        type=str,
        action='append',
        choices=['A_SHARE', 'HK_STOCK', 'US_STOCK'],
        help='市场类型（可多次指定）'
    )

    parser.add_argument(
        '--all-markets',
        action='store_true',
        help='更新所有市场（A股、港股、美股）'
    )

    parser.add_argument(
        '--index',
        type=str,
        action='append',
        help='指数筛选器（可多次指定，顺序与 --market 对应）'
    )

    parser.add_argument(
        '--incremental',
        action='store_true',
        help='增量更新模式（只更新最新数据）'
    )

    args = parser.parse_args()

    # 确定要更新的市场
    if args.all_markets:
        markets = [MarketType.A_SHARE, MarketType.HK_STOCK, MarketType.US_STOCK]
    elif args.market:
        markets = [MarketType[m] for m in args.market]
    else:
        # 默认只更新A股
        markets = [MarketType.A_SHARE]

    # 确定指数筛选器
    index_filters = {}
    if args.index:
        for i, market in enumerate(markets):
            if i < len(args.index):
                index_filters[market] = args.index[i]

    # 设置默认的指数筛选器
    default_filters = {
        MarketType.A_SHARE: 'all',  # 全部A股
        MarketType.HK_STOCK: 'hsi',  # 恒生指数
        MarketType.US_STOCK: 'sp500'  # 标普500
    }

    for market in markets:
        if market not in index_filters:
            index_filters[market] = default_filters[market]

    # 创建监控器
    monitor = StockMonitor()

    try:
        if args.once:
            # 单次运行
            monitor.run_once(
                markets=markets,
                index_filters=index_filters,
                incremental=args.incremental
            )
        else:
            # 持续运行
            monitor.run_loop(
                interval=args.interval,
                markets=markets,
                index_filters=index_filters,
                incremental=True  # 持续模式默认使用增量更新
            )

    except KeyboardInterrupt:
        logger.info("用户中断程序")
    except Exception as e:
        logger.error(f"程序异常退出: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
