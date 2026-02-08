#!/usr/bin/env python3
"""
测试期货数据爬虫功能

验证 UnifiedCrawler 对期货的支持
"""

import sys
sys.path.append('/Users/wink/Desktop/my_ai_agent/stock_trading_system')

from stock_trading_system.data import UnifiedCrawler, MarketType
from datetime import datetime, timedelta

def test_cn_futures():
    """测试中国期货爬虫"""
    print("\n" + "="*80)
    print("测试中国期货爬虫")
    print("="*80)

    try:
        # 创建中国期货爬虫
        crawler = UnifiedCrawler(market=MarketType.FUTURES_CN)
        print(f"✓ 成功创建中国期货爬虫: {crawler}")

        # 测试获取期货列表
        print("\n[测试1] 获取中国期货列表...")
        futures_list = crawler.get_stock_list(index_filter='all')
        print(f"  ✓ 成功获取 {len(futures_list)} 个期货合约")
        print(f"  前 5 个合约:")
        for f in futures_list[:5]:
            print(f"    - {f['symbol']}: {f['name']} ({f.get('exchange', 'N/A')})")

        # 测试获取单个期货数据
        print("\n[测试2] 获取黄金期货历史数据...")
        df = crawler.fetch_daily_data(
            symbol='AU0',
            start_date='2024-01-01',
            end_date='2024-12-31'
        )

        if df is not None and not df.empty:
            print(f"  ✓ 成功获取 {len(df)} 条数据")
            print(f"  日期范围: {df.index.min()} 至 {df.index.max()}")
            print(f"  列名: {list(df.columns)}")
            print(f"  最新 3 条数据:")
            print(df.tail(3))
        else:
            print(f"  ✗ 未获取到数据")
            return False

        return True

    except Exception as e:
        print(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_us_futures():
    """测试美国期货爬虫"""
    print("\n" + "="*80)
    print("测试美国期货爬虫")
    print("="*80)

    try:
        # 创建美国期货爬虫
        crawler = UnifiedCrawler(market=MarketType.FUTURES_US)
        print(f"✓ 成功创建美国期货爬虫: {crawler}")

        # 测试获取期货列表
        print("\n[测试1] 获取美国期货列表...")
        futures_list = crawler.get_stock_list(index_filter='all')
        print(f"  ✓ 成功获取 {len(futures_list)} 个期货合约")
        print(f"  所有合约:")
        for f in futures_list:
            print(f"    - {f['symbol']}: {f['name']} ({f.get('category', 'N/A')})")

        # 测试获取单个期货数据
        print("\n[测试2] 获取WTI原油期货历史数据...")
        df = crawler.fetch_daily_data(
            symbol='CL=F',
            start_date='2024-11-01',
            end_date='2024-12-31'
        )

        if df is not None and not df.empty:
            print(f"  ✓ 成功获取 {len(df)} 条数据")
            print(f"  日期范围: {df.index.min()} 至 {df.index.max()}")
            print(f"  列名: {list(df.columns)}")
            print(f"  最新 3 条数据:")
            print(df.tail(3))
        else:
            print(f"  ✗ 未获取到数据")
            return False

        return True

    except Exception as e:
        print(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_data_standardization():
    """测试数据标准化"""
    print("\n" + "="*80)
    print("测试数据标准化")
    print("="*80)

    # 中国期货
    print("\n[中国期货数据格式]")
    try:
        crawler = UnifiedCrawler(market=MarketType.FUTURES_CN)
        df = crawler.fetch_daily_data('AU0', '2024-12-01', '2024-12-31')
        if df is not None:
            print(f"  形状: {df.shape}")
            print(f"  列名: {list(df.columns)}")
            print(f"  数据类型: {df.dtypes.to_dict()}")
    except Exception as e:
        print(f"  ✗ 错误: {e}")

    # 美国期货
    print("\n[美国期货数据格式]")
    try:
        crawler = UnifiedCrawler(market=MarketType.FUTURES_US)
        df = crawler.fetch_daily_data('CL=F', '2024-12-01', '2024-12-31')
        if df is not None:
            print(f"  形状: {df.shape}")
            print(f"  列名: {list(df.columns)}")
            print(f"  数据类型: {df.dtypes.to_dict()}")
    except Exception as e:
        print(f"  ✗ 错误: {e}")

    return True


def main():
    """运行所有测试"""
    print("\n" + "="*80)
    print("期货数据爬虫功能测试")
    print("="*80)
    print(f"测试时间: {datetime.now()}")

    # 测试中国期货
    cn_success = test_cn_futures()

    # 测试美国期货
    us_success = test_us_futures()

    # 测试数据标准化
    test_data_standardization()

    # 总结
    print("\n" + "="*80)
    print("测试总结")
    print("="*80)
    print(f"中国期货爬虫: {'✓ 通过' if cn_success else '✗ 失败'}")
    print(f"美国期货爬虫: {'✓ 通过' if us_success else '✗ 失败'}")

    if cn_success and us_success:
        print("\n✓ 期货爬虫功能测试全部通过！")
        return 0
    else:
        print("\n✗ 部分测试失败，需要修复")
        return 1


if __name__ == '__main__':
    sys.exit(main())
