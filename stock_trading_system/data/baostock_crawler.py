"""
DEPRECATED: Baostock数据获取模块

⚠️ 推荐使用 UnifiedCrawler (unified_crawler.py) 获取A股数据

BaostockCrawler 保留用于兼容性和作为备选数据源。
新代码应使用 UnifiedCrawler，它提供了：
- 统一的接口支持多市场（A股、港股、美股）
- 更好的错误处理和重试机制
- 更灵活的数据格式支持
- 更好的日志和进度显示

使用示例：
    from stock_trading_system.data.unified_crawler import UnifiedCrawler, MarketType

    crawler = UnifiedCrawler(market=MarketType.A_SHARE)
    df = crawler.fetch_daily_data('000001', '2024-01-01', '2024-12-31')

---

原始说明：

使用Baostock免费API获取A股历史数据。
Baostock是一个免费的证券数据平台，无需注册，提供完整的A股历史数据。
"""

import pandas as pd
import baostock as bs
import logging
from typing import Optional, List, Dict, Union
from datetime import datetime, timedelta
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BaostockCrawler:
    """
    Baostock数据爬虫

    使用免费的Baostock API获取A股历史数据。

    Attributes:
        lg: Baostock登录对象
    """

    # 标准化的列名
    STANDARD_COLUMNS = ['date', 'open', 'high', 'low', 'close', 'volume']

    def __init__(self):
        """初始化Baostock爬虫"""
        self.lg = bs.login()
        if self.lg.error_code != '0':
            raise ConnectionError(f"Baostock登录失败: {self.lg.error_msg}")

        logger.info("Baostock登录成功")

    def __del__(self):
        """析构函数，退出登录"""
        if hasattr(self, 'lg'):
            bs.logout(self.lg)

    def fetch_daily_data(
        self,
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        frequency: str = 'd'
    ) -> Optional[pd.DataFrame]:
        """
        获取日线数据

        Args:
            symbol: 股票代码（如 "sh.600000" 或 "sz.000001"）
            start_date: 开始日期（格式：YYYY-MM-DD）
            end_date: 结束日期（格式：YYYY-MM-DD）
            frequency: 数据频率，d=日k线，w=周，m=月

        Returns:
            pd.DataFrame: 标准格式的股票数据，索引为日期
                        包含列：date, open, high, low, close, volume
            如果获取失败返回None

        Examples:
            >>> crawler = BaostockCrawler()
            >>> df = crawler.fetch_daily_data("sh.600000", "2024-01-01", "2024-12-31")
        """
        # 设置默认日期范围
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=365*10)).strftime('%Y-%m-%d')

        logger.info(f"获取Baostock数据: {symbol}, {start_date} 至 {end_date}")

        # 获取数据
        rs = bs.query_history_k_data_plus(
            symbol,
            "date,open,high,low,close,volume",
            start_date=start_date,
            end_date=end_date,
            frequency=frequency,
            adjustflag="2"  # 2：前复权
        )

        if rs.error_code != '0':
            logger.error(f"Baostock获取数据失败: {rs.error_msg}")
            return None

        # 转换为DataFrame
        df = pd.DataFrame(rs.data, columns=rs.fields)

        if df.empty:
            logger.warning(f"未获取到数据: {symbol}")
            return None

        # 数据类型转换（处理空值）
        df['date'] = pd.to_datetime(df['date'])
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        # 删除包含空值的行
        df.dropna(inplace=True)

        # 转换为float
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = df[col].astype(float)

        # 只保留标准列（在设置索引前）
        df = df[self.STANDARD_COLUMNS]

        # 设置日期为索引
        df.set_index('date', inplace=True)
        df.sort_index(inplace=True)

        logger.info(f"成功获取 {len(df)} 条数据")

        return df

    def get_stock_list(self) -> List[Dict[str, str]]:
        """
        获取所有A股列表

        Returns:
            List[Dict]: 股票列表，每个字典包含:
                - 'code': 股票代码（如 sh.600000）
                - 'name': 股票名称
        """
        logger.info("获取A股股票列表...")

        # 获取沪深300成分股
        rs = bs.query_hs300_stocks()

        if rs.error_code != '0':
            logger.error(f"获取沪深300失败: {rs.error_msg}")
            return []

        # 转换为列表
        stocks = []
        for row in rs.data:
            code, name = row[1], row[2]  # rs.fields的索引1和2对应code和name
            stocks.append({
                'symbol': code,
                'name': name
            })

        logger.info(f"成功获取 {len(stocks)} 只沪深300股票")

        return stocks

    def batch_fetch(
        self,
        symbols: List[str],
        start_date: str = '2015-01-01',
        end_date: Optional[str] = None,
        show_progress: bool = True
    ) -> Dict[str, Optional[pd.DataFrame]]:
        """
        批量获取多只股票的数据

        Args:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            show_progress: 是否显示进度

        Returns:
            Dict[str, pd.DataFrame]: 字典，键为股票代码，值为对应的数据
        """
        results = {}
        total = len(symbols)
        success_count = 0
        fail_count = 0

        logger.info(f"开始批量获取 {total} 只股票的数据...")

        for i, symbol in enumerate(symbols, 1):
            if show_progress and (i % 10 == 0 or i == total):
                logger.info(f"进度: {i}/{total} ({i/total*100:.1f}%) | 成功:{success_count} 失败:{fail_count}")

            df = self.fetch_daily_data(symbol, start_date, end_date)
            results[symbol] = df

            if df is not None:
                success_count += 1
            else:
                fail_count += 1

            # 添加延时避免请求过快
            if i < total:
                import time
                time.sleep(0.3)

        logger.info(f"批量获取完成! 成功: {success_count}, 失败: {fail_count}")

        return results


