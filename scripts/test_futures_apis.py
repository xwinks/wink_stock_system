#!/usr/bin/env python3
"""
测试期货数据源 API

验证 AkShare 和 yFinance 对期货数据的支持
"""

import pandas as pd
from datetime import datetime, timedelta
import sys

def test_akshare_futures():
    """测试 AkShare 中国期货数据"""
    print("\n" + "="*80)
    print("测试 AkShare 中国期货 API")
    print("="*80)

    try:
        import akshare as ak
        print(f"✓ AkShare 版本: {ak.__version__}")
    except ImportError as e:
        print(f"✗ AkShare 未安装: {e}")
        return False

    # 测试1: 获取主力合约列表
    print("\n[测试1] 获取主力连续合约列表...")
    try:
        main_futures = ak.futures_display_main_sina()
        print(f"  ✓ 成功获取 {len(main_futures)} 个主力合约")
        print(f"  列名: {list(main_futures.columns)}")
        print(f"  主力合约示例:")
        print(main_futures.head(10).to_string(index=False))
    except Exception as e:
        print(f"  ✗ 失败: {str(e)[:200]}")
        return False

    # 测试2: 获取具体合约历史数据
    print("\n[测试2] 获取主力连续合约历史数据...")
    test_contracts = [
        ('AU0', '上海黄金主力连续'),
        ('CU0', '上海铜主力连续'),
        ('RB0', '上海螺纹钢主力连续'),
        ('IF0', '沪深300股指期货主力'),
        ('CL0', '原油主力连续'),
    ]

    results = []
    for symbol, name in test_contracts:
        try:
            print(f"\n  - 测试 {symbol} ({name})...")

            # 使用正确的 API
            df = ak.futures_zh_daily_sina(symbol=symbol)

            if df is not None and not df.empty:
                print(f"    ✓ 成功获取 {len(df)} 条数据")
                print(f"    日期范围: {df['date'].min()} 至 {df['date'].max()}")
                print(f"    列名: {list(df.columns)}")
                print(f"    最新数据: {df.iloc[-1].to_dict()}")
                results.append((symbol, True, df))
            else:
                print(f"    ✗ 返回空数据")
                results.append((symbol, False, None))

        except Exception as e:
            print(f"    ✗ 失败: {str(e)[:150]}")
            results.append((symbol, False, None))

    # 测试3: 分析数据格式
    print("\n[测试3] 数据格式分析...")
    for symbol, success, df in results:
        if success and df is not None:
            print(f"\n  {symbol} 数据结构:")
            print(f"    - 形状: {df.shape}")
            print(f"    - 列名: {list(df.columns)}")
            print(f"    - 数据类型:\n{df.dtypes}")
            print(f"    - 最新 3 条数据:")
            print(df.tail(3).to_string(index=False))
            break

    return sum(1 for _, success, _ in results if success) > 0


def test_yfinance_futures():
    """测试 yFinance 美国期货数据"""
    print("\n" + "="*80)
    print("测试 yFinance 美国期货 API")
    print("="*80)

    try:
        import yfinance as yf
        print(f"✓ yFinance 版本: {yf.__version__}")
    except ImportError as e:
        print(f"✗ yFinance 未安装: {e}")
        return False

    # 测试期货合约
    print("\n[测试] 获取美国期货历史数据...")
    test_contracts = [
        ('CL=F', 'WTI 原油'),
        ('GC=F', '黄金'),
        ('SI=F', '白银'),
        ('ES=F', 'E-mini 标普500'),
        ('NQ=F', 'E-mini 纳斯达克100'),
        ('ZN=F', '10年期国债'),
        ('ZC=F', '玉米'),
        ('ZW=F', '小麦'),
    ]

    results = []
    end_date = datetime.now()
    start_date = end_date - timedelta(days=60)

    for symbol, name in test_contracts:
        try:
            print(f"\n  - 测试 {symbol} ({name})...")

            ticker = yf.Ticker(symbol)
            df = ticker.history(start=start_date, end=end_date, timeout=30)

            if df is not None and not df.empty:
                print(f"    ✓ 成功获取 {len(df)} 条数据")
                print(f"    日期范围: {df.index.min()} 至 {df.index.max()}")
                print(f"    列名: {list(df.columns)}")
                results.append((symbol, True, df))
            else:
                print(f"    ✗ 返回空数据")
                results.append((symbol, False, None))

        except Exception as e:
            print(f"    ✗ 失败: {str(e)[:100]}")
            results.append((symbol, False, None))

    # 分析数据格式
    print("\n[分析] 数据格式...")
    for symbol, success, df in results:
        if success and df is not None:
            print(f"\n  {symbol} 数据结构:")
            print(f"    - 形状: {df.shape}")
            print(f"    - 列名: {list(df.columns)}")
            print(f"    - 数据类型:\n{df.dtypes}")
            print(f"    - 最新 3 条数据:")
            print(df.tail(3))
            break

    return sum(1 for _, success, _ in results if success) > 0


