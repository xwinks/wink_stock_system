"""
期货数据下载脚本

支持中国期货和美国期货的数据下载，使用UnifiedCrawler提供统一接口。
所有数据保存到 data/unified/ 目录结构中。

Usage:
    # 下载中国期货（所有主力合约）
    python scripts/download_futures_data.py --market FUTURES_CN

    # 下载美国期货（所有期货）
    python scripts/download_futures_data.py --market FUTURES_US

    # 下载所有期货
    python scripts/download_futures_data.py --all

    # 下载单个期货合约
    python scripts/download_futures_data.py --market FUTURES_CN --symbol AU0

    # 指定时间范围
    python scripts/download_futures_data.py --market FUTURES_CN --start 2020-01-01 --end 2024-12-31

    # 下载特定类别
    python scripts/download_futures_data.py --market FUTURES_US --index commodity
"""

import sys
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.data.unified_crawler import UnifiedCrawler, MarketType
from stock_trading_system.data.data_manager import DataManager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('futures_download.log')
    ]
)
logger = logging.getLogger(__name__)


def download_market_futures(
    market: MarketType,
    index_filter: Optional[str] = None,
    start_date: str = '2020-01-01',
    end_date: Optional[str] = None,
    save_dir: str = None
):
    """
    下载指定市场的期货数据

    Args:
        market: 市场类型 (FUTURES_CN 或 FUTURES_US)
        index_filter: 指数筛选器
            - 中国期货: all (所有主力合约)
            - 美国期货: commodity (商品), index (股指), bond (国债), all (所有)
        start_date: 开始日期
        end_date: 结束日期（默认为今天）
        save_dir: 数据保存目录（默认使用unified结构）
    """
    if save_dir is None:
        # 使用unified目录结构
        save_dir = f'data/unified/{market.value.lower()}'

    save_path = Path(save_dir)
    daily_path = save_path / 'daily'
    daily_path.mkdir(parents=True, exist_ok=True)

    if end_date is None:
        end_date = datetime.now().strftime('%Y-%m-%d')

    logger.info("=" * 70)
    logger.info(f"开始下载{market.value}数据")
    logger.info(f"类别筛选: {index_filter or '默认'}")
    logger.info(f"时间范围: {start_date} 至 {end_date}")
    logger.info(f"保存目录: {daily_path}")
    logger.info("=" * 70)

    # 创建爬虫实例
    crawler = UnifiedCrawler(market=market)
    data_manager = DataManager()

    # 获取期货列表
    logger.info(f"正在获取{market.value}期货列表...")
    try:
        futures = crawler.get_stock_list(index_filter=index_filter)
    except Exception as e:
        logger.error(f"获取期货列表失败: {e}")
        return

    if not futures:
        logger.error("未获取到期货列表")
        return

    logger.info(f"共 {len(futures)} 个期货合约待下载")

    # 保存期货列表
    try:
        data_manager.save_stock_list(futures, market)
        logger.info(f"✓ 期货列表已保存")
    except Exception as e:
        logger.warning(f"保存期货列表失败: {e}")

    # 批量下载期货数据
    success_count = 0
    fail_count = 0
    skip_count = 0

    for i, future in enumerate(futures, 1):
        symbol = future['symbol']
        name = future.get('name', 'Unknown')

        # 进度显示
        if i % 10 == 0 or i == len(futures):
            logger.info(
                f"进度: {i}/{len(futures)} ({i/len(futures)*100:.1f}%) | "
                f"成功:{success_count} 跳过:{skip_count} 失败:{fail_count}"
            )

        try:
            # 检查数据是否已存在
            if data_manager.exists(symbol, market):
                logger.debug(f"跳过已存在的数据: {symbol} ({name})")
                skip_count += 1
                continue

            # 获取数据
            df = crawler.fetch_daily_data(symbol, start_date, end_date)

            if df is not None and not df.empty:
                # 保存数据
                data_manager.save_daily_data(symbol, df, market)
                success_count += 1
                logger.debug(f"✓ {symbol} ({name}): {len(df)} 条数据")
            else:
                fail_count += 1
                logger.warning(f"✗ {symbol} ({name}): 未获取到数据")

        except Exception as e:
            fail_count += 1
            logger.error(f"✗ {symbol} ({name}): 下载失败 - {str(e)[:100]}")

    # 完成
    logger.info("=" * 70)
    logger.info(f"下载完成！")
    logger.info(f"总计: {len(futures)} 个合约")
    logger.info(f"成功: {success_count} 个")
    logger.info(f"跳过: {skip_count} 个")
    logger.info(f"失败: {fail_count} 个")
    logger.info("=" * 70)


