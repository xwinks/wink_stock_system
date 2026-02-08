"""
数据管理器模块

负责统一数据的读写操作，支持Parquet格式。
提供缓存、验证、查询等功能，作为系统的统一数据层。
"""

import pandas as pd
import numpy as np
import logging
from pathlib import Path
from typing import Optional, Union, List, Dict
from datetime import datetime, timedelta
from functools import lru_cache
import warnings
import os
import tempfile

# 尝试导入pyarrow，如果不存在则降级到fastparquet
try:
    import pyarrow
    PARQUET_ENGINE = 'pyarrow'
except ImportError:
    try:
        import fastparquet
        PARQUET_ENGINE = 'fastparquet'
    except ImportError:
        PARQUET_ENGINE = None
        warnings.warn(
            "Neither pyarrow nor fastparquet is installed. "
            "Please install one of them: pip install pyarrow or pip install fastparquet"
        )

from stock_trading_system.data.unified_crawler import MarketType


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# 标准数据格式定义
REQUIRED_COLUMNS = {'open', 'high', 'low', 'close', 'volume'}
OPTIONAL_COLUMNS = {'amount'}
STANDARD_COLUMNS = list(REQUIRED_COLUMNS | OPTIONAL_COLUMNS)
STANDARD_INDEX = 'date'
STANDARD_DTYPES = {
    'date': 'datetime64[ns]',
    'open': 'float64',
    'high': 'float64',
    'low': 'float64',
    'close': 'float64',
    'volume': 'float64',
    'amount': 'float64'
}