def test_data_standardization():
    """测试数据标准化到统一格式"""
    print("\n" + "="*80)
    print("数据标准化测试")
    print("="*80)

    # 统一格式：date, open, high, low, close, volume
    standard_columns = ['date', 'open', 'high', 'low', 'close', 'volume']

    # AkShare 数据格式转换测试
    print("\n[AkShare 数据格式转换]")
    try:
        import akshare as ak
        df = ak.futures_zh_daily_sina(symbol='AU0')
        print(f"  原始列名: {list(df.columns)}")

        # 转换为标准格式
        df_standard = df[standard_columns].copy()
        df_standard['date'] = pd.to_datetime(df_standard['date'])
        df_standard = df_standard.set_index('date')

        print(f"  ✓ 标准化后形状: {df_standard.shape}")
        print(f"  ✓ 标准化后列名: {list(df_standard.columns)}")
        print(f"  最新数据:\n{df_standard.tail(2)}")
    except Exception as e:
        print(f"  ✗ 转换失败: {e}")

    # yFinance 数据格式转换测试
    print("\n[yFinance 数据格式转换]")
    try:
        import yfinance as yf
        ticker = yf.Ticker('CL=F')
        df = ticker.history(period='1mo', timeout=30)

        print(f"  原始列名: {list(df.columns)}")

        # 转换为标准格式
        df_standard = df[['Open', 'High', 'Low', 'Close', 'Volume']].copy()
        df_standard.columns = [c.lower() for c in df_standard.columns]
        df_standard = df_standard.reset_index()
        df_standard = df_standard.rename(columns={'Date': 'date'})
        df_standard['date'] = pd.to_datetime(df_standard['date'])
        df_standard = df_standard.set_index('date')

        print(f"  ✓ 标准化后形状: {df_standard.shape}")
        print(f"  ✓ 标准化后列名: {list(df_standard.columns)}")
        print(f"  最新数据:\n{df_standard.tail(2)}")
    except Exception as e:
        print(f"  ✗ 转换失败: {e}")

    return True


def main():
    """运行所有测试"""
    print("\n" + "="*80)
    print("期货数据源 API 测试")
    print("="*80)
    print(f"测试时间: {datetime.now()}")

    # 测试中国期货
    cn_success = test_akshare_futures()

    # 测试美国期货
    us_success = test_yfinance_futures()

    # 测试数据标准化
    test_data_standardization()

    # 总结
    print("\n" + "="*80)
    print("测试总结")
    print("="*80)
    print(f"AkShare 中国期货: {'✓ 可用' if cn_success else '✗ 不可用'}")
    print(f"yFinance 美国期货: {'✓ 可用' if us_success else '✗ 不可用'}")

    if cn_success and us_success:
        print("\n✓ 两个数据源都可用，可以开始实现期货功能！")
        return 0
    else:
        print("\n✗ 部分数据源不可用，需要进一步调试")
        return 1


if __name__ == '__main__':
    sys.exit(main())
