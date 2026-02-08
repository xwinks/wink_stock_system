"""
数据加载器模块

负责从各种数据源加载股票数据，支持：
- Parquet文件加载
- 日期范围过滤
- 自动添加技术指标
- 数据验证和错误处理
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, List, Tuple, Dict, Union
from datetime import datetime

from stock_trading_system.indicators.calculator import IndicatorCalculator


class DataLoader:
    """
    数据加载器

    提供统一的接口加载和预处理股票数据。

    Attributes:
        file_path: Parquet文件路径
        date_column: 用作日期索引的列名
        start_date: 起始日期
        end_date: 结束日期
        price_column: 用于计算指标的价格列
        indicators: 要添加的技术指标列表
        min_rows: 最小行数要求
        required_columns: 必需的数据列
    """

    REQUIRED_COLUMNS = {'open', 'high', 'low', 'close', 'volume'}

    def __init__(
        self,
        file_path: Union[str, Path],
        date_column: Optional[str] = None,
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None,
        price_column: str = 'close',
        indicators: Optional[List[Tuple[str, Dict]]] = None,
        min_rows: int = 0
    ):
        """
        初始化数据加载器

        Args:
            file_path: Parquet文件路径
            date_column: 用作日期索引的列名（如果为None则不设置日期索引）
            start_date: 起始日期（YYYY-MM-DD格式或datetime对象）
            end_date: 结束日期（YYYY-MM-DD格式或datetime对象）
            price_column: 用于计算指标的价格列，默认'close'
            indicators: 技术指标列表，格式为[('indicator_name', {params}), ...]
                        支持的指标: 'sma', 'ema', 'macd', 'rsi', 'bollinger_bands'
            min_rows: 最小行数要求，数据行数少于此值会抛出异常
        """
        self.file_path = Path(file_path)
        self.date_column = date_column
        self.start_date = start_date
        self.end_date = end_date
        self.price_column = price_column
        self.indicators = indicators or []
        self.min_rows = min_rows

    def load(self) -> pd.DataFrame:
        """
        加载并预处理数据

        执行以下步骤：
        1. 加载Parquet文件
        2. 设置日期索引（如果指定）
        3. 过滤日期范围（如果指定）
        4. 验证数据
        5. 添加技术指标（如果指定）

        Returns:
            pd.DataFrame: 处理后的股票数据

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 数据验证失败
            KeyError: 缺少必要的列
        """
        # 步骤1: 加载Parquet文件
        df = self._load_parquet()

        # 步骤2: 设置日期索引
        if self.date_column:
            df = self._set_date_index(df)

        # 步骤3: 过滤日期范围
        if self.start_date or self.end_date:
            df = self._filter_by_date_range(df)

        # 步骤4: 验证数据
        self._validate_data(df)

        # 步骤5: 添加技术指标
        if self.indicators:
            df = self._add_indicators(df)

        return df.copy()

    def _load_parquet(self) -> pd.DataFrame:
        """
        从Parquet文件加载数据

        Returns:
            pd.DataFrame: 原始数据

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 文件读取错误
        """
        # 验证文件存在
        if not self.file_path.exists():
            raise FileNotFoundError(f"Data file not found: {self.file_path}")

        try:
            df = pd.read_parquet(self.file_path)
            return df
        except Exception as e:
            raise ValueError(f"Failed to read Parquet file: {self.file_path}") from e

    def _set_date_index(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        设置日期索引

        Args:
            df: 输入数据框

        Returns:
            pd.DataFrame: 设置了日期索引的数据框

        Raises:
            KeyError: 日期列不存在
            ValueError: 日期格式无效
        """
        if self.date_column not in df.columns:
            raise KeyError(f"Date column '{self.date_column}' not found in data")

        df = df.copy()

        try:
            df[self.date_column] = pd.to_datetime(df[self.date_column])
        except Exception as e:
            raise ValueError(f"Invalid date format in column '{self.date_column}'") from e

        df.set_index(self.date_column, inplace=True)
        df.sort_index(inplace=True)

        return df

    def _filter_by_date_range(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        按日期范围过滤数据

        Args:
            df: 输入数据框（需要有日期索引）

        Returns:
            pd.DataFrame: 过滤后的数据框

        Raises:
            ValueError: 日期范围无效或开始日期晚于结束日期
        """
        if self.date_column is None or df.index.name != self.date_column:
            return df

        # 转换日期格式
        start_date = pd.Timestamp(self.start_date) if self.start_date else df.index.min()
        end_date = pd.Timestamp(self.end_date) if self.end_date else df.index.max()

        # 验证日期范围
        if start_date > end_date:
            raise ValueError("Start date must be before end date")

        # 过滤数据
        mask = (df.index >= start_date) & (df.index <= end_date)
        df_filtered = df[mask]

        return df_filtered

    def _validate_data(self, df: pd.DataFrame) -> None:
        """
        验证数据完整性和有效性

        检查项：
        1. 数据不为空
        2. 包含所有必需列
        3. 价格为正数
        4. high >= low
        5. close在high和low之间

        Args:
            df: 要验证的数据框

        Raises:
            ValueError: 数据验证失败
        """
        # 检查数据不为空
        if len(df) == 0:
            raise ValueError("No data in DataFrame")

        # 检查最小行数
        if len(df) < self.min_rows:
            raise ValueError(
                f"Insufficient data: {len(df)} rows, minimum {self.min_rows} rows required"
            )

        # 检查必需列
        missing_columns = self.REQUIRED_COLUMNS - set(df.columns)
        if missing_columns:
            raise ValueError(
                f"Required columns missing: {', '.join(missing_columns)}. "
                f"Required columns: {', '.join(sorted(self.REQUIRED_COLUMNS))}"
            )

        # 验证价格数据
        if not (df['open'] > 0).all():
            raise ValueError("Open prices must be positive")
        if not (df['high'] > 0).all():
            raise ValueError("High prices must be positive")
        if not (df['low'] > 0).all():
            raise ValueError("Low prices must be positive")
        if not (df['close'] > 0).all():
            raise ValueError("Close prices must be positive")
        if not (df['volume'] >= 0).all():
            raise ValueError("Volume must be non-negative")

        # 验证价格关系
        if not (df['high'] >= df['low']).all():
            raise ValueError("High prices must be >= low prices")
        if not (df['close'] <= df['high']).all():
            raise ValueError("Close prices must be <= high prices")
        if not (df['close'] >= df['low']).all():
            raise ValueError("Close prices must be >= low prices")

        # 验证价格列是否存在
        if self.price_column not in df.columns:
            raise ValueError(f"Price column '{self.price_column}' not found in data")

    def _add_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        添加技术指标

        Args:
            df: 输入数据框

        Returns:
            pd.DataFrame: 添加了指标的数据框

        Raises:
            ValueError: 不支持的指标名称
        """
        df = df.copy()
        price_data = df[self.price_column]

        for indicator_name, params in self.indicators:
            if indicator_name == 'sma':
                window = params.get('window', 20)
                col_name = f'sma_{window}'
                df[col_name] = IndicatorCalculator.sma(price_data, window=window)

            elif indicator_name == 'ema':
                window = params.get('window', 20)
                col_name = f'ema_{window}'
                df[col_name] = IndicatorCalculator.ema(price_data, window=window)

            elif indicator_name == 'macd':
                fast = params.get('fast', 12)
                slow = params.get('slow', 26)
                signal = params.get('signal', 9)
                macd_result = IndicatorCalculator.macd(
                    price_data, fast=fast, slow=slow, signal=signal
                )
                df['macd'] = macd_result['macd']
                df['macd_signal'] = macd_result['signal']
                df['macd_histogram'] = macd_result['histogram']

            elif indicator_name == 'rsi':
                period = params.get('period', 14)
                col_name = f'rsi_{period}'
                df[col_name] = IndicatorCalculator.rsi(price_data, period=period)

            elif indicator_name == 'bollinger_bands':
                window = params.get('window', 20)
                num_std = params.get('num_std', 2)
                bb_result = IndicatorCalculator.bollinger_bands(
                    price_data, window=window, num_std=num_std
                )
                df['bb_upper'] = bb_result['upper']
                df['bb_middle'] = bb_result['middle']
                df['bb_lower'] = bb_result['lower']

            else:
                raise ValueError(
                    f"Unknown indicator: '{indicator_name}'. "
                    f"Supported indicators: 'sma', 'ema', 'macd', 'rsi', 'bollinger_bands'"
                )

        return df

    def __repr__(self) -> str:
        """返回DataLoader的字符串表示"""
        return (
            f"DataLoader(file_path='{self.file_path}', "
            f"date_column='{self.date_column}', "
            f"indicators={len(self.indicators)})"
        )
