#!/usr/bin/env python3
"""
K线数据重采样工具

支持将5分钟数据重采样为不同时间粒度：
- 5分钟（原始数据）
- 15分钟
- 30分钟
- 1小时
- 4小时
- 1天
- 1周
- 1月
"""

import pandas as pd
from typing import Optional, List
from enum import Enum


class TimeGranularity(Enum):
    """时间粒度枚举"""
    MIN_5 = '5min'       # 5分钟
    MIN_15 = '15min'     # 15分钟
    MIN_30 = '30min'     # 30分钟
    HOUR_1 = '1h'        # 1小时
    HOUR_4 = '4h'        # 4小时
    DAY = '1D'           # 日线
    WEEK = '1W'          # 周线
    MONTH = '1ME'        # 月线


class KLineResampler:
    """K线数据重采样器"""

    # 时间粒度对应的中文名称
    GRANULARITY_NAMES = {
        '5min': '5分钟',
        '15min': '15分钟',
        '30min': '30分钟',
        '1h': '1小时',
        '4h': '4小时',
        '1D': '日线',
        '1W': '周线',
        '1ME': '月线'
    }

    def __init__(self, df: pd.DataFrame):
        """
        初始化重采样器

        Args:
            df: 原始K线数据，必须包含 'datetime', 'open', 'high', 'low', 'close', 'volume' 列
        """
        # 复制数据
        self.df = df.copy()

        # 确保datetime是索引
        if 'datetime' in self.df.columns:
            self.df['datetime'] = pd.to_datetime(self.df['datetime'])
            self.df.set_index('datetime', inplace=True)

        # 确保按时间排序
        self.df.sort_index(inplace=True)

        # 验证必需列
        required_cols = ['open', 'high', 'low', 'close', 'volume']
        missing_cols = set(required_cols) - set(self.df.columns)
        if missing_cols:
            raise ValueError(f"数据缺少必需列: {missing_cols}")

    def resample(self, granularity: str = '1H') -> pd.DataFrame:
        """
        重采样为指定时间粒度

        Args:
            granularity: 时间粒度，支持 '5min', '15min', '30min', '1H', '4H', '1D', '1W', '1M'

        Returns:
            pd.DataFrame: 重采样后的K线数据

        Examples:
            >>> resampler = KLineResampler(df)
            >>> hourly_df = resampler.resample('1H')  # 转换为1小时K线
            >>> daily_df = resampler.resample('1D')   # 转换为日K线
        """
        if granularity not in self.GRANULARITY_NAMES:
            raise ValueError(
                f"不支持的时间粒度: {granularity}，"
                f"支持的粒度: {list(self.GRANULARITY_NAMES.keys())}"
            )

        # 重采样
        resampled = self.df.resample(granularity).agg({
            'open': 'first',      # 开盘价：第一个
            'high': 'max',        # 最高价：最大值
            'low': 'min',         # 最低价：最小值
            'close': 'last',      # 收盘价：最后一个
            'volume': 'sum',      # 成交量：求和
            'amount': 'sum' if 'amount' in self.df.columns else None  # 成交额：求和
        })

        # 删除空行（没有数据的周期）
        resampled.dropna(subset=['open', 'high', 'low', 'close'], inplace=True)

        # 重置索引
        resampled.reset_index(inplace=True)

        return resampled

    def get_available_granularities(self) -> List[str]:
        """
        获取可用的重采样粒度列表

        Returns:
            list: 可用的粒度列表
        """
        return list(self.GRANULARITY_NAMES.keys())

    def resample_multiple(self, granularities: List[str]) -> dict:
        """
        同时重采样为多个时间粒度

        Args:
            granularities: 时间粒度列表，如 ['1H', '4H', '1D']

        Returns:
            dict: 字典，键为粒度，值为对应的DataFrame
        """
        result = {}
        for granularity in granularities:
            try:
                result[granularity] = self.resample(granularity)
            except Exception as e:
                print(f"重采样 {granularity} 失败: {e}")
        return result


def load_and_resample(file_path: str, granularity: str = '1H') -> pd.DataFrame:
    """
    加载parquet文件并重采样

    Args:
        file_path: parquet文件路径
        granularity: 目标时间粒度

    Returns:
        pd.DataFrame: 重采样后的数据
    """
    # 读取数据
    df = pd.read_parquet(file_path)

    # 重采样
    resampler = KLineResampler(df)
    return resampler.resample(granularity)


def main():
    """命令行入口"""
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(
        description='K线数据重采样工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 查看5分钟数据
  python resampler.py --file data/5min/600519_5min.parquet

  # 转换为1小时数据
  python resampler.py --file data/5min/600519_5min.parquet --granularity 1H

  # 转换为日线数据
  python resampler.py --file data/5min/600519_5min.parquet --granularity 1D

  # 保存重采样后的数据
  python resampler.py --file data/5min/600519_5min.parquet --granularity 1H --output data/1hour/600519_1H.parquet
        """
    )

    parser.add_argument(
        '--file',
        type=str,
        required=True,
        help='输入的parquet文件路径'
    )
    parser.add_argument(
        '--granularity',
        type=str,
        default='1H',
        choices=['5min', '15min', '30min', '1H', '4H', '1D', '1W', '1M'],
        help='目标时间粒度（默认: 1H）'
    )
    parser.add_argument(
        '--output',
        type=str,
        help='输出文件路径（可选，不指定则只显示统计信息）'
    )

    args = parser.parse_args()

    # 读取文件
    print(f"读取文件: {args.file}")
    df = pd.read_parquet(args.file)

    print(f"原始数据: {len(df)} 条")
    print(f"时间范围: {df['datetime'].min()} 至 {df['datetime'].max()}")

    # 重采样
    print(f"\n重采样为: {KLineResampler.GRANULARITY_NAMES[args.granularity]}")
    resampler = KLineResampler(df)
    resampled_df = resampler.resample(args.granularity)

    print(f"重采样后: {len(resampled_df)} 条")
    print(f"时间范围: {resampled_df['datetime'].min()} 至 {resampled_df['datetime'].max()}")

    # 显示前5行
    print(f"\n前5行数据:")
    print(resampled_df.head())

    # 保存
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        resampled_df.to_parquet(output_path, index=False)
        print(f"\n已保存到: {output_path}")


if __name__ == '__main__':
    main()
