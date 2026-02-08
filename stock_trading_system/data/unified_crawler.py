"""
统一股票/期货数据爬虫模块

支持多个市场的股票和期货数据获取：
- A股：使用Baostock库
- 港股：使用yfinance库
- 美股：使用yfinance库
- 中国期货：使用AkShare库
- 美国期货：使用yfinance库

提供统一的接口，返回标准化的pandas DataFrame格式。
包含错误处理、重试机制和日志记录。
"""

import pandas as pd
import numpy as np
import logging
import time
import random
from datetime import datetime, timedelta
from typing import Optional, Union, List, Dict
from enum import Enum

# 尝试导入第三方库，如果不存在则提供友好的错误提示
try:
    import baostock as bs
except ImportError:
    bs = None
    logging.warning("Baostock未安装，A股数据获取功能将不可用。请使用: pip install baostock")

try:
    import yfinance as yf
except ImportError:
    yf = None
    logging.warning("yfinance未安装，港股和美股数据获取功能将不可用。请使用: pip install yfinance")

try:
    import requests
except ImportError:
    requests = None
    logging.warning("requests未安装，部分功能可能受影响。请使用: pip install requests")

try:
    import akshare as ak
except ImportError:
    ak = None
    logging.warning("AkShare未安装，中国期货数据获取功能将不可用。请使用: uv add akshare")


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MarketType(Enum):
    """市场类型枚举"""
    A_SHARE = "A_SHARE"  # A股
    HK_STOCK = "HK_STOCK"  # 港股
    US_STOCK = "US_STOCK"  # 美股
    FUTURES_CN = "FUTURES_CN"  # 中国期货
    FUTURES_US = "FUTURES_US"  # 美国期货


