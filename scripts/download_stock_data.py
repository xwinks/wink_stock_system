"""
统一的股票数据下载脚本

支持A股、港股、美股的数据下载，使用UnifiedCrawler提供统一接口。
所有数据保存到 data/unified/ 目录结构中。

Usage:
    # 下载A股（默认沪深300）
    python scripts/download_stock_data.py --market A_SHARE

    # 下载港股（恒生指数）
    python scripts/download_stock_data.py --market HK_STOCK --index hsi

    # 下载美股（标普500）
    python scripts/download_stock_data.py --market US_STOCK --index sp500

    # 下载所有市场
    python scripts/download_stock_data.py --all

    # 下载单只股票
    python scripts/download_stock_data.py --market A_SHARE --symbol 000001

    # 指定时间范围
    python scripts/download_stock_data.py --market A_SHARE --start 2020-01-01 --end 2024-12-31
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
        logging.FileHandler('data_download.log')
    ]
)
logger = logging.getLogger(__name__)


def download_market_stocks(
    market: MarketType,
    index_filter: Optional[str] = None,
    start_date: str = '2015-01-01',
    end_date: Optional[str] = None,
    save_dir: str = None
):
    """
    下载指定市场的股票数据

    Args:
        market: 市场类型
        index_filter: 指数筛选器
            - A股: hs300 (沪深300), zz500 (中证500), all (全部A股)
            - 港股: hsi (恒生指数), all (全部港股)
            - 美股: sp500 (标普500), nasdaq100 (纳斯达克100), all (主要美股)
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
    logger.info(f"指数筛选: {index_filter or '默认'}")
    logger.info(f"时间范围: {start_date} 至 {end_date}")
    logger.info(f"保存目录: {daily_path}")
    logger.info("=" * 70)

    # 创建爬虫实例
    crawler = UnifiedCrawler(market=market)
    data_manager = DataManager()

    # 获取股票列表
    logger.info(f"正在获取{market.value}股票列表...")
    try:
        stocks = crawler.get_stock_list(index_filter=index_filter)
    except Exception as e:
        logger.error(f"获取股票列表失败: {e}")
        return

    if not stocks:
        logger.error("获取股票列表失败或列表为空")
        return

    logger.info(f"获取到 {len(stocks)} 只股票")

    # 批量下载
    success_count = 0
    fail_count = 0
    skip_count = 0

    results = crawler.batch_fetch(
        symbols=[s['symbol'] for s in stocks],
        start_date=start_date,
        end_date=end_date,
        show_progress=True
    )

    # 创建股票名称映射
    stock_name_map = {s['symbol']: s.get('name', '') for s in stocks}

    # 保存数据
    for symbol, df in results.items():
        if df is not None and not df.empty:
            # 使用DataManager保存到unified结构，包含股票名称
            try:
                stock_name = stock_name_map.get(symbol, '')
                data_manager.save_daily_data(
                    symbol=symbol,
                    data=df,
                    market=market,
                    mode='overwrite',
                    stock_name=stock_name
                )
                success_count += 1
                logger.info(f"已保存: {symbol} - {stock_name} ({len(df)} 条数据)")
            except Exception as e:
                logger.error(f"保存失败: {symbol}, 错误: {e}")
                fail_count += 1
        else:
            skip_count += 1
            logger.warning(f"下载数据为空: {symbol}")

    # 统计结果
    logger.info("=" * 70)
    logger.info(f"{market.value}下载完成！")
    logger.info(f"总计: {len(stocks)} 只股票")
    logger.info(f"成功: {success_count} 只")
    logger.info(f"失败: {fail_count} 只")
    logger.info(f"跳过: {skip_count} 只")
    if success_count > 0:
        logger.info(f"成功率: {success_count/(success_count+fail_count)*100:.1f}%")
    logger.info(f"数据保存在: {daily_path.absolute()}")
    logger.info("=" * 70)


