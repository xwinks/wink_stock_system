"""
A股分钟级数据下载脚本

使用Baostock免费API下载A股分钟级别历史数据。
Baostock提供从1999年开始的完整A股历史数据，完全免费。

支持的频率：
- 5min: 5分钟K线
- 15min: 15分钟K线
- 30min: 30分钟K线
- 60min: 60分钟K线

Usage:
    # 下载沪深300的5分钟数据
    python scripts/download_a_stock_minute_data.py --frequency 5min --index hs300

    # 下载所有A股的5分钟数据
    python scripts/download_a_stock_minute_data.py --frequency 5min --index all

    # 下载单只股票
    python scripts/download_a_stock_minute_data.py --frequency 5min --symbol 000001

    # 指定日期范围
    python scripts/download_a_stock_minute_data.py --frequency 5min --start 2020-01-01 --end 2024-12-31
"""

import sys
import logging
import time
import random
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    import baostock as bs
    import pandas as pd
except ImportError as e:
    print(f"缺少依赖库: {e}")
    print("请运行: pip install baostock pandas")
    sys.exit(1)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/download_minute.log')
    ]
)
logger = logging.getLogger(__name__)


class BaostockMinuteCrawler:
    """Baostock分钟数据爬虫"""

    def __init__(self, frequency: str = '5'):
        """
        初始化爬虫

        Args:
            frequency: 数据频率
                '5' = 5分钟
                '15' = 15分钟
                '30' = 30分钟
                '60' = 60分钟
        """
        self.frequency = frequency
        self.frequency_name = f'{frequency}min'

        # 登录Baostock
        self.lg = bs.login()
        if self.lg.error_code != '0':
            raise ConnectionError(f"Baostock登录失败: {self.lg.error_msg}")

        logger.info(f"Baostock登录成功 (频率: {self.frequency_name})")

    def __del__(self):
        """退出登录"""
        if hasattr(self, 'lg'):
            bs.logout(self.lg)

    def fetch_minute_data(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        chunk_months: int = 6
    ) -> Optional[pd.DataFrame]:
        """
        获取分钟数据（支持分批获取避免API限制）

        Args:
            symbol: 股票代码（Baostock格式，如 "sh.600000"）
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            chunk_months: 每批次获取的月数（默认6个月）

        Returns:
            pd.DataFrame or None
        """
        all_data = []

        # 将日期范围拆分成小段
        current_start = datetime.strptime(start_date, '%Y-%m-%d')
        final_end = datetime.strptime(end_date, '%Y-%m-%d')

        while current_start < final_end:
            # 计算当前批次的结束日期（增加chunk_months个月）
            current_end = current_start + timedelta(days=chunk_months * 30)
            if current_end > final_end:
                current_end = final_end

            try:
                # 格式化日期
                start_str = current_start.strftime('%Y-%m-%d')
                end_str = current_end.strftime('%Y-%m-%d')

                logger.info(f"  获取 {symbol} 数据: {start_str} 到 {end_str}")

                rs = bs.query_history_k_data_plus(
                    symbol,
                    "date,time,code,open,high,low,close,volume,amount",
                    start_date=start_str,
                    end_date=end_str,
                    frequency=self.frequency,
                    adjustflag="2"  # 2：前复权
                )

                if rs.error_code != '0':
                    # 如果是未登录错误，尝试重新登录
                    if '用户未登录' in rs.error_msg or 'not login' in rs.error_msg.lower():
                        logger.warning(f"连接断开，尝试重新登录: {symbol}")
                        bs.logout(self.lg)
                        self.lg = bs.login()
                        if self.lg.error_code == '0':
                            logger.info("重新登录成功，重试下载")
                            # 重试一次
                            rs = bs.query_history_k_data_plus(
                                symbol,
                                "date,time,code,open,high,low,close,volume,amount",
                                start_date=start_str,
                                end_date=end_str,
                                frequency=self.frequency,
                                adjustflag="2"
                            )
                            if rs.error_code != '0':
                                logger.warning(f"重试后仍然失败: {symbol}, 错误: {rs.error_msg}")
                                # 跳过这一批次，继续下一个
                                current_start = current_end + timedelta(days=1)
                                continue
                        else:
                            logger.error(f"重新登录失败: {self.lg.error_msg}")
                            return None
                    else:
                        logger.warning(f"获取失败: {symbol}, 错误: {rs.error_msg}")
                        # 跳过这一批次，继续下一个
                        current_start = current_end + timedelta(days=1)
                        continue

                # 转换为DataFrame
                df_chunk = pd.DataFrame(rs.data, columns=rs.fields)

                if not df_chunk.empty:
                    # 数据类型转换
                    # Baostock时间格式：time='20240102093500000'
                    # 格式：YYYYMMDDHHMMSSsss，需要拼接为：2024-01-02 09:35:00
                    df_chunk['time_clean'] = df_chunk['time'].str.slice(8, 10) + ':' + df_chunk['time'].str.slice(10, 12) + ':' + df_chunk['time'].str.slice(12, 14)
                    df_chunk['datetime'] = pd.to_datetime(df_chunk['date'] + ' ' + df_chunk['time_clean'])
                    df_chunk.drop(columns=['time_clean'], inplace=True)
                    df_chunk['open'] = pd.to_numeric(df_chunk['open'], errors='coerce')
                    df_chunk['high'] = pd.to_numeric(df_chunk['high'], errors='coerce')
                    df_chunk['low'] = pd.to_numeric(df_chunk['low'], errors='coerce')
                    df_chunk['close'] = pd.to_numeric(df_chunk['close'], errors='coerce')
                    df_chunk['volume'] = pd.to_numeric(df_chunk['volume'], errors='coerce')
                    df_chunk['amount'] = pd.to_numeric(df_chunk['amount'], errors='coerce')

                    # 删除空值
                    df_chunk.dropna(subset=['open', 'high', 'low', 'close', 'volume'], inplace=True)

                    # 只保留需要的列
                    df_chunk = df_chunk[['datetime', 'open', 'high', 'low', 'close', 'volume', 'amount']]

                    # 添加到总数据
                    all_data.append(df_chunk)
                    logger.info(f"    获取到 {len(df_chunk)} 条数据")

            except Exception as e:
                logger.error(f"获取数据异常: {symbol}, 错误: {e}")
                # 跳过这一批次，继续下一个
                current_start = current_end + timedelta(days=1)
                continue

            # 移动到下一个时间段
            current_start = current_end + timedelta(days=1)

        # 合并所有数据
        if not all_data:
            logger.warning(f"未获取到任何数据: {symbol}")
            return None

        df = pd.concat(all_data, ignore_index=True)

        # 按时间排序并去重
        df.sort_values('datetime', inplace=True)
        df.drop_duplicates(subset=['datetime'], inplace=True)

        logger.info(f"总计获取 {len(df)} 条数据 ({df['datetime'].min()} 到 {df['datetime'].max()})")

        return df

    def get_stock_list(self, index_filter: str = 'hs300') -> List[dict]:
        """
        获取股票列表

        Args:
            index_filter: 指数筛选
                'hs300': 沪深300
                'zz500': 中证500
                'all': 全部A股

        Returns:
            List[dict]: 股票列表
        """
        stocks = []

        try:
            if index_filter == 'hs300':
                rs = bs.query_hs300_stocks()
            elif index_filter == 'zz500':
                rs = bs.query_zz500_stocks()
            elif index_filter == 'all':
                rs = bs.query_stock_basic()
            else:
                logger.warning(f"不支持的筛选器: {index_filter}, 使用沪深300")
                rs = bs.query_hs300_stocks()

            if rs.error_code != '0':
                logger.error(f"获取股票列表失败: {rs.error_msg}")
                return []

            for row in rs.data:
                # query_stock_basic() 返回的列：['code', 'code_name', 'ipoDate', 'outDate', 'type', 'status']
                # query_hs300_stocks() / query_zz500_stocks() 返回：['code', 'code_name']
                code = row[0]  # Baostock格式代码（如 sh.600000）
                name = row[1] if len(row) > 1 else ''
                type_val = row[4] if len(row) > 4 else '1'  # 证券类型：1=股票, 2=指数（仅 query_stock_basic 有此列）

                # 对于 'all' 模式，过滤掉指数和ETF
                if index_filter == 'all':
                    # 只保留类型为股票的（type_val == '1'）
                    # 同时排除指数代码（通常以特定模式开头）
                    if type_val != '1':  # 非股票类型
                        continue

                    # 排除明显的指数代码
                    # 上证指数通常以 000, 001, 002 开头（sh.000001, sh.000300等）
                    # 深证指数通常以 399 开头（sz.399001, sz.399006等）
                    clean_code = code.split('.')[-1]

                    # 排除指数代码段
                    is_index = False
                    if clean_code.startswith('399') or clean_code.startswith('880'):
                        is_index = True
                    elif clean_code.startswith('000') and len(clean_code) == 6:
                        # 检查是否为指数代码段（000001-000100通常为指数）
                        try:
                            code_num = int(clean_code)
                            if code_num <= 100:
                                is_index = True
                        except ValueError:
                            pass

                    if is_index:
                        continue

                # 去除市场前缀，得到标准代码
                clean_code = code.split('.')[-1]

                stocks.append({
                    'code': code,  # Baostock格式
                    'symbol': clean_code,  # 标准格式
                    'name': name
                })

            logger.info(f"获取到 {len(stocks)} 只股票")

        except Exception as e:
            logger.error(f"获取股票列表异常: {e}")

        return stocks

    def batch_download(
        self,
        stocks: List[dict],
        start_date: str,
        end_date: str,
        output_dir: Path,
        delay: float = 0.3,
        force: bool = False
    ):
        """
        批量下载分钟数据

        Args:
            stocks: 股票列表
            start_date: 开始日期
            end_date: 结束日期
            output_dir: 输出目录
            delay: 请求延迟（秒）
            force: 是否强制覆盖已存在的文件
        """
        output_dir = Path(output_dir) / self.frequency_name
        output_dir.mkdir(parents=True, exist_ok=True)

        logger.info("=" * 70)
        logger.info(f"开始批量下载 {len(stocks)} 只股票的{self.frequency_name}数据")
        logger.info(f"日期范围: {start_date} 至 {end_date}")
        logger.info(f"输出目录: {output_dir.absolute()}")
        logger.info("=" * 70)

        success_count = 0
        fail_count = 0
        skip_count = 0

        for i, stock in enumerate(stocks, 1):
            symbol = stock['symbol']
            code = stock['code']
            name = stock.get('name', '')

            # 进度显示
            if i % 10 == 0 or i == len(stocks):
                logger.info(
                    f"进度: {i}/{len(stocks)} ({i/len(stocks)*100:.1f}%) | "
                    f"成功:{success_count} 跳过:{skip_count} 失败:{fail_count}"
                )

            # 检查文件是否已存在
            output_file = output_dir / f"{symbol}.parquet"
            if output_file.exists() and not force:
                skip_count += 1
                continue

            # 下载数据
            df = self.fetch_minute_data(code, start_date, end_date)

            if df is not None and not df.empty:
                try:
                    # 保存为parquet格式
                    df.to_parquet(output_file, compression='snappy')
                    success_count += 1

                    if success_count % 50 == 0:
                        logger.info(f"已保存: {symbol} - {name} ({len(df)} 条)")
                except Exception as e:
                    logger.error(f"保存失败: {symbol}, 错误: {e}")
                    fail_count += 1
            else:
                fail_count += 1

            # 延时避免请求过快
            if i < len(stocks):
                time.sleep(delay + random.uniform(0.1, 0.3))

        # 统计结果
        logger.info("=" * 70)
        logger.info(f"下载完成！")
        logger.info(f"总计: {len(stocks)} 只股票")
        logger.info(f"成功: {success_count} 只")
        logger.info(f"跳过: {skip_count} 只")
        logger.info(f"失败: {fail_count} 只")
        if success_count > 0:
            logger.info(f"成功率: {success_count/(success_count+fail_count)*100:.1f}%")
        logger.info(f"数据保存在: {output_dir.absolute()}")
        logger.info("=" * 70)