class DataManager:
    """
    数据管理器

    负责统一数据的读写操作，支持Parquet格式。
    提供缓存、验证、查询等功能。

    Attributes:
        base_path: 数据存储基础路径
        cache_enabled: 是否启用缓存
        _cache: 内存缓存字典

    Examples:
        >>> dm = DataManager()
        >>> df = dm.get_daily_data("000001", MarketType.A_SHARE)
        >>> dm.save_daily_data("000001", df, MarketType.A_SHARE)
    """

    def __init__(
        self,
        base_path: Optional[Union[str, Path]] = None,
        cache_enabled: bool = True
    ):
        """
        初始化数据管理器

        Args:
            base_path: 数据存储基础路径，默认为项目目录下的data/unified/
            cache_enabled: 是否启用缓存
        """
        # 设置基础路径
        if base_path is None:
            # 默认路径：项目根目录/data/unified/
            project_root = Path(__file__).parent.parent.parent
            base_path = project_root / 'data' / 'unified'

        self.base_path = Path(base_path)
        self.cache_enabled = cache_enabled

        # 内存缓存字典
        self._cache: Dict[str, pd.DataFrame] = {}

        # 创建必要的目录结构
        self._create_directory_structure()

        logger.info(f"初始化数据管理器，基础路径: {self.base_path}")

    def _acquire_lock(self, file_path: Path) -> Optional[tuple]:
        """
        获取文件锁

        Args:
            file_path: 要锁定的文件路径

        Returns:
            tuple: (lock_file, fd) 或 (None, None) 如果获取失败
        """
        lock_dir = file_path.parent / '.locks'
        lock_dir.mkdir(parents=True, exist_ok=True)
        lock_file = lock_dir / f'{file_path.stem}.lock'

        # 尝试创建锁文件
        try:
            fd = os.open(lock_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            return lock_file, fd
        except FileExistsError:
            # 锁已被持有
            return None, None

    def _release_lock(self, lock_file: Optional[Path], fd: Optional[int]) -> None:
        """
        释放文件锁

        Args:
            lock_file: 锁文件路径
            fd: 文件描述符
        """
        if fd is not None:
            os.close(fd)
        if lock_file and lock_file.exists():
            lock_file.unlink()

    def _create_directory_structure(self):
        """创建必要的目录结构"""
        directories = [
            self.base_path / 'a_stock' / 'daily',
            self.base_path / 'a_stock' / 'minute',
            self.base_path / 'hk_stock' / 'daily',
            self.base_path / 'hk_stock' / 'minute',
            self.base_path / 'us_stock' / 'daily',
            self.base_path / 'us_stock' / 'minute',
            self.base_path / 'cn_futures' / 'daily',
            self.base_path / 'cn_futures' / 'minute',
            self.base_path / 'us_futures' / 'daily',
            self.base_path / 'us_futures' / 'minute',
            self.base_path / 'meta',
        ]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

        logger.debug("目录结构创建完成")

    def _get_market_dir(self, market: MarketType) -> Path:
        """
        获取市场对应的目录

        支持多种目录名称格式，优先使用实际存在的目录。

        Args:
            market: 市场类型

        Returns:
            Path: 市场目录路径
        """
        # 定义可能的目录名称（支持多种命名约定）
        market_variants = {
            MarketType.A_SHARE: ['a_share', 'a_stock'],
            MarketType.HK_STOCK: ['hk_stock', 'hk_share'],
            MarketType.US_STOCK: ['us_stock', 'us_share'],
            MarketType.FUTURES_CN: ['cn_futures'],
            MarketType.FUTURES_US: ['us_futures']
        }

        if market not in market_variants:
            raise ValueError(f"不支持的市场类型: {market}")

        # 尝试每个可能的目录名，优先使用实际存在的
        for variant in market_variants[market]:
            dir_path = self.base_path / variant
            if dir_path.exists():
                logger.debug(f"Using market directory: {dir_path}")
                return dir_path

        # 如果都不存在，返回第一个作为默认值（向后兼容）
        default_variant = market_variants[market][0]
        return self.base_path / default_variant

    def _get_daily_file_path(self, symbol: str, market: MarketType) -> Path:
        """
        获取日线数据文件路径

        支持新旧两种目录结构，优先使用unified目录，如果不存在则检查旧目录。

        Args:
            symbol: 股票代码
            market: 市场类型

        Returns:
            Path: Parquet文件路径
        """
        # 防止路径遍历攻击
        safe_symbol = symbol.replace('/', '_').replace('\\', '_').replace('..', '_')
        if safe_symbol != symbol:
            logger.warning(f"Sanitized symbol from {symbol} to {safe_symbol}")

        project_root = Path(__file__).parent.parent.parent  # 项目根目录

        # 首先尝试使用unified目录结构（新标准）
        market_dir = self._get_market_dir(market)
        unified_path = market_dir / 'daily' / f'{safe_symbol}.parquet'

        if unified_path.exists():
            logger.debug(f"Using unified path: {unified_path}")
            return unified_path

        # 如果unified目录不存在，检查旧目录结构（向后兼容）
        if market == MarketType.A_SHARE:
            # A股可能存在的旧位置
            old_paths = [
                project_root / 'data' / 'baostock' / f'{safe_symbol}.parquet',
            ]
        elif market == MarketType.HK_STOCK:
            # 港股可能存在的旧位置
            old_paths = [
                project_root / 'data' / 'hk_stock' / f'{safe_symbol}.parquet',
            ]
        elif market == MarketType.US_STOCK:
            # 美股可能存在的旧位置
            old_paths = [
                project_root / 'data' / 'us_stock' / f'{safe_symbol}.parquet',
            ]
        else:
            old_paths = []

        # 检查旧路径
        for old_path in old_paths:
            if old_path.exists():
                logger.debug(f"Using legacy path: {old_path}")
                return old_path

        # 如果新旧路径都不存在，返回unified路径（新文件的标准位置）
        return unified_path

    def _get_minute_file_path(self, symbol: str, market: MarketType, year_month: str = None) -> Path:
        """
        获取分钟线数据文件路径

        支持两种路径格式：
        1. 旧路径（按股票单文件）: data/a_stock_minute_baostock/5min/{symbol}_5min.parquet
        2. 新路径（按月分片）: data/unified/a_stock/minute/{symbol}_YYYYMM.parquet

        Args:
            symbol: 股票代码
            market: 市场类型
            year_month: 年月字符串，格式YYYYMM（如202401），仅用于新路径

        Returns:
            Path: Parquet文件路径
        """
        # 首先尝试旧路径（baostock格式）
        if market == MarketType.A_SHARE:
            project_root = Path(__file__).parent.parent.parent
            legacy_path = project_root / 'data' / 'a_stock_minute_baostock' / '5min' / f'{symbol}_5min.parquet'
            if legacy_path.exists():
                logger.debug(f"Using legacy 5min path: {legacy_path}")
                return legacy_path

        # 使用新路径（unified格式，按月分片）
        if year_month:
            market_dir = self._get_market_dir(market)
            unified_path = market_dir / 'minute' / f'{symbol}_{year_month}.parquet'
            if unified_path.exists():
                return unified_path

        # 返回新路径作为默认
        market_dir = self._get_market_dir(market)
        return market_dir / 'minute' / f'{symbol}_5min.parquet' if not year_month else market_dir / 'minute' / f'{symbol}_{year_month}.parquet'

    def _get_stock_list_path(self, market: MarketType) -> Path:
        """
        获取股票列表文件路径

        Args:
            market: 市场类型

        Returns:
            Path: Parquet文件路径
        """
        market_map = {
            MarketType.A_SHARE: 'a_stock_list.parquet',
            MarketType.HK_STOCK: 'hk_stock_list.parquet',
            MarketType.US_STOCK: 'us_stock_list.parquet',
            MarketType.FUTURES_CN: 'cn_futures_list.parquet',
            MarketType.FUTURES_US: 'us_futures_list.parquet'
        }

        if market not in market_map:
            raise ValueError(f"不支持的市场类型: {market}")

        return self.base_path / 'meta' / market_map[market]

    def _validate_dataframe(self, df: pd.DataFrame) -> None:
        """
        验证数据格式和完整性

        Args:
            df: 要验证的数据框

        Raises:
            ValueError: 数据验证失败
        """
        if df.empty:
            raise ValueError("数据框为空")

        # 检查必需列
        missing_columns = REQUIRED_COLUMNS - set(df.columns)
        if missing_columns:
            raise ValueError(f"缺少必需的列: {missing_columns}")

        # 检查索引
        if not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("索引必须是DatetimeIndex类型")

        # 检查数据有效性（记录警告但不抛出异常）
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
            logger.warning(f"发现 {invalid_high_low.sum()} 条最高价低于最低价的记录")

        invalid_close = (df['close'] > df['high']) | (df['close'] < df['low'])
        if invalid_close.any():
            logger.warning(f"发现 {invalid_close.sum()} 条收盘价超出最高最低价范围的记录")

    def _validate_dataframe_with_extra_cols(self, df: pd.DataFrame) -> None:
        """
        验证数据格式和完整性（允许额外的列）

        Args:
            df: 要验证的数据框

        Raises:
            ValueError: 数据验证失败
        """
        if df.empty:
            raise ValueError("数据框为空")

        # 检查必需列（允许有额外的列如 stock_name）
        missing_columns = REQUIRED_COLUMNS - set(df.columns)
        if missing_columns:
            raise ValueError(f"缺少必需的列: {missing_columns}")

        # 检查索引
        if not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("索引必须是DatetimeIndex类型")

        # 检查数据有效性（记录警告但不抛出异常）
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
            logger.warning(f"发现 {invalid_high_low.sum()} 条最高价低于最低价的记录")

        invalid_close = (df['close'] > df['high']) | (df['close'] < df['low'])
        if invalid_close.any():
            logger.warning(f"发现 {invalid_close.sum()} 条收盘价超出最高最低价范围的记录")

    def _standardize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        标准化DataFrame格式

        执行以下操作：
        1. 确保日期索引为DatetimeIndex
        2. 按日期升序排序
        3. 确保数值列类型正确
        4. 去除重复行（基于日期）

        Args:
            df: 原始数据框

        Returns:
            pd.DataFrame: 标准化后的数据框
        """
        df = df.copy()

        # 如果date是列而不是索引，将其转换为索引
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)

        # 确保索引是DatetimeIndex
        if not isinstance(df.index, pd.DatetimeIndex):
            df.index = pd.to_datetime(df.index)

        # 排序
        df.sort_index(inplace=True)

        # 去除重复的日期
        if df.index.duplicated().any():
            dup_count = df.index.duplicated().sum()
            logger.warning(f"发现 {dup_count} 条重复的日期记录，将保留最后一条")
            df = df[~df.index.duplicated(keep='last')]

        # 确保数值列类型正确
        numeric_columns = list(REQUIRED_COLUMNS)
        if 'amount' in df.columns:
            numeric_columns.append('amount')

        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').astype(float)

        return df

    def get_daily_data(
        self,
        symbol: str,
        market: MarketType,
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None
    ) -> pd.DataFrame:
        """
        读取日线数据

        Args:
            symbol: 股票代码
            market: 市场类型
            start_date: 开始日期（YYYY-MM-DD或datetime对象）
            end_date: 结束日期（YYYY-MM-DD或datetime对象）

        Returns:
            pd.DataFrame: 股票日线数据，索引为日期
            如果文件不存在返回空DataFrame

        Raises:
            ValueError: 参数错误或数据验证失败
            ImportError: Parquet引擎未安装
        """
        # 验证symbol参数
        if not symbol or not isinstance(symbol, str):
            raise ValueError(f"Invalid symbol: {symbol}")

        file_path = self._get_daily_file_path(symbol, market)

        # 检查文件是否存在
        if not file_path.exists():
            logger.warning(f"数据文件不存在: {file_path}")
            return pd.DataFrame()

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise ImportError(
                "Parquet engine not available. Please install pyarrow: pip install pyarrow"
            )

        try:
            # 读取Parquet文件
            df = pd.read_parquet(file_path, engine=PARQUET_ENGINE)

            # 过滤日期范围
            if start_date is not None:
                if isinstance(start_date, str):
                    start_date = pd.to_datetime(start_date)
                df = df[df.index >= start_date]

            if end_date is not None:
                if isinstance(end_date, str):
                    end_date = pd.to_datetime(end_date)
                df = df[df.index <= end_date]

            logger.info(f"成功读取 {symbol} 的 {len(df)} 条日线数据")
            return df

        except Exception as e:
            logger.error(f"读取日线数据失败: {symbol}, 错误: {e}")
            raise

    def get_latest_data(
        self,
        symbol: str,
        market: MarketType,
        n: int = 1
    ) -> pd.DataFrame:
        """
        获取最新的N条日线数据

        Args:
            symbol: 股票代码
            market: 市场类型
            n: 返回的记录数，默认1条

        Returns:
            pd.DataFrame: 最新的N条数据，索引为日期
            如果文件不存在或数据不足，返回尽可能多的记录

        Raises:
            ImportError: Parquet引擎未安装
        """
        # 验证symbol参数
        if not symbol or not isinstance(symbol, str):
            raise ValueError(f"Invalid symbol: {symbol}")

        file_path = self._get_daily_file_path(symbol, market)

        if not file_path.exists():
            logger.warning(f"数据文件不存在: {file_path}")
            return pd.DataFrame()

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise ImportError(
                "Parquet engine not available. Please install pyarrow: pip install pyarrow"
            )

        try:
            # 读取全部数据
            df = pd.read_parquet(file_path, engine=PARQUET_ENGINE)

            # 返回最后n条
            if len(df) > 0:
                result = df.tail(n)
                logger.info(f"成功获取 {symbol} 的最新 {len(result)} 条数据")
                return result
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.error(f"获取最新数据失败: {symbol}, 错误: {e}")
            raise

    def get_minute_data(
        self,
        symbol: str,
        market: MarketType,
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None,
        period: str = '5min'
    ) -> pd.DataFrame:
        """
        读取分钟线数据并重采样

        支持两种数据格式：
        1. 旧格式（baostock）: 单文件包含所有历史数据
        2. 新格式（unified）: 按月分片的数据文件

        使用 KLineResampler 重采样为指定周期。

        Args:
            symbol: 股票代码
            market: 市场类型
            start_date: 开始日期（YYYY-MM-DD或datetime对象）
            end_date: 结束日期（YYYY-MM-DD或datetime对象）
            period: 时间周期 (5min, 15min, 30min, 1h, 4h, 1D)，默认为5min

        Returns:
            pd.DataFrame: 分钟线数据，索引为datetime
            如果文件不存在返回空DataFrame

        Raises:
            ValueError: 参数错误或周期不支持
            ImportError: Parquet引擎未安装
        """
        from stock_trading_system.data.resampler import KLineResampler

        # 验证symbol参数
        if not symbol or not isinstance(symbol, str):
            raise ValueError(f"Invalid symbol: {symbol}")

        # 验证周期参数
        valid_periods = ['5min', '15min', '30min', '1h', '4h', '1D']
        if period not in valid_periods:
            raise ValueError(f"Invalid period: {period}. Must be one of {valid_periods}")

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise ImportError(
                "Parquet engine not available. Please install pyarrow: pip install pyarrow"
            )

        # 转换日期范围
        if start_date is None:
            start_date = datetime.now() - timedelta(days=30)
        elif isinstance(start_date, str):
            start_date = pd.to_datetime(start_date)

        if end_date is None:
            end_date = datetime.now()
        elif isinstance(end_date, str):
            end_date = pd.to_datetime(end_date)

        # 首先尝试旧路径的单文件格式（baostock）
        legacy_file_path = self._get_minute_file_path(symbol, market)
        df = None

        if legacy_file_path.exists():
            try:
                df = pd.read_parquet(legacy_file_path, engine=PARQUET_ENGINE)
                logger.info(f"从旧路径读取分钟数据: {legacy_file_path}, 共 {len(df)} 条")
            except Exception as e:
                logger.warning(f"读取旧路径分钟数据失败: {legacy_file_path}, 错误: {e}")

        # 如果旧路径没有数据，尝试新路径的按月分片格式
        if df is None or df.empty:
            # 生成需要读取的月份列表
            months = []
            current = start_date.replace(day=1)
            while current <= end_date:
                months.append(current.strftime('%Y%m'))
                # 移动到下个月
                if current.month == 12:
                    current = current.replace(year=current.year + 1, month=1)
                else:
                    current = current.replace(month=current.month + 1)

            # 读取并合并所有月份的数据
            all_data = []
            for month in months:
                file_path = self._get_minute_file_path(symbol, market, month)
                if file_path.exists():
                    try:
                        month_df = pd.read_parquet(file_path, engine=PARQUET_ENGINE)
                        all_data.append(month_df)
                    except Exception as e:
                        logger.warning(f"读取分钟数据失败: {file_path}, 错误: {e}")

            if not all_data:
                logger.warning(f"未找到分钟数据: {symbol}")
                return pd.DataFrame()

            # 合并所有数据
            df = pd.concat(all_data, ignore_index=True)

        # 确保有datetime列
        if 'datetime' not in df.columns:
            logger.error(f"分钟数据缺少datetime列: {symbol}")
            return pd.DataFrame()

        # 转换datetime列
        df['datetime'] = pd.to_datetime(df['datetime'])

        # 过滤日期范围
        df = df[(df['datetime'] >= start_date) & (df['datetime'] <= end_date)]

        # 删除重复数据
        df = df.drop_duplicates(subset=['datetime']).reset_index(drop=True)

        if df.empty:
            return pd.DataFrame()

        # 如果需要重采样（不是原始5分钟数据）
        if period != '5min':
            # 使用KLineResampler进行重采样
            resampler = KLineResampler(df)

            # 映射周期名称
            period_map = {
                '15min': '15min',
                '30min': '30min',
                '1h': '1h',
                '4h': '4h',
                '1D': '1D'
            }

            try:
                df = resampler.resample(period_map.get(period, period))
                # 重采样后datetime是列，需要转为索引
                if 'datetime' in df.columns:
                    df.set_index('datetime', inplace=True)
            except Exception as e:
                logger.error(f"重采样失败: {symbol}, 周期: {period}, 错误: {e}")
                return pd.DataFrame()
        else:
            # 5分钟数据，直接设置索引
            df.set_index('datetime', inplace=True)

        logger.info(f"成功读取 {symbol} 的 {len(df)} 条分钟数据（周期: {period}）")
        return df

    def save_daily_data(
        self,
        symbol: str,
        data: pd.DataFrame,
        market: MarketType,
        mode: str = 'overwrite',
        stock_name: Optional[str] = None
    ) -> bool:
        """
        保存日线数据

        Args:
            symbol: 股票代码
            data: 要保存的数据（索引为日期）
            market: 市场类型
            mode: 保存模式
                - 'overwrite': 覆盖整个文件（默认）
                - 'append': 追加数据，自动去重
            stock_name: 股票名称（可选），会保存在数据中

        Returns:
            bool: 是否保存成功

        Raises:
            ValueError: 参数错误或数据验证失败
            ImportError: Parquet引擎未安装
        """
        # 验证symbol参数
        if not symbol or not isinstance(symbol, str):
            raise ValueError(f"Invalid symbol: {symbol}")

        if data.empty:
            logger.warning(f"数据为空，跳过保存: {symbol}")
            return False

        # 验证mode参数
        if mode not in ['overwrite', 'append']:
            raise ValueError(f"无效的保存模式: {mode}，必须是 'overwrite' 或 'append'")

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise ImportError(
                "Parquet engine not available. Please install pyarrow: pip install pyarrow"
            )

        # 获取文件路径
        file_path = self._get_daily_file_path(symbol, market)

        # 获取文件锁
        lock_file, fd = self._acquire_lock(file_path)
        if lock_file is None:
            logger.warning(f"无法获取文件锁，跳过保存: {symbol}")
            return False

        try:
            # 添加股票名称列（如果提供）
            data_to_process = data.copy()
            if stock_name is not None:
                data_to_process['stock_name'] = stock_name

            # 标准化数据格式
            data_to_process = self._standardize_dataframe(data_to_process)

            # 验证数据（允许额外的列如 stock_name）
            self._validate_dataframe_with_extra_cols(data_to_process)

            if mode == 'append' and file_path.exists():
                # 读取现有数据
                existing_data = pd.read_parquet(file_path, engine=PARQUET_ENGINE)

                # 合并数据（去重，保留新的）
                combined_data = pd.concat([existing_data, data_to_process])
                combined_data = combined_data[~combined_data.index.duplicated(keep='last')]
                combined_data.sort_index(inplace=True)

                # 如果有 stock_name 列，确保所有行都有相同的值
                if 'stock_name' in combined_data.columns:
                    # 使用非空的股票名称填充
                    non_empty_names = combined_data['stock_name'].dropna()
                    if len(non_empty_names) > 0:
                        # 使用最常见的名称
                        combined_data['stock_name'] = non_empty_names.iloc[0]

                logger.info(f"追加模式：合并后共 {len(combined_data)} 条记录")
                data_to_save = combined_data
            else:
                # 覆盖模式或文件不存在
                data_to_save = data_to_process

            # 保存为Parquet格式
            data_to_save.to_parquet(file_path, engine=PARQUET_ENGINE, index=True)

            # 清除缓存
            self._clear_cache_for_file(file_path)

            logger.info(f"成功保存 {symbol} 的 {len(data_to_save)} 条日线数据到 {file_path}")
            return True

        except ValueError:
            # 验证错误应该抛出
            raise
        except Exception as e:
            logger.error(f"保存日线数据失败: {symbol}, 错误: {e}")
            return False
        finally:
            # 释放文件锁
            self._release_lock(lock_file, fd)

    def get_stock_list(self, market: MarketType) -> List[Dict[str, str]]:
        """
        获取股票列表

        Args:
            market: 市场类型

        Returns:
            List[Dict]: 股票列表，每个字典包含股票信息
            如果文件不存在返回空列表

        Raises:
            ImportError: Parquet引擎未安装

        Examples:
            >>> dm = DataManager()
            >>> stocks = dm.get_stock_list(MarketType.A_SHARE)
            >>> print(stocks[0])  # {'code': '000001', 'name': '平安银行'}
        """
        file_path = self._get_stock_list_path(market)

        if not file_path.exists():
            logger.warning(f"股票列表文件不存在: {file_path}")
            return []

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise ImportError(
                "Parquet engine not available. Please install pyarrow: pip install pyarrow"
            )

        try:
            df = pd.read_parquet(file_path, engine=PARQUET_ENGINE)
            return df.to_dict('records')
        except Exception as e:
            logger.error(f"读取股票列表失败: {market}, 错误: {e}")
            return []

    def save_stock_list(
        self,
        stocks: List[Dict[str, str]],
        market: MarketType
    ) -> bool:
        """
        保存股票列表

        Args:
            stocks: 股票列表，每个字典包含股票信息
                    至少包含 'code' 字段，可选 'name' 字段
            market: 市场类型

        Returns:
            bool: 是否保存成功

        Raises:
            ValueError: 参数验证失败
            ImportError: Parquet引擎未安装

        Examples:
            >>> stocks = [
            ...     {'code': '000001', 'name': '平安银行'},
            ...     {'code': '000002', 'name': '万科A'}
            ... ]
            >>> dm = DataManager()
            >>> dm.save_stock_list(stocks, MarketType.A_SHARE)
        """
        if not stocks:
            logger.warning("股票列表为空，跳过保存")
            return False

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise ImportError(
                "Parquet engine not available. Please install pyarrow: pip install pyarrow"
            )

        try:
            df = pd.DataFrame(stocks)

            # 验证必需列
            if 'code' not in df.columns:
                raise ValueError("股票列表必须包含 'code' 字段")

            file_path = self._get_stock_list_path(market)

            # 保存为Parquet格式
            df.to_parquet(file_path, engine=PARQUET_ENGINE, index=False)

            logger.info(f"成功保存 {len(stocks)} 只股票的列表到 {file_path}")
            return True

        except ValueError:
            # ValueError 应该抛出（参数验证失败）
            raise
        except Exception as e:
            logger.error(f"保存股票列表失败: {market}, 错误: {e}")
            return False

    def _clear_cache_for_file(self, file_path: Path) -> None:
        """清除指定文件的缓存"""
        file_path_str = str(file_path)
        if file_path_str in self._cache:
            del self._cache[file_path_str]
            logger.debug(f"清除缓存: {file_path_str}")

    def clear_cache(self) -> None:
        """清除所有内存缓存"""
        self._cache.clear()
        logger.info("已清除所有缓存")

    def get_cache_info(self) -> Dict[str, int]:
        """
        获取缓存信息

        Returns:
            Dict: 缓存信息，包含缓存大小等
        """
        return {
            'cached_files': len(self._cache),
            'cache_enabled': self.cache_enabled
        }

    def exists(
        self,
        symbol: str,
        market: MarketType,
        data_type: str = 'daily'
    ) -> bool:
        """
        检查数据文件是否存在

        Args:
            symbol: 股票代码
            market: 市场类型
            data_type: 数据类型 ('daily' 或 'minute')

        Returns:
            bool: 文件是否存在
        """
        if data_type == 'daily':
            file_path = self._get_daily_file_path(symbol, market)
        elif data_type == 'minute':
            # 分钟线数据需要指定年月，这里简化为检查目录
            market_dir = self._get_market_dir(market)
            minute_dir = market_dir / 'minute'
            return minute_dir.exists()
        else:
            raise ValueError(f"不支持的数据类型: {data_type}")

        return file_path.exists()

    def delete_data(
        self,
        symbol: str,
        market: MarketType,
        data_type: str = 'daily'
    ) -> bool:
        """
        删除数据文件

        Args:
            symbol: 股票代码
            market: 市场类型
            data_type: 数据类型 ('daily' 或 'minute')

        Returns:
            bool: 是否删除成功
        """
        if data_type == 'daily':
            file_path = self._get_daily_file_path(symbol, market)
        else:
            raise ValueError(f"暂不支持删除 {data_type} 数据")

        try:
            if file_path.exists():
                file_path.unlink()
                self._clear_cache_for_file(file_path)
                logger.info(f"成功删除数据文件: {file_path}")
                return True
            else:
                logger.warning(f"数据文件不存在: {file_path}")
                return False
        except Exception as e:
            logger.error(f"删除数据文件失败: {file_path}, 错误: {e}")
            return False

    def get_date_range(
        self,
        symbol: str,
        market: MarketType
    ) -> Optional[tuple]:
        """
        获取数据的日期范围

        Args:
            symbol: 股票代码
            market: 市场类型

        Returns:
            tuple: (start_date, end_date) 或 None（如果文件不存在）

        Raises:
            ImportError: Parquet引擎未安装
        """
        # 验证symbol参数
        if not symbol or not isinstance(symbol, str):
            raise ValueError(f"Invalid symbol: {symbol}")

        # 检查Parquet引擎
        if PARQUET_ENGINE is None:
            raise ImportError(
                "Parquet engine not available. Please install pyarrow: pip install pyarrow"
            )

        file_path = self._get_daily_file_path(symbol, market)

        if not file_path.exists():
            return None

        try:
            # 使用pyarrow直接读取元数据，避免加载全部数据
            import pyarrow.parquet as pq

            parquet_file = pq.ParquetFile(file_path)
            # 读取所有列来获取索引
            table = parquet_file.read()
            # 转换为pandas DataFrame并使用索引
            df = table.to_pandas()

            if len(df) > 0:
                return (df.index.min(), df.index.max())
            return None

        except Exception as e:
            logger.error(f"获取日期范围失败: {symbol}, 错误: {e}")
            return None

    def __repr__(self) -> str:
        """返回数据管理器的字符串表示"""
        return (
            f"DataManager(base_path='{self.base_path}', "
            f"cache_enabled={self.cache_enabled}, "
            f"cached_files={len(self._cache)})"
        )


# 便捷函数
def get_data_manager(base_path: Optional[str] = None) -> DataManager:
    """
    便捷函数：获取数据管理器实例

    Args:
        base_path: 数据存储基础路径

    Returns:
        DataManager: 数据管理器实例

    Example:
        >>> dm = get_data_manager()
        >>> df = dm.get_daily_data("000001", MarketType.A_SHARE)
    """
    return DataManager(base_path=base_path)