def convert_symbol_to_baostock(symbol: str) -> str:
    """
    将标准股票代码转换为Baostock格式

    Args:
        symbol: 标准格式的股票代码（如 "600000" 或 "000001"）

    Returns:
        str: Baostock格式的代码（如 "sh.600000" 或 "sz.000001"）

    Examples:
        >>> convert_symbol_to_baostock("600000")
        'sh.600000'
        >>> convert_symbol_to_baostock("000001")
        'sz.000001'
    """
    if symbol.startswith('6') or symbol.startswith('5'):
        return f"sh.{symbol}"
    elif symbol.startswith('0') or symbol.startswith('3'):
        return f"sz.{symbol}"
    else:
        raise ValueError(f"无法识别的股票代码: {symbol}")


def convert_symbol_from_baostock(symbol: str) -> str:
    """
    将Baostock格式的股票代码转换为标准格式

    Args:
        symbol: Baostock格式的代码（如 "sh.600000"）

    Returns:
        str: 标准格式的代码（如 "600000"）

    Examples:
        >>> convert_symbol_from_baostock("sh.600000")
        '600000'
    """
    return symbol.split('.')[-1]


# 测试代码
if __name__ == '__main__':
    print("Baostock数据获取测试")
    print("=" * 60)

    try:
        # 创建爬虫实例
        crawler = BaostockCrawler()

        # 测试获取单只股票数据
        print("\n1. 测试获取平安银行数据（000001）")
        df = crawler.fetch_daily_data(
            symbol="sz.000001",
            start_date="2024-01-01",
            end_date="2024-12-31"
        )

        if df is not None:
            print(f"成功获取 {len(df)} 条数据")
            print("\n数据预览:")
            print(df.head())
            print(f"\n数据类型:\n{df.dtypes}")
        else:
            print("获取数据失败")

        # 测试获取股票列表
        print("\n2. 测试获取沪深300股票列表")
        stocks = crawler.get_stock_list()
        print(f"获取到 {len(stocks)} 只股票")
        if stocks:
            print(f"示例股票: {stocks[:5]}")

    except Exception as e:
        print(f"测试失败: {e}")