class UnifiedCrawler:
    """
    统一股票数据爬虫

    支持A股、港股、美股的日线数据获取。
    所有市场返回统一的数据格式，便于与现有系统集成。

    Attributes:
        market: 市场类型
        max_retries: 最大重试次数
        retry_delay: 重试延迟（秒）
        timeout: 请求超时时间（秒）
        lg: Baostock登录对象（仅A股）
    """

    # 标准化的列名映射
    STANDARD_COLUMNS = ['date', 'open', 'high', 'low', 'close', 'volume']

    def __init__(
        self,
        market: MarketType,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        timeout: int = 30
    ):
        """
        初始化统一爬虫

        Args:
            market: 市场类型（A股、港股、美股）
            max_retries: 失败重试次数，默认3次
            retry_delay: 重试基础延迟（秒），实际延迟会加入随机扰动
            timeout: 请求超时时间（秒）
        """
        self.market = market
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.timeout = timeout

        # 对于A股，初始化Baostock连接
        self.lg = None
        if market == MarketType.A_SHARE:
            self._init_baostock()

        logger.info(f"初始化{market.value}数据爬虫")

    def _init_baostock(self):
        """初始化Baostock连接"""
        if bs is None:
            raise ImportError("Baostock库未安装，无法获取A股数据。请运行: pip install baostock")

        self.lg = bs.login()
        if self.lg.error_code != '0':
            raise ConnectionError(f"Baostock登录失败: {self.lg.error_msg}")
        logger.info("Baostock登录成功")

    def __del__(self):
        """析构函数，退出Baostock登录"""
        if hasattr(self, 'lg') and self.lg is not None:
            try:
                bs.logout(self.lg)
            except:
                pass

    def fetch_daily_data(
        self,
        symbol: str,
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None,
        adjust: str = 'qfq'
    ) -> Optional[pd.DataFrame]:
        """
        获取日线数据

        Args:
            symbol: 股票代码
                - A股: 6位数字代码，如 "000001"
                - 港股: 5位数字代码，如 "00700" 或 "700.HK"
                - 美股: 交易代码，如 "AAPL"
            start_date: 开始日期，格式 YYYY-MM-DD 或 YYYYMMDD（A股）或datetime对象
            end_date: 结束日期，格式同上
            adjust: 复权类型（仅A股有效）
                - 'qfq': 前复权（默认）
                - 'hfq': 后复权
                - '': 不复权

        Returns:
            pd.DataFrame: 标准格式的股票数据，包含列：
                - date: 日期（DatetimeIndex）
                - open: 开盘价
                - high: 最高价
                - low: 最低价
                - close: 收盘价
                - volume: 成交量
            如果获取失败返回None

        Raises:
            ValueError: 参数错误
            ConnectionError: 网络连接错误
        """
        # 参数标准化
        start_date, end_date = self._normalize_dates(start_date, end_date)

        logger.info(f"获取{self.market.value}数据: {symbol}, {start_date} 至 {end_date}")

        # 根据市场类型调用不同的获取方法
        if self.market == MarketType.A_SHARE:
            df = self._fetch_a_share(symbol, start_date, end_date, adjust)
        elif self.market == MarketType.HK_STOCK:
            df = self._fetch_hk_stock(symbol, start_date, end_date)
        elif self.market == MarketType.US_STOCK:
            df = self._fetch_us_stock(symbol, start_date, end_date)
        elif self.market == MarketType.FUTURES_CN:
            df = self._fetch_cn_futures(symbol, start_date, end_date)
        elif self.market == MarketType.FUTURES_US:
            df = self._fetch_us_futures(symbol, start_date, end_date)
        else:
            raise ValueError(f"不支持的市场类型: {self.market}")

        # 数据标准化
        if df is not None and not df.empty:
            df = self._standardize_dataframe(df)
            logger.info(f"成功获取 {len(df)} 条数据")
        else:
            logger.warning(f"未获取到数据: {symbol}")

        return df

    def _normalize_dates(
        self,
        start_date: Optional[Union[str, datetime]],
        end_date: Optional[Union[str, datetime]]
    ) -> tuple:
        """
        标准化日期参数

        Args:
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            tuple: (start_date_str, end_date_str) 格式为YYYY-MM-DD
        """
        # 默认日期范围
        if end_date is None:
            end_date = datetime.now()
        if start_date is None:
            # 默认从2000年开始
            start_date = datetime(2000, 1, 1)

        # 转换为datetime对象
        if isinstance(start_date, str):
            # A股使用YYYYMMDD格式
            if len(start_date) == 8 and self.market == MarketType.A_SHARE:
                start_date = datetime.strptime(start_date, '%Y%m%d')
            else:
                start_date = pd.to_datetime(start_date)
        if isinstance(end_date, str):
            if len(end_date) == 8 and self.market == MarketType.A_SHARE:
                end_date = datetime.strptime(end_date, '%Y%m%d')
            else:
                end_date = pd.to_datetime(end_date)

        # 转换为字符串
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d')

        return start_str, end_str

    def _fetch_a_share(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        adjust: str
    ) -> Optional[pd.DataFrame]:
        """
        获取A股数据（使用Baostock）

        Args:
            symbol: 6位股票代码
            start_date: YYYY-MM-DD格式
            end_date: YYYY-MM-DD格式
            adjust: 复权类型（忽略，Baostock默认前复权）

        Returns:
            pd.DataFrame: 原始数据
        """
        # 验证依赖
        if bs is None:
            raise ImportError("Baostock库未安装，无法获取A股数据。请运行: pip install baostock")

        # 验证股票代码格式
        if not self._validate_a_share_symbol(symbol):
            logger.error(f"无效的A股代码格式: {symbol}")
            return None

        # 转换为Baostock格式的股票代码
        bs_symbol = self._convert_symbol_to_baostock(symbol)

        # 重试机制
        for attempt in range(self.max_retries):
            try:
                # 使用Baostock获取历史数据
                rs = bs.query_history_k_data_plus(
                    bs_symbol,
                    "date,open,high,low,close,volume",
                    start_date=start_date,
                    end_date=end_date,
                    frequency="d",
                    adjustflag="2"  # 2：前复权
                )

                if rs.error_code != '0':
                    logger.warning(f"Baostock获取数据失败 (尝试 {attempt+1}/{self.max_retries}): {symbol}, 错误: {rs.error_msg}")
                    if attempt < self.max_retries - 1:
                        delay = self.retry_delay * (attempt + 1) + random.uniform(0.5, 1.5)
                        logger.debug(f"等待 {delay:.1f} 秒后重试...")
                        time.sleep(delay)
                        continue
                    else:
                        logger.error(f"获取A股数据失败，已达最大重试次数: {symbol}")
                        return None

                # 转换为DataFrame
                df = pd.DataFrame(rs.data, columns=rs.fields)

                if df.empty:
                    logger.warning(f"Baostock返回空数据: {symbol}")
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

                return df

            except Exception as e:
                logger.warning(f"获取A股数据失败 (尝试 {attempt+1}/{self.max_retries}): {symbol}, 错误: {str(e)[:100]}")

                # 如果还有重试机会，等待后重试
                if attempt < self.max_retries - 1:
                    delay = self.retry_delay * (attempt + 1) + random.uniform(0.5, 1.5)
                    logger.debug(f"等待 {delay:.1f} 秒后重试...")
                    time.sleep(delay)
                else:
                    logger.error(f"获取A股数据失败，已达最大重试次数: {symbol}")
                    return None

        return None

    def _convert_symbol_to_baostock(self, symbol: str) -> str:
        """
        将标准股票代码转换为Baostock格式

        Args:
            symbol: 标准格式的股票代码（如 "600000" 或 "000001"）

        Returns:
            str: Baostock格式的代码（如 "sh.600000" 或 "sz.000001"）
        """
        if symbol.startswith('6') or symbol.startswith('5'):
            return f"sh.{symbol}"
        elif symbol.startswith('0') or symbol.startswith('3'):
            return f"sz.{symbol}"
        else:
            raise ValueError(f"无法识别的股票代码: {symbol}")

    def _fetch_hk_stock(
        self,
        symbol: str,
        start_date: str,
        end_date: str
    ) -> Optional[pd.DataFrame]:
        """
        获取港股数据（使用yfinance）

        Args:
            symbol: 港股代码（如 "00700.HK" 或 "700.HK"）
            start_date: YYYY-MM-DD格式
            end_date: YYYY-MM-DD格式

        Returns:
            pd.DataFrame: 原始数据
        """
        # 验证依赖
        if yf is None:
            raise ImportError("yfinance库未安装，无法获取港股数据。请运行: pip install yfinance")

        # 标准化港股代码
        symbol = self._normalize_hk_symbol(symbol)

        for attempt in range(self.max_retries):
            try:
                # 创建股票对象
                ticker = yf.Ticker(symbol)

                # 获取历史数据
                df = ticker.history(
                    start=start_date,
                    end=end_date,
                    timeout=self.timeout
                )

                if df is not None and not df.empty:
                    # 重置索引，使日期成为列
                    df.reset_index(inplace=True)

                    # 重命名列为标准格式
                    df.rename(columns={
                        'Date': 'date',
                        'Open': 'open',
                        'High': 'high',
                        'Low': 'low',
                        'Close': 'close',
                        'Volume': 'volume'
                    }, inplace=True)

                    # 只保留需要的列
                    df = df[self.STANDARD_COLUMNS]

                    return df
                else:
                    logger.warning(f"yfinance返回空数据: {symbol}")
                    return None

            except Exception as e:
                logger.warning(f"获取港股数据失败 (尝试 {attempt+1}/{self.max_retries}): {symbol}, 错误: {str(e)[:100]}")

                if attempt < self.max_retries - 1:
                    delay = self.retry_delay * (attempt + 1) + random.uniform(0.5, 1.5)
                    logger.debug(f"等待 {delay:.1f} 秒后重试...")
                    time.sleep(delay)
                else:
                    logger.error(f"获取港股数据失败，已达最大重试次数: {symbol}")
                    return None

        return None

    def _fetch_us_stock(
        self,
        symbol: str,
        start_date: str,
        end_date: str
    ) -> Optional[pd.DataFrame]:
        """
        获取美股数据（使用yfinance）

        Args:
            symbol: 美股代码（如 "AAPL", "TSLA"）
            start_date: YYYY-MM-DD格式
            end_date: YYYY-MM-DD格式

        Returns:
            pd.DataFrame: 原始数据
        """
        # 验证依赖
        if yf is None:
            raise ImportError("yfinance库未安装，无法获取美股数据。请运行: pip install yfinance")

        for attempt in range(self.max_retries):
            try:
                # 创建股票对象
                ticker = yf.Ticker(symbol)

                # 获取历史数据
                df = ticker.history(
                    start=start_date,
                    end=end_date,
                    timeout=self.timeout
                )

                if df is not None and not df.empty:
                    # 重置索引，使日期成为列
                    df.reset_index(inplace=True)

                    # 重命名列为标准格式
                    df.rename(columns={
                        'Date': 'date',
                        'Open': 'open',
                        'High': 'high',
                        'Low': 'low',
                        'Close': 'close',
                        'Volume': 'volume'
                    }, inplace=True)

                    # 只保留需要的列
                    df = df[self.STANDARD_COLUMNS]

                    return df
                else:
                    logger.warning(f"yfinance返回空数据: {symbol}")
                    return None

            except Exception as e:
                logger.warning(f"获取美股数据失败 (尝试 {attempt+1}/{self.max_retries}): {symbol}, 错误: {str(e)[:100]}")

                if attempt < self.max_retries - 1:
                    delay = self.retry_delay * (attempt + 1) + random.uniform(0.5, 1.5)
                    logger.debug(f"等待 {delay:.1f} 秒后重试...")
                    time.sleep(delay)
                else:
                    logger.error(f"获取美股数据失败，已达最大重试次数: {symbol}")
                    return None

        return None

    def _validate_a_share_symbol(self, symbol: str) -> bool:
        """
        验证A股代码格式

        Args:
            symbol: 股票代码

        Returns:
            bool: 是否有效
        """
        return (
            isinstance(symbol, str)
            and len(symbol) == 6
            and symbol.isdigit()
        )

    def _normalize_hk_symbol(self, symbol: str) -> str:
        """
        标准化港股代码

        Args:
            symbol: 原始代码（可能是 "00700", "700", "0700.HK", "700.HK"）

        Returns:
            str: 标准化后的代码（如 "00700.HK"）
            - 纯数字代码会补零到5位并添加.HK后缀
            - 已有.HK后缀的代码会转为大写；如果数字部分不以0开头且不足5位，则补零到5位
        """
        symbol = symbol.upper()

        # 如果已经包含.HK后缀
        if '.HK' in symbol:
            # 提取数字部分
            code = symbol.replace('.HK', '')

            # 如果代码不以'0'开头且长度不足5位，补零到5位
            # 这样可以保留类似"0700.HK"这样已有前导零的格式
            if not code.startswith('0') and len(code) < 5:
                code = code.zfill(5)

            return f"{code}.HK"

        # 纯数字代码：去掉前导零后补零到5位
        code = symbol.lstrip('0').zfill(5)

        return f"{code}.HK"

    def _standardize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        标准化DataFrame格式

        执行以下操作：
        1. 转换日期列为datetime类型
        2. 将日期设为索引
        3. 按日期升序排序
        4. 确保数值列为float类型
        5. 数据验证

        Args:
            df: 原始数据框

        Returns:
            pd.DataFrame: 标准化后的数据框

        Raises:
            ValueError: 数据验证失败
        """
        df = df.copy()

        # 转换日期列
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)

        # 排序
        df.sort_index(inplace=True)

        # 确保数值列类型正确
        # 价格列转换为float，成交量列也转换为float以保持一致性
        numeric_columns = ['open', 'high', 'low', 'close', 'volume']
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').astype(float)

        # 数据验证
        self._validate_dataframe(df)

        return df

    def _validate_dataframe(self, df: pd.DataFrame) -> None:
        """
        验证数据完整性和有效性

        Args:
            df: 要验证的数据框

        Raises:
            ValueError: 数据验证失败
        """
        # 检查数据不为空
        if len(df) == 0:
            raise ValueError("数据框为空")

        # 检查必需列
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        missing_columns = set(required_columns) - set(df.columns)
        if missing_columns:
            raise ValueError(f"缺少必需的列: {missing_columns}")

        # 检查数据有效性
        if not (df['open'] > 0).all():
            logger.warning("发现非正的开盘价")
        if not (df['high'] > 0).all():
            logger.warning("发现非正的最高价")
        if not (df['low'] > 0).all():
            logger.warning("发现非正的最低价")
        if not (df['close'] > 0).all():
            logger.warning("发现非正的收盘价")
        if not (df['volume'] >= 0).all():
            logger.warning("发现负的成交量")

        # 检查价格关系
        invalid_high_low = df['high'] < df['low']
        if invalid_high_low.any():
            logger.warning(f"发现 {(invalid_high_low.sum())} 条最高价低于最低价的记录")

        invalid_close = (df['close'] > df['high']) | (df['close'] < df['low'])
        if invalid_close.any():
            logger.warning(f"发现 {(invalid_close.sum())} 条收盘价超出最高最低价范围的记录")

    def batch_fetch(
        self,
        symbols: List[str],
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None,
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

            # 添加随机延时避免请求过快
            if i < total:
                time.sleep(random.uniform(0.5, 1.5))

        logger.info(f"批量获取完成! 成功: {success_count}, 失败: {fail_count}")

        return results

    def get_stock_list(
        self,
        index_filter: Optional[str] = None
    ) -> List[Dict[str, str]]:
        """
        获取市场股票列表

        根据市场类型和指数筛选器自动获取股票列表。

        Args:
            index_filter: 指数筛选器
                - A股: 'hs300' (沪深300), 'zz500' (中证500), 'all' (全部A股)
                - 港股: 'hsi' (恒生指数成分股), 'all' (全部港股)
                - 美股: 'sp500' (标普500), 'nasdaq100' (纳斯达克100), 'all' (主要美股)
                - 默认为None，返回各市场的默认指数列表

        Returns:
            List[Dict[str, str]]: 股票列表，每个字典包含:
                - 'symbol': 股票代码
                - 'name': 股票名称
                如果获取失败返回空列表

        Examples:
            >>> crawler = UnifiedCrawler(market=MarketType.A_SHARE)
            >>> stocks = crawler.get_stock_list(index_filter='hs300')
            >>> print(len(stocks))  # 300
            >>> print(stocks[0])  # {'symbol': '000001', 'name': '平安银行'}
        >>>
        >>> Note: A股数据使用Baostock获取，它提供免费的A股历史数据接口。
        """
        logger.info(f"获取{self.market.value}列表，筛选器: {index_filter}")

        # 根据市场类型调用不同的获取方法
        if self.market == MarketType.A_SHARE:
            stocks = self._get_a_stock_list(index_filter or 'hs300')
        elif self.market == MarketType.HK_STOCK:
            stocks = self._get_hk_stock_list(index_filter or 'hsi')
        elif self.market == MarketType.US_STOCK:
            stocks = self._get_us_stock_list(index_filter or 'sp500')
        elif self.market == MarketType.FUTURES_CN:
            stocks = self._get_cn_futures_list(index_filter or 'all')
        elif self.market == MarketType.FUTURES_US:
            stocks = self._get_us_futures_list(index_filter or 'all')
        else:
            logger.error(f"不支持的市场类型: {self.market}")
            return []

        logger.info(f"成功获取 {len(stocks)} 个合约/股票")

        return stocks

    def _get_a_stock_list(self, index_filter: str) -> List[Dict[str, str]]:
        """
        获取A股股票列表

        Args:
            index_filter: 指数筛选器 ('hs300', 'zz500', 'all')

        Returns:
            List[Dict[str, str]]: 股票列表，包含 symbol 和 name
        """
        if bs is None:
            logger.error("Baostock未安装，无法获取A股列表")
            return []

        try:
            if index_filter == 'hs300':
                # 沪深300成分股
                logger.info("获取沪深300成分股...")
                rs = bs.query_hs300_stocks()

                if rs.error_code != '0':
                    logger.error(f"获取沪深300失败: {rs.error_msg}")
                    return []

                # 转换为列表
                stocks = []
                for row in rs.data:
                    code, name = row[1], row[2]
                    # 去掉市场前缀，只保留代码
                    code = code.split('.')[-1]
                    stocks.append({
                        'symbol': code,
                        'name': name,
                        'code': code  # 添加 code 字段用于 DataManager
                    })

                return stocks

            elif index_filter == 'zz500':
                # 中证500成分股
                logger.info("获取中证500成分股...")
                rs = bs.query_zz500_stocks()

                if rs.error_code != '0':
                    logger.error(f"获取中证500失败: {rs.error_msg}")
                    return []

                # 转换为列表
                stocks = []
                for row in rs.data:
                    code, name = row[1], row[2]
                    # 去掉市场前缀，只保留代码
                    code = code.split('.')[-1]
                    stocks.append({
                        'symbol': code,
                        'name': name,
                        'code': code
                    })

                return stocks

            elif index_filter == 'all':
                # 获取全部A股
                logger.info("获取全部A股列表...")
                stocks = []
                try:
                    # 使用query_stock_basic获取所有股票信息（不需要参数）
                    rs = bs.query_stock_basic()

                    if rs.error_code != '0':
                        logger.warning(f"获取全部A股失败: {rs.error_msg}，使用沪深300替代")
                        return self._get_a_stock_list('hs300')

                    # 解析结果，过滤出A股（排除ST、退市等）
                    for row in rs.data:
                        code = row[0]  # 股票代码，如 sh.600000
                        name = row[1]  # 股票名称
                        status_str = row[5]  # 上市状态

                        # 只保留正常上市状态的股票（status=1）
                        if status_str != '1':
                            continue  # 跳过退市或暂停上市的股票

                        # 检查是否为A股代码
                        clean_code = code.split('.')[-1]
                        if clean_code[0] in ['6', '5']:  # 沪市（6开头主板，5开头科创板等）
                            stocks.append({
                                'symbol': clean_code,
                                'name': name,
                                'code': clean_code
                            })
                        elif clean_code[0] in ['0', '3']:  # 深市（0开头主板/中小板，3开头创业板）
                            stocks.append({
                                'symbol': clean_code,
                                'name': name,
                                'code': clean_code
                            })
                        # 排除B股（200开头，900开头）

                    logger.info(f"获取到 {len(stocks)} 只A股")
                    return stocks if stocks else self._get_a_stock_list('hs300')

                except Exception as e:
                    logger.warning(f"获取全部A股失败: {e}，使用沪深300替代")
                    return self._get_a_stock_list('hs300')

            else:
                logger.warning(f"不支持的指数筛选器: {index_filter}，使用默认沪深300")
                return self._get_a_stock_list('hs300')

        except Exception as e:
            logger.error(f"获取A股列表失败: {e}")
            return []

        return []

    def _get_hk_stock_list(self, index_filter: str) -> List[Dict[str, str]]:
        """
        获取港股股票列表

        Args:
            index_filter: 指数筛选器 ('hsi', 'all')

        Returns:
            List[Dict[str, str]]: 股票列表，包含 symbol 和 name
        """
        if requests is None:
            logger.error("requests未安装，无法获取港股列表")
            return []

        try:
            if index_filter == 'hsi':
                # 恒生指数成分股 - 从 Wikipedia 获取
                logger.info("从Wikipedia获取恒生指数成分股...")
                url = 'https://en.wikipedia.org/wiki/Hang_Seng_Index'
                resp = requests.get(url, timeout=30)
                resp.raise_for_status()

                tables = pd.read_html(resp.text)
                # 找到包含成分股的表格
                df = None
                for table in tables:
                    if 'Ticker' in table.columns or 'Code' in table.columns:
                        df = table
                        break

                if df is None:
                    # 尝试使用最大的表格
                    df = max(tables, key=len)

                # 处理列名
                if 'Ticker' in df.columns:
                    df = df.rename(columns={'Ticker': 'symbol', 'Name': 'name'})
                    if 'Company' in df.columns:
                        df = df.rename(columns={'Company': 'name'})
                elif 'Code' in df.columns:
                    df = df.rename(columns={'Code': 'symbol', 'Name': 'name'})

                # 确保有 symbol 和 name 列
                if 'symbol' not in df.columns:
                    df = df.iloc[:, :2]
                    df.columns = ['symbol', 'name']

                # 标准化股票代码
                df['symbol'] = df['symbol'].astype(str).str.replace('.HK', '').str.zfill(5)
                df['symbol'] = df['symbol'] + '.HK'

                # 添加 code 字段
                df['code'] = df['symbol']

                return df[['symbol', 'name', 'code']].to_dict('records')

            elif index_filter == 'all':
                # 全部港股 - 获取港股主板所有股票
                logger.info("获取全部港股列表...")
                # 由于港股数量较多，这里使用多个来源的汇总
                # 1. 先获取恒生指数成分股
                hsi_stocks = self._get_hk_stock_list('hsi')

                # 2. 添加一些常见港股
                additional_stocks = [
                    {'symbol': '00941.HK', 'name': '中国移动'},
                    {'symbol': '01093.HK', 'name': '石药集团'},
                    {'symbol': '01088.HK', 'name': '中国神华'},
                    {'symbol': '02318.HK', 'name': '中国平安'},
                    {'symbol': '03888.HK', 'name': '金山软件'},
                ]

                all_stocks = hsi_stocks + additional_stocks
                logger.info(f"获取到 {len(all_stocks)} 只港股")
                return all_stocks

            else:
                logger.warning(f"不支持的指数筛选器: {index_filter}，使用默认恒生指数")
                return self._get_hk_stock_list('hsi')

        except Exception as e:
            logger.error(f"获取港股列表失败: {e}")
            return []

    def _get_us_stock_list(self, index_filter: str) -> List[Dict[str, str]]:
        """
        获取美股股票列表

        Args:
            index_filter: 指数筛选器 ('sp500', 'nasdaq100', 'all')

        Returns:
            List[Dict[str, str]]: 股票列表，包含 symbol, name 和 code
        """
        if requests is None:
            logger.error("requests未安装，无法获取美股列表")
            return []

        try:
            if index_filter == 'sp500':
                # 标普500成分股
                logger.info("从Wikipedia获取标普500成分股...")
                url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
                resp = requests.get(url, timeout=30)
                resp.raise_for_status()

                # 使用pandas读取HTML表格
                tables = pd.read_html(resp.text)
                df = tables[0]  # 第一个表格是标普500列表

                # 列名通常是 'Symbol' 和 'Security'
                if 'Symbol' in df.columns:
                    df = df.rename(columns={'Symbol': 'symbol', 'Security': 'name'})
                else:
                    df = df.iloc[:, :2]
                    df.columns = ['symbol', 'name']

                # 添加 code 字段
                df['code'] = df['symbol']

                return df[['symbol', 'name', 'code']].to_dict('records')

            elif index_filter == 'nasdaq100':
                # 纳斯达克100成分股
                logger.info("从Wikipedia获取纳斯达克100成分股...")
                url = 'https://en.wikipedia.org/wiki/NASDAQ-100'
                resp = requests.get(url, timeout=30)
                resp.raise_for_status()

                tables = pd.read_html(resp.text)
                # 纳斯达克100的表格在不同位置，尝试找到包含Ticker的表格
                df = None
                for table in tables:
                    if 'Ticker' in table.columns:
                        df = table
                        break

                if df is None:
                    # 如果没找到，使用第4个表格（通常是）
                    df = tables[3] if len(tables) > 3 else tables[0]

                # 列名通常是 'Ticker' 和 'Company' 或 'Name'
                if 'Ticker' in df.columns:
                    if 'Company' in df.columns:
                        df = df.rename(columns={'Ticker': 'symbol', 'Company': 'name'})
                    elif 'Name' in df.columns:
                        df = df.rename(columns={'Ticker': 'symbol', 'Name': 'name'})
                    else:
                        df = df.iloc[:, :2]
                        df.columns = ['symbol', 'name']
                else:
                    df = df.iloc[:, :2]
                    df.columns = ['symbol', 'name']

                # 添加 code 字段
                df['code'] = df['symbol']

                return df[['symbol', 'name', 'code']].to_dict('records')

            elif index_filter == 'all':
                # 主要美股：获取标普500
                logger.info("获取主要美股（标普500）...")
                return self._get_us_stock_list('sp500')

            else:
                logger.warning(f"不支持的指数筛选器: {index_filter}，使用默认标普500")
                return self._get_us_stock_list('sp500')

        except Exception as e:
            logger.error(f"获取美股列表失败: {e}")
            return []

        return []

    def _fetch_cn_futures(
        self,
        symbol: str,
        start_date: str,
        end_date: str
    ) -> Optional[pd.DataFrame]:
        """
        获取中国期货数据（使用AkShare）

        Args:
            symbol: 期货代码（如 'AU0', 'CU0', 'RB0', 'IF0' 等，0表示主力连续）
            start_date: YYYY-MM-DD格式
            end_date: YYYY-MM-DD格式

        Returns:
            pd.DataFrame: 原始数据
        """
        # 验证依赖
        if ak is None:
            raise ImportError("AkShare库未安装，无法获取中国期货数据。请运行: uv add akshare")

        for attempt in range(self.max_retries):
            try:
                # 使用AkShare获取期货历史数据
                df = ak.futures_zh_daily_sina(symbol=symbol)

                if df is not None and not df.empty:
                    # AkShare返回所有历史数据，需要按日期范围过滤
                    df['date'] = pd.to_datetime(df['date'])
                    df = df[(df['date'] >= start_date) & (df['date'] <= end_date)]

                    if df.empty:
                        logger.warning(f"日期范围 {start_date} 至 {end_date} 内无数据: {symbol}")
                        return None

                    return df
                else:
                    logger.warning(f"AkShare返回空数据: {symbol}")
                    return None

            except Exception as e:
                logger.warning(f"获取中国期货数据失败 (尝试 {attempt+1}/{self.max_retries}): {symbol}, 错误: {str(e)[:100]}")

                if attempt < self.max_retries - 1:
                    delay = self.retry_delay * (attempt + 1) + random.uniform(0.5, 1.5)
                    logger.debug(f"等待 {delay:.1f} 秒后重试...")
                    time.sleep(delay)
                else:
                    logger.error(f"获取中国期货数据失败，已达最大重试次数: {symbol}")
                    return None

        return None

    def _fetch_us_futures(
        self,
        symbol: str,
        start_date: str,
        end_date: str
    ) -> Optional[pd.DataFrame]:
        """
        获取美国期货数据（使用yFinance）

        Args:
            symbol: 期货代码（如 'CL=F', 'GC=F', 'ES=F' 等）
            start_date: YYYY-MM-DD格式
            end_date: YYYY-MM-DD格式

        Returns:
            pd.DataFrame: 原始数据
        """
        # 验证依赖
        if yf is None:
            raise ImportError("yFinance库未安装，无法获取美国期货数据。请运行: pip install yfinance")

        for attempt in range(self.max_retries):
            try:
                # 创建期货对象
                ticker = yf.Ticker(symbol)

                # 获取历史数据
                df = ticker.history(
                    start=start_date,
                    end=end_date,
                    timeout=self.timeout
                )

                if df is not None and not df.empty:
                    # 重置索引，使日期成为列
                    df.reset_index(inplace=True)

                    # 重命名列为标准格式
                    df.rename(columns={
                        'Date': 'date',
                        'Open': 'open',
                        'High': 'high',
                        'Low': 'low',
                        'Close': 'close',
                        'Volume': 'volume'
                    }, inplace=True)

                    # 只保留需要的列
                    df = df[self.STANDARD_COLUMNS]

                    return df
                else:
                    logger.warning(f"yFinance返回空数据: {symbol}")
                    return None

            except Exception as e:
                logger.warning(f"获取美国期货数据失败 (尝试 {attempt+1}/{self.max_retries}): {symbol}, 错误: {str(e)[:100]}")

                if attempt < self.max_retries - 1:
                    delay = self.retry_delay * (attempt + 1) + random.uniform(0.5, 1.5)
                    logger.debug(f"等待 {delay:.1f} 秒后重试...")
                    time.sleep(delay)
                else:
                    logger.error(f"获取美国期货数据失败，已达最大重试次数: {symbol}")
                    return None

        return None

    def _get_cn_futures_list(self, index_filter: str) -> List[Dict[str, str]]:
        """
        获取中国期货列表

        Args:
            index_filter: 筛选器 ('all' - 所有主力合约, 或者忽略)

        Returns:
            List[Dict[str, str]]: 期货列表，包含 symbol, name, exchange
        """
        if ak is None:
            logger.error("AkShare未安装，无法获取中国期货列表")
            return []

        try:
            # 获取主力连续合约列表
            logger.info("从新浪财经获取中国期货主力合约列表...")
            df = ak.futures_display_main_sina()

            if df is not None and not df.empty:
                # 添加 code 字段（与symbol相同）
                df['code'] = df['symbol']

                return df[['symbol', 'name', 'exchange', 'code']].to_dict('records')
            else:
                logger.warning("获取中国期货列表失败：返回空数据")
                return []

        except Exception as e:
            logger.error(f"获取中国期货列表失败: {e}")
            return []

    def _get_us_futures_list(self, index_filter: str) -> List[Dict[str, str]]:
        """
        获取美国期货列表

        Args:
            index_filter: 筛选器 ('commodity', 'index', 'all')

        Returns:
            List[Dict[str, str]]: 期货列表，包含 symbol, name
        """
        try:
            # 美国主要期货合约列表
            futures_list = [
                # 商品期货
                {'symbol': 'CL=F', 'name': 'WTI 原油', 'code': 'CL=F', 'category': 'commodity'},
                {'symbol': 'GC=F', 'name': '黄金', 'code': 'GC=F', 'category': 'commodity'},
                {'symbol': 'SI=F', 'name': '白银', 'code': 'SI=F', 'category': 'commodity'},
                {'symbol': 'HG=F', 'name': '铜', 'code': 'HG=F', 'category': 'commodity'},
                {'symbol': 'ZC=F', 'name': '玉米', 'code': 'ZC=F', 'category': 'commodity'},
                {'symbol': 'ZW=F', 'name': '小麦', 'code': 'ZW=F', 'category': 'commodity'},
                {'symbol': 'ZS=F', 'name': '大豆', 'code': 'ZS=F', 'category': 'commodity'},
                {'symbol': 'NG=F', 'name': '天然气', 'code': 'NG=F', 'category': 'commodity'},
                # 股指期货
                {'symbol': 'ES=F', 'name': 'E-mini 标普500', 'code': 'ES=F', 'category': 'index'},
                {'symbol': 'NQ=F', 'name': 'E-mini 纳斯达克100', 'code': 'NQ=F', 'category': 'index'},
                {'symbol': 'YM=F', 'name': 'E-mini 道琼斯', 'code': 'YM=F', 'category': 'index'},
                {'symbol': 'RTY=F', 'name': 'E-mini 罗素2000', 'code': 'RTY=F', 'category': 'index'},
                # 国债期货
                {'symbol': 'ZN=F', 'name': '10年期国债', 'code': 'ZN=F', 'category': 'bond'},
                {'symbol': 'ZF=F', 'name': '5年期国债', 'code': 'ZF=F', 'category': 'bond'},
                {'symbol': 'ZT=F', 'name': '2年期国债', 'code': 'ZT=F', 'category': 'bond'},
            ]

            # 根据筛选器过滤
            if index_filter == 'commodity':
                return [f for f in futures_list if f['category'] == 'commodity']
            elif index_filter == 'index':
                return [f for f in futures_list if f['category'] == 'index']
            elif index_filter == 'bond':
                return [f for f in futures_list if f['category'] == 'bond']
            else:  # 'all' or None
                return futures_list

        except Exception as e:
            logger.error(f"获取美国期货列表失败: {e}")
            return []

    def __repr__(self) -> str:
        """返回爬虫的字符串表示"""
        return (
            f"UnifiedCrawler(market={self.market.value}, "
            f"max_retries={self.max_retries}, "
            f"timeout={self.timeout})"
        )


# 便捷函数
def fetch_stock_data(
    symbol: str,
    market: str = "A_SHARE",
    start_date: Optional[Union[str, datetime]] = None,
    end_date: Optional[Union[str, datetime]] = None,
    **kwargs
) -> Optional[pd.DataFrame]:
    """
    便捷函数：获取股票数据

    Args:
        symbol: 股票代码
        market: 市场类型 ("A_SHARE", "HK_STOCK", "US_STOCK")
        start_date: 开始日期
        end_date: 结束日期
        **kwargs: 传递给UnifiedCrawler的其他参数

    Returns:
        pd.DataFrame: 股票数据，失败返回None

    Example:
        >>> # 获取A股数据
        >>> df = fetch_stock_data("000001", market="A_SHARE")
        >>> # 获取港股数据
        >>> df = fetch_stock_data("00700", market="HK_STOCK")
        >>> # 获取美股数据
        >>> df = fetch_stock_data("AAPL", market="US_STOCK")
    """
    try:
        market_type = MarketType[market]
    except KeyError:
        raise ValueError(f"无效的市场类型: {market}。可选值: A_SHARE, HK_STOCK, US_STOCK")

    crawler = UnifiedCrawler(market=market_type, **kwargs)
    return crawler.fetch_daily_data(symbol, start_date, end_date)


def main():
    """
    命令行入口函数

    支持批量下载股票数据。

    Usage:
        python -m stock_trading_system.data.unified_crawler --market A_SHARE --all
        python -m stock_trading_system.data.unified_crawler --market A_SHARE --symbol 000001 --start 2024-01-01 --end 2024-12-31
    """
    import argparse

    parser = argparse.ArgumentParser(description='统一股票数据爬虫')
    parser.add_argument(
        '--market',
        type=str,
        required=True,
        choices=['A_SHARE', 'HK_STOCK', 'US_STOCK'],
        help='市场类型: A_SHARE, HK_STOCK, US_STOCK'
    )
    parser.add_argument(
        '--symbol',
        type=str,
        help='股票代码（单只股票）'
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='批量下载所有股票（使用默认指数成分股）'
    )
    parser.add_argument(
        '--index',
        type=str,
        default=None,
        help='指数筛选器（与--all一起使用）: A_SHARE(hs300/zz500/all), HK_STOCK(hsi/all), US_STOCK(sp500/nasdaq100/all)'
    )
    parser.add_argument(
        '--start',
        type=str,
        default=None,
        help='开始日期（YYYY-MM-DD）'
    )
    parser.add_argument(
        '--end',
        type=str,
        default=None,
        help='结束日期（YYYY-MM-DD）'
    )
    parser.add_argument(
        '--output-dir',
        type=str,
        default='data/stocks',
        help='输出目录（默认: data/stocks）'
    )

    args = parser.parse_args()

    # 转换市场类型
    market_type = MarketType[args.market]

    # 创建输出目录
    from pathlib import Path
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 创建爬虫实例
    crawler = UnifiedCrawler(market=market_type)

    if args.all:
        # 批量下载模式
        print(f"批量下载模式: {args.market}")
        print(f"指数筛选器: {args.index or '默认'}")

        # 获取股票列表
        stock_list = crawler.get_stock_list(index_filter=args.index)

        if not stock_list:
            print("未获取到股票列表")
            return

        print(f"共 {len(stock_list)} 只股票待下载")

        # 批量下载
        results = crawler.batch_fetch(
            symbols=[s['symbol'] for s in stock_list],
            start_date=args.start,
            end_date=args.end,
            show_progress=True
        )

        # 保存数据
        success_count = 0
        for symbol, df in results.items():
            if df is not None and not df.empty:
                # 保存为Parquet格式
                output_path = output_dir / f"{symbol}.parquet"
                df.to_parquet(output_path)
                success_count += 1
                print(f"已保存: {output_path}")

        print(f"\n批量下载完成! 成功: {success_count}/{len(stock_list)}")

    elif args.symbol:
        # 单只股票下载模式
        print(f"下载单只股票: {args.symbol} ({args.market})")

        df = crawler.fetch_daily_data(
            symbol=args.symbol,
            start_date=args.start,
            end_date=args.end
        )

        if df is not None and not df.empty:
            # 保存为Parquet格式
            output_path = output_dir / f"{args.symbol}.parquet"
            df.to_parquet(output_path)
            print(f"已保存: {output_path}")
            print(f"数据条数: {len(df)}")
        else:
            print("下载失败或无数据")
    else:
        print("错误: 必须指定 --symbol 或 --all")
        parser.print_help()


if __name__ == '__main__':
    main()
