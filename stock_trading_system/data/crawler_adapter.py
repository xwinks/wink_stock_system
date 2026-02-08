"""
数据爬虫接口适配器模块

提供与爬虫系统的接口兼容层，使回测系统可以直接使用爬虫数据。
"""

import pandas as pd
from pathlib import Path
from typing import Optional, Union, List
from datetime import datetime

from stock_trading_system.data.loader import DataLoader


class CrawlerDataAdapter:
    """
    爬虫数据适配器

    将爬虫获取的数据转换为回测系统所需的格式。

    Attributes:
        data_dir: 爬虫数据存储目录
        daily_dir: 日度数据目录
        minute_dir: 分钟数据目录

    Example:
        >>> adapter = CrawlerDataAdapter(data_dir='./data')
        >>> data = adapter.load_stock('000001', start_date='2024-01-01')
        >>> print(data.head())
    """

    def __init__(self, data_dir: Union[str, Path] = './data'):
        """
        初始化适配器

        Args:
            data_dir: 爬虫数据存储目录
        """
        self.data_dir = Path(data_dir)
        self.daily_dir = self.data_dir / 'daily'
        self.minute_dir = self.data_dir / 'minute'

        # 验证目录存在
        if not self.data_dir.exists():
            raise FileNotFoundError(f"数据目录不存在: {self.data_dir}")

    def list_available_stocks(self, data_type: str = 'daily') -> List[str]:
        """
        列出可用的股票代码

        Args:
            data_type: 数据类型 ('daily' 或 'minute')

        Returns:
            股票代码列表

        Example:
            >>> adapter = CrawlerDataAdapter()
            >>> stocks = adapter.list_available_stocks()
            >>> print(f"可用股票数量: {len(stocks)}")
        """
        if data_type == 'daily':
            data_path = self.daily_dir
        elif data_type == 'minute':
            data_path = self.minute_dir
        else:
            raise ValueError(f"不支持的数据类型: {data_type}")

        if not data_path.exists():
            return []

        stock_files = list(data_path.glob('*.csv'))
        # 提取股票代码（去掉.csv扩展名）
        stock_codes = [f.stem for f in stock_files if f.is_file()]

        return sorted(stock_codes)

    def load_stock(
        self,
        symbol: str,
        data_type: str = 'daily',
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None,
        adjust_column_names: bool = True
    ) -> pd.DataFrame:
        """
        加载指定股票的数据

        Args:
            symbol: 股票代码
            data_type: 数据类型 ('daily' 或 'minute')
            start_date: 起始日期
            end_date: 结束日期
            adjust_column_names: 是否调整列名为回测系统标准格式

        Returns:
            标准格式的OHLCV数据

        Raises:
            FileNotFoundError: 数据文件不存在

        Example:
            >>> adapter = CrawlerDataAdapter()
            >>> data = adapter.load_stock('000001', start_date='2024-01-01')
            >>> print(data[['close', 'volume']].head())
        """
        # 确定数据路径
        if data_type == 'daily':
            file_path = self.daily_dir / f'{symbol}.csv'
        elif data_type == 'minute':
            file_path = self.minute_dir / f'{symbol}_min1.csv'
        else:
            raise ValueError(f"不支持的数据类型: {data_type}")

        # 检查文件是否存在
        if not file_path.exists():
            raise FileNotFoundError(f"股票数据文件不存在: {file_path}")

        # 使用DataLoader加载数据
        loader = DataLoader(
            file_path=file_path,
            date_column='日期' if adjust_column_names else None,
            start_date=start_date,
            end_date=end_date
        )

        try:
            data = loader.load()
        except Exception as e:
            # 如果使用中文日期列失败，尝试使用其他可能的列名
            try:
                data = pd.read_csv(file_path)
                # 尝试识别日期列
                date_cols = ['date', 'Date', '日期', '时间', 'time', 'Time']
                date_col = None
                for col in data.columns:
                    if any(dc in col for dc in date_cols):
                        date_col = col
                        break

                if date_col:
                    data[date_col] = pd.to_datetime(data[date_col])
                    data.set_index(date_col, inplace=True)
                    data.sort_index(inplace=True)

                # 应用日期过滤
                if start_date:
                    start_date = pd.Timestamp(start_date)
                    data = data[data.index >= start_date]
                if end_date:
                    end_date = pd.Timestamp(end_date)
                    data = data[data.index <= end_date]

            except Exception as e2:
                raise ValueError(f"加载数据失败: {e}, 原始错误: {e2}")

        # 调整列名为标准格式
        if adjust_column_names:
            data = self._standardize_column_names(data)

        return data

    def _standardize_column_names(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        标准化列名为回测系统要求的格式

        Args:
            data: 原始数据

        Returns:
            列名标准化后的数据
        """
        # 创建列名映射
        column_mapping = {}

        # 常见的中文列名映射
        chinese_mapping = {
            '日期': 'date',
            '开盘': 'open',
            '最高': 'high',
            '最低': 'low',
            '收盘': 'close',
            '成交量': 'volume',
            '成交额': 'amount',
            '涨跌幅': 'change_pct',
            '涨跌额': 'change',
            '换手率': 'turnover'
        }

        # 应用映射
        new_columns = {}
        for col in data.columns:
            col_lower = col.lower()
            if col in chinese_mapping:
                new_columns[col] = chinese_mapping[col]
            elif 'open' in col_lower or '开盘' in col:
                new_columns[col] = 'open'
            elif 'high' in col_lower or '最高' in col:
                new_columns[col] = 'high'
            elif 'low' in col_lower or '最低' in col:
                new_columns[col] = 'low'
            elif 'close' in col_lower or '收盘' in col:
                new_columns[col] = 'close'
            elif 'volume' in col_lower or '成交量' in col or '量' in col:
                new_columns[col] = 'volume'
            elif 'amount' in col_lower or '成交额' in col or '额' in col:
                new_columns[col] = 'amount'

        if new_columns:
            data = data.rename(columns=new_columns)

        # 确保必需的列存在
        required_cols = ['open', 'high', 'low', 'close', 'volume']
        missing_cols = [col for col in required_cols if col not in data.columns]

        if missing_cols:
            raise ValueError(
                f"数据缺少必需列: {missing_cols}. "
                f"可用列: {list(data.columns)}"
            )

        return data

    def load_multiple_stocks(
        self,
        symbols: List[str],
        data_type: str = 'daily',
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None
    ) -> dict:
        """
        加载多个股票的数据

        Args:
            symbols: 股票代码列表
            data_type: 数据类型
            start_date: 起始日期
            end_date: 结束日期

        Returns:
            字典，键为股票代码，值为对应的DataFrame

        Example:
            >>> adapter = CrawlerDataAdapter()
            >>> data_dict = adapter.load_multiple_stocks(['000001', '000002'])
            >>> for symbol, data in data_dict.items():
            ...     print(f"{symbol}: {len(data)} 条数据")
        """
        data_dict = {}

        for symbol in symbols:
            try:
                data = self.load_stock(
                    symbol=symbol,
                    data_type=data_type,
                    start_date=start_date,
                    end_date=end_date
                )
                data_dict[symbol] = data
            except FileNotFoundError:
                # 跳过不存在的股票
                continue
            except Exception as e:
                print(f"警告: 加载 {symbol} 数据失败: {e}")
                continue

        return data_dict

    def get_stock_info(self) -> pd.DataFrame:
        """
        获取股票列表信息

        Returns:
            股票列表DataFrame

        Raises:
            FileNotFoundError: 股票列表文件不存在
        """
        stock_list_file = self.data_dir / 'stock_list.csv'

        if not stock_list_file.exists():
            raise FileNotFoundError(f"股票列表文件不存在: {stock_list_file}")

        return pd.read_csv(stock_list_file, encoding='utf-8-sig')

    def validate_data_completeness(
        self,
        symbol: str,
        data_type: str = 'daily',
        expected_dates: Optional[pd.DatetimeIndex] = None
    ) -> dict:
        """
        验证数据完整性

        Args:
            symbol: 股票代码
            data_type: 数据类型
            expected_dates: 期望的日期索引（可选）

        Returns:
            验证结果字典，包含：
                - is_complete: 是否完整
                - missing_dates: 缺失的日期列表
                - total_records: 总记录数
                - date_range: 日期范围
                - completeness_ratio: 完整性比例
        """
        try:
            data = self.load_stock(symbol, data_type=data_type)
        except FileNotFoundError:
            return {
                'is_complete': False,
                'missing_dates': [],
                'total_records': 0,
                'date_range': None,
                'completeness_ratio': 0.0,
                'error': '数据文件不存在'
            }

        total_records = len(data)
        date_range = (data.index.min(), data.index.max()) if len(data) > 0 else None

        if expected_dates is None:
            # 如果没有提供期望日期，假设数据完整
            return {
                'is_complete': True,
                'missing_dates': [],
                'total_records': total_records,
                'date_range': date_range,
                'completeness_ratio': 1.0
            }

        # 检查缺失的日期
        missing_dates = expected_dates.difference(data.index)
        completeness_ratio = 1.0 - (len(missing_dates) / len(expected_dates))

        return {
            'is_complete': len(missing_dates) == 0,
            'missing_dates': missing_dates.tolist(),
            'total_records': total_records,
            'date_range': date_range,
            'completeness_ratio': completeness_ratio
        }

    def __repr__(self) -> str:
        """字符串表示"""
        return (
            f"CrawlerDataAdapter("
            f"data_dir='{self.data_dir}', "
            f"daily_stocks={len(self.list_available_stocks('daily'))}"
            f")"
        )