def download_single_stock(
    market: MarketType,
    symbol: str,
    start_date: str = '2015-01-01',
    end_date: Optional[str] = None
):
    """
    下载单只股票的数据

    Args:
        market: 市场类型
        symbol: 股票代码
        start_date: 开始日期
        end_date: 结束日期
    """
    if end_date is None:
        end_date = datetime.now().strftime('%Y-%m-%d')

    logger.info(f"下载单只股票: {market.value} - {symbol}")
    logger.info(f"时间范围: {start_date} 至 {end_date}")

    # 创建爬虫和数据管理器
    crawler = UnifiedCrawler(market=market)
    data_manager = DataManager()

    # 下载数据
    df = crawler.fetch_daily_data(symbol, start_date, end_date)

    if df is not None and not df.empty:
        # 尝试获取股票名称
        stock_name = ''
        try:
            stocks = crawler.get_stock_list(index_filter=None)
            stock_dict = {s['symbol']: s.get('name', '') for s in stocks}
            stock_name = stock_dict.get(symbol, '')
            logger.info(f"股票名称: {stock_name}")
        except Exception as e:
            logger.warning(f"无法获取股票名称: {e}")

        # 保存数据，包含股票名称
        data_manager.save_daily_data(
            symbol=symbol,
            data=df,
            market=market,
            mode='overwrite',
            stock_name=stock_name
        )
        logger.info(f"成功保存 {symbol} - {stock_name} ({len(df)} 条数据)")
        logger.info(f"文件路径: {data_manager._get_daily_file_path(symbol, market)}")
    else:
        logger.error(f"下载失败: {symbol}")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description='统一的股票数据下载脚本',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 下载A股（默认沪深300）
  python scripts/download_stock_data.py --market A_SHARE

  # 下载港股（恒生指数）
  python scripts/download_stock_data.py --market HK_STOCK --index hsi

  # 下载美股（标普500）
  python scripts/download_stock_data.py --market US_STOCK --index sp500

  # 下载所有市场
  python scripts/download_stock_data.py --all

  # 下载单只股票
  python scripts/download_stock_data.py --market A_SHARE --symbol 000001

  # 指定时间范围
  python scripts/download_stock_data.py --market A_SHARE --start 2020-01-01 --end 2024-12-31

指数筛选器说明:
  A股: hs300 (沪深300), zz500 (中证500), all (全部A股)
  港股: hsi (恒生指数), all (全部港股)
  美股: sp500 (标普500), nasdaq100 (纳斯达克100), all (主要美股)
        '''
    )

    parser.add_argument(
        '--market',
        type=str,
        choices=['A_SHARE', 'HK_STOCK', 'US_STOCK'],
        help='市场类型 (A_SHARE=A股, HK_STOCK=港股, US_STOCK=美股)'
    )

    parser.add_argument(
        '--symbol',
        type=str,
        help='股票代码（下载单只股票）'
    )

    parser.add_argument(
        '--index',
        type=str,
        default=None,
        help='指数筛选器'
    )

    parser.add_argument(
        '--start-date',
        type=str,
        default='2015-01-01',
        help='数据开始日期 (默认: 2015-01-01)'
    )

    parser.add_argument(
        '--end-date',
        type=str,
        default=None,
        help='数据结束日期 (默认: 今天)'
    )

    parser.add_argument(
        '--save-dir',
        type=str,
        default=None,
        help='数据保存目录 (默认: data/unified/{market}/daily/)'
    )

    parser.add_argument(
        '--all',
        action='store_true',
        help='下载所有市场（A股、港股、美股）'
    )

    args = parser.parse_args()

    try:
        if args.all:
            # 下载所有市场
            logger.info("开始批量下载所有市场数据...")

            # A股 - 沪深300
            download_market_stocks(
                market=MarketType.A_SHARE,
                index_filter='hs300',
                start_date=args.start_date,
                end_date=args.end_date
            )

            # 港股 - 恒生指数
            download_market_stocks(
                market=MarketType.HK_STOCK,
                index_filter='hsi',
                start_date=args.start_date,
                end_date=args.end_date
            )

            # 美股 - 标普500
            download_market_stocks(
                market=MarketType.US_STOCK,
                index_filter='sp500',
                start_date=args.start_date,
                end_date=args.end_date
            )

        elif args.market:
            # 下载指定市场
            market = MarketType[args.market]

            if args.symbol:
                # 下载单只股票
                download_single_stock(
                    market=market,
                    symbol=args.symbol,
                    start_date=args.start_date,
                    end_date=args.end_date
                )
            else:
                # 批量下载
                download_market_stocks(
                    market=market,
                    index_filter=args.index,
                    start_date=args.start_date,
                    end_date=args.end_date,
                    save_dir=args.save_dir
                )
        else:
            parser.print_help()

    except KeyboardInterrupt:
        logger.info("\n用户中断下载")
        sys.exit(130)
    except Exception as e:
        logger.error(f"下载过程发生错误: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