def convert_frequency(frequency: str) -> str:
    """
    转换频率格式

    Args:
        frequency: '5min', '15min', '30min', '60min'

    Returns:
        '5', '15', '30', '60'
    """
    freq_map = {
        '5min': '5',
        '15min': '15',
        '30min': '30',
        '60min': '60'
    }
    return freq_map.get(frequency, frequency)


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description='A股分钟数据下载脚本',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 下载沪深300的5分钟数据
  python scripts/download_a_stock_minute_data.py --frequency 5min --index hs300

  # 下载所有A股的5分钟数据
  python scripts/download_a_stock_minute_data.py --frequency 5min --index all

  # 下载单只股票
  python scripts/download_a_stock_minute_data.py --frequency 5min --symbol 000001

  # 指定日期范围
  python scripts/download_a_stock_minute_data.py --frequency 5min --start 2020-01-01 --end 2024-12-31

支持的频率:
  5min, 15min, 30min, 60min

支持的指数:
  hs300 (沪深300), zz500 (中证500), all (全部A股)
        '''
    )

    parser.add_argument(
        '--frequency',
        type=str,
        default='5min',
        choices=['5min', '15min', '30min', '60min'],
        help='数据频率 (默认: 5min)'
    )

    parser.add_argument(
        '--index',
        type=str,
        default='hs300',
        choices=['hs300', 'zz500', 'all'],
        help='指数筛选器 (默认: hs300)'
    )

    parser.add_argument(
        '--symbol',
        type=str,
        help='单只股票代码 (6位数字)'
    )

    parser.add_argument(
        '--start-date',
        type=str,
        default='2019-01-01',
        help='开始日期 (默认: 2019-01-01)'
    )

    parser.add_argument(
        '--end-date',
        type=str,
        default=None,
        help='结束日期 (默认: 今天)'
    )

    parser.add_argument(
        '--output-dir',
        type=str,
        default='data/a_stock_minute_baostock',
        help='输出目录 (默认: data/a_stock_minute_baostock)'
    )

    parser.add_argument(
        '--delay',
        type=float,
        default=0.3,
        help='请求延迟（秒） (默认: 0.3)'
    )

    parser.add_argument(
        '--force',
        action='store_true',
        help='强制覆盖已存在的文件'
    )

    args = parser.parse_args()

    # 设置结束日期
    if args.end_date is None:
        end_date = datetime.now().strftime('%Y-%m-%d')
    else:
        end_date = args.end_date

    # 创建logs目录
    Path('logs').mkdir(exist_ok=True)

    try:
        # 转换频率
        freq_code = convert_frequency(args.frequency)

        # 创建爬虫实例
        crawler = BaostockMinuteCrawler(frequency=freq_code)

        if args.symbol:
            # 下载单只股票
            logger.info(f"下载单只股票: {args.symbol} ({args.frequency})")
            logger.info(f"日期范围: {args.start_date} 至 {end_date}")

            # 转换为Baostock格式
            if args.symbol.startswith('6') or args.symbol.startswith('5'):
                code = f"sh.{args.symbol}"
            else:
                code = f"sz.{args.symbol}"

            df = crawler.fetch_minute_data(code, args.start_date, end_date)

            if df is not None and not df.empty:
                output_dir = Path(args.output_dir) / args.frequency
                output_dir.mkdir(parents=True, exist_ok=True)
                output_file = output_dir / f"{args.symbol}.parquet"

                # 检查文件是否已存在
                if output_file.exists() and not args.force:
                    logger.info(f"文件已存在，使用 --force 强制覆盖: {output_file}")
                else:
                    df.to_parquet(output_file)
                    logger.info(f"成功保存: {output_file} ({len(df)} 条)")
            else:
                logger.error("下载失败或无数据")

        else:
            # 批量下载
            # 获取股票列表
            stocks = crawler.get_stock_list(index_filter=args.index)

            if not stocks:
                logger.error("获取股票列表失败")
                sys.exit(1)

            # 批量下载
            crawler.batch_download(
                stocks=stocks,
                start_date=args.start_date,
                end_date=end_date,
                output_dir=Path(args.output_dir),
                delay=args.delay,
                force=args.force
            )

    except KeyboardInterrupt:
        logger.info("\n用户中断下载")
        sys.exit(130)
    except Exception as e:
        logger.error(f"下载过程发生错误: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