def download_single_future(
    market: MarketType,
    symbol: str,
    start_date: str = '2020-01-01',
    end_date: Optional[str] = None
):
    """
    下载单个期货合约数据

    Args:
        market: 市场类型
        symbol: 期货代码
        start_date: 开始日期
        end_date: 结束日期（默认为今天）
    """
    if end_date is None:
        end_date = datetime.now().strftime('%Y-%m-%d')

    logger.info("=" * 70)
    logger.info(f"下载单个期货合约")
    logger.info(f"市场: {market.value}")
    logger.info(f"代码: {symbol}")
    logger.info(f"时间范围: {start_date} 至 {end_date}")
    logger.info("=" * 70)

    # 创建爬虫和数据管理器
    crawler = UnifiedCrawler(market=market)
    data_manager = DataManager()

    # 获取数据
    df = crawler.fetch_daily_data(symbol, start_date, end_date)

    if df is not None and not df.empty:
        # 保存数据
        success = data_manager.save_daily_data(symbol, df, market)

        if success:
            logger.info(f"✓ 成功保存 {len(df)} 条数据")
            logger.info(f"  日期范围: {df.index.min()} 至 {df.index.max()}")
            logger.info(f"  文件路径: {data_manager._get_daily_file_path(symbol, market)}")
        else:
            logger.error("✗ 保存数据失败")
    else:
        logger.error("✗ 未获取到数据")


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(
        description='期货数据下载脚本',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  %(prog)s --market FUTURES_CN
  %(prog)s --market FUTURES_US --index commodity
  %(prog)s --all
  %(prog)s --market FUTURES_CN --symbol AU0
  %(prog)s --market FUTURES_US --symbol CL=F --start 2023-01-01
        '''
    )

    parser.add_argument(
        '--market',
        type=str,
        choices=['FUTURES_CN', 'FUTURES_US'],
        help='市场类型: FUTURES_CN (中国期货), FUTURES_US (美国期货)'
    )

    parser.add_argument(
        '--all',
        action='store_true',
        help='下载所有期货市场（中国+美国）'
    )

    parser.add_argument(
        '--symbol',
        type=str,
        help='期货代码（单只期货下载）'
    )

    parser.add_argument(
        '--index',
        type=str,
        default=None,
        help='类别筛选器'
    )

    parser.add_argument(
        '--start',
        type=str,
        default='2020-01-01',
        help='开始日期 (YYYY-MM-DD)，默认 2020-01-01'
    )

    parser.add_argument(
        '--end',
        type=str,
        default=None,
        help='结束日期 (YYYY-MM-DD)，默认今天'
    )

    args = parser.parse_args()

    # 验证参数
    if not args.market and not args.all:
        parser.error("必须指定 --market 或 --all")

    if args.symbol and args.all:
        parser.error("--symbol 和 --all 不能同时使用")

    # 执行下载
    start_time = datetime.now()
    logger.info(f"开始时间: {start_time}")
    logger.info("")

    try:
        if args.all:
            # 下载所有市场
            markets = [
                (MarketType.FUTURES_CN, 'all'),
                (MarketType.FUTURES_US, 'all')
            ]

            for market, index_filter in markets:
                download_market_futures(
                    market=market,
                    index_filter=index_filter,
                    start_date=args.start,
                    end_date=args.end
                )

        elif args.symbol:
            # 下载单个期货
            market = MarketType[args.market]
            download_single_future(
                market=market,
                symbol=args.symbol,
                start_date=args.start,
                end_date=args.end
            )

        else:
            # 下载整个市场
            market = MarketType[args.market]
            download_market_futures(
                market=market,
                index_filter=args.index,
                start_date=args.start,
                end_date=args.end
            )

        # 完成
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        logger.info("")
        logger.info("=" * 70)
        logger.info(f"全部完成！耗时: {duration:.1f} 秒")
        logger.info("=" * 70)

    except KeyboardInterrupt:
        logger.info("\n用户中断下载")
    except Exception as e:
        logger.error(f"下载过程出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
