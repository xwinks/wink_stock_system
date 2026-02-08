#!/usr/bin/env python3
"""
测试期货数据存储功能

验证 DataManager 对期货数据的支持
"""

import sys
sys.path.append('/Users/wink/Desktop/my_ai_agent/stock_trading_system')

from stock_trading_system.data import UnifiedCrawler, DataManager, MarketType

def test_cn_futures_storage():
    """测试中国期货数据存储"""
    print("\n" + "="*80)
    print("测试中国期货数据存储")
    print("="*80)

    try:
        # 创建爬虫和数据管理器
        crawler = UnifiedCrawler(market=MarketType.FUTURES_CN)
        dm = DataManager()

        # 获取数据
        print("\n[1] 获取黄金期货数据...")
        df = crawler.fetch_daily_data('AU0', '2024-12-01', '2024-12-31')

        if df is None or df.empty:
            print("  ✗ 未获取到数据")
            return False

        print(f"  ✓ 成功获取 {len(df)} 条数据")

        # 保存数据
        print("\n[2] 保存数据...")
        success = dm.save_daily_data('AU0', df, MarketType.FUTURES_CN)
        if not success:
            print("  ✗ 保存失败")
            return False
        print("  ✓ 数据已保存")

        # 检查数据是否存在
        print("\n[3] 检查数据是否存在...")
        exists = dm.exists('AU0', MarketType.FUTURES_CN)
        print(f"  {'✓' if exists else '✗'} 数据文件存在: {exists}")

        # 读取数据
        print("\n[4] 读取数据...")
        loaded_df = dm.get_daily_data('AU0', MarketType.FUTURES_CN)
        print(f"  ✓ 成功读取 {len(loaded_df)} 条数据")

        # 验证数据
        print("\n[5] 验证数据一致性...")
        if len(df) == len(loaded_df):
            print(f"  ✓ 数据量一致: {len(df)} 条")
        else:
            print(f"  ✗ 数据量不一致: 原始 {len(df)} vs 读取 {len(loaded_df)}")

        # 获取日期范围
        print("\n[6] 获取日期范围...")
        date_range = dm.get_date_range('AU0', MarketType.FUTURES_CN)
        if date_range:
            print(f"  ✓ 日期范围: {date_range[0]} 至 {date_range[1]}")
        else:
            print("  ✗ 未获取到日期范围")

        return True

    except Exception as e:
        print(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_us_futures_storage():
    """测试美国期货数据存储"""
    print("\n" + "="*80)
    print("测试美国期货数据存储")
    print("="*80)

    try:
        # 创建爬虫和数据管理器
        crawler = UnifiedCrawler(market=MarketType.FUTURES_US)
        dm = DataManager()

        # 获取数据
        print("\n[1] 获取WTI原油期货数据...")
        df = crawler.fetch_daily_data('CL=F', '2024-12-01', '2024-12-31')

        if df is None or df.empty:
            print("  ✗ 未获取到数据")
            return False

        print(f"  ✓ 成功获取 {len(df)} 条数据")

        # 保存数据
        print("\n[2] 保存数据...")
        success = dm.save_daily_data('CL=F', df, MarketType.FUTURES_US)
        if not success:
            print("  ✗ 保存失败")
            return False
        print("  ✓ 数据已保存")

        # 检查数据是否存在
        print("\n[3] 检查数据是否存在...")
        exists = dm.exists('CL=F', MarketType.FUTURES_US)
        print(f"  {'✓' if exists else '✗'} 数据文件存在: {exists}")

        # 读取数据
        print("\n[4] 读取数据...")
        loaded_df = dm.get_daily_data('CL=F', MarketType.FUTURES_US)
        print(f"  ✓ 成功读取 {len(loaded_df)} 条数据")

        # 验证数据
        print("\n[5] 验证数据一致性...")
        if len(df) == len(loaded_df):
            print(f"  ✓ 数据量一致: {len(df)} 条")
        else:
            print(f"  ✗ 数据量不一致: 原始 {len(df)} vs 读取 {len(loaded_df)}")

        # 获取日期范围
        print("\n[6] 获取日期范围...")
        date_range = dm.get_date_range('CL=F', MarketType.FUTURES_US)
        if date_range:
            print(f"  ✓ 日期范围: {date_range[0]} 至 {date_range[1]}")
        else:
            print("  ✗ 未获取到日期范围")

        return True

    except Exception as e:
        print(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_futures_list_storage():
    """测试期货列表存储"""
    print("\n" + "="*80)
    print("测试期货列表存储")
    print("="*80)

    try:
        dm = DataManager()

        # 测试中国期货列表
        print("\n[1] 获取并保存中国期货列表...")
        cn_crawler = UnifiedCrawler(market=MarketType.FUTURES_CN)
        cn_list = cn_crawler.get_stock_list(index_filter='all')

        if cn_list:
            print(f"  ✓ 获取到 {len(cn_list)} 个期货合约")
            success = dm.save_stock_list(cn_list, MarketType.FUTURES_CN)
            print(f"  {'✓' if success else '✗'} 保存中国期货列表")

            # 读取列表
            loaded_list = dm.get_stock_list(MarketType.FUTURES_CN)
            print(f"  ✓ 读取到 {len(loaded_list)} 个期货合约")
        else:
            print("  ✗ 未获取到中国期货列表")

        # 测试美国期货列表
        print("\n[2] 获取并保存美国期货列表...")
        us_crawler = UnifiedCrawler(market=MarketType.FUTURES_US)
        us_list = us_crawler.get_stock_list(index_filter='all')

        if us_list:
            print(f"  ✓ 获取到 {len(us_list)} 个期货合约")
            success = dm.save_stock_list(us_list, MarketType.FUTURES_US)
            print(f"  {'✓' if success else '✗'} 保存美国期货列表")

            # 读取列表
            loaded_list = dm.get_stock_list(MarketType.FUTURES_US)
            print(f"  ✓ 读取到 {len(loaded_list)} 个期货合约")
        else:
            print("  ✗ 未获取到美国期货列表")

        return True

    except Exception as e:
        print(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("\n" + "="*80)
    print("期货数据存储功能测试")
    print("="*80)

    # 测试中国期货存储
    cn_success = test_cn_futures_storage()

    # 测试美国期货存储
    us_success = test_us_futures_storage()

    # 测试期货列表存储
    list_success = test_futures_list_storage()

    # 总结
    print("\n" + "="*80)
    print("测试总结")
    print("="*80)
    print(f"中国期货存储: {'✓ 通过' if cn_success else '✗ 失败'}")
    print(f"美国期货存储: {'✓ 通过' if us_success else '✗ 失败'}")
    print(f"期货列表存储: {'✓ 通过' if list_success else '✗ 失败'}")

    if cn_success and us_success and list_success:
        print("\n✓ 期货数据存储功能测试全部通过！")
        return 0
    else:
        print("\n✗ 部分测试失败，需要修复")
        return 1


if __name__ == '__main__':
    sys.exit(main())
