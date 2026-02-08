"""
统一股票数据爬虫使用示例

演示如何使用UnifiedCrawler获取A股、港股、美股数据
"""

from stock_trading_system.data import UnifiedCrawler, MarketType, fetch_stock_data
from datetime import datetime, timedelta
import pandas as pd


def example_a_share():
    """示例1: 获取A股数据"""
    print("=" * 60)
    print("示例1: 获取A股数据")
    print("=" * 60)

    # 创建A股爬虫
    crawler = UnifiedCrawler(market=MarketType.A_SHARE)

    # 获取平安银行（000001）的数据
    df = crawler.fetch_daily_data(
        symbol="000001",
        start_date="2024-01-01",
        end_date="2024-12-31",
        adjust='qfq'  # 前复权
    )

    if df is not None:
        print(f"\n成功获取数据: {len(df)} 条记录")
        print("\n数据预览:")
        print(df.head())
        print("\n数据统计:")
        print(df.describe())
        print(f"\n数据列: {list(df.columns)}")
        print(f"数据类型:\n{df.dtypes}")
    else:
        print("获取数据失败")


def example_hk_stock():
    """示例2: 获取港股数据"""
    print("\n" + "=" * 60)
    print("示例2: 获取港股数据")
    print("=" * 60)

    # 创建港股爬虫
    crawler = UnifiedCrawler(market=MarketType.HK_STOCK)

    # 获取腾讯（00700）的数据
    df = crawler.fetch_daily_data(
        symbol="00700",  # 可以用 "00700" 或 "700" 或 "700.HK"
        start_date="2024-01-01",
        end_date="2024-12-31"
    )

    if df is not None:
        print(f"\n成功获取数据: {len(df)} 条记录")
        print("\n数据预览:")
        print(df.head())
        print("\n数据统计:")
        print(df.describe())
    else:
        print("获取数据失败")


def example_us_stock():
    """示例3: 获取美股数据"""
    print("\n" + "=" * 60)
    print("示例3: 获取美股数据")
    print("=" * 60)

    # 创建美股爬虫
    crawler = UnifiedCrawler(market=MarketType.US_STOCK)

    # 获取苹果（AAPL）的数据
    df = crawler.fetch_daily_data(
        symbol="AAPL",
        start_date="2024-01-01",
        end_date="2024-12-31"
    )

    if df is not None:
        print(f"\n成功获取数据: {len(df)} 条记录")
        print("\n数据预览:")
        print(df.head())
        print("\n数据统计:")
        print(df.describe())
    else:
        print("获取数据失败")


def example_convenience_function():
    """示例4: 使用便捷函数"""
    print("\n" + "=" * 60)
    print("示例4: 使用便捷函数")
    print("=" * 60)

    # 使用便捷函数直接获取数据
    df = fetch_stock_data(
        symbol="000001",
        market="A_SHARE",
        start_date="2024-06-01",
        end_date="2024-06-30"
    )

    if df is not None:
        print(f"\n成功获取数据: {len(df)} 条记录")
        print("\n数据预览:")
        print(df.head())
    else:
        print("获取数据失败")


def example_batch_fetch():
    """示例5: 批量获取多只股票"""
    print("\n" + "=" * 60)
    print("示例5: 批量获取多只股票")
    print("=" * 60)

    # 创建爬虫
    crawler = UnifiedCrawler(
        market=MarketType.A_SHARE,
        max_retries=2,
        retry_delay=0.5
    )

    # 批量获取多只股票
    symbols = ["000001", "000002", "600000", "600036"]
    results = crawler.batch_fetch(
        symbols=symbols,
        start_date="2024-01-01",
        end_date="2024-01-31",
        show_progress=True
    )

    # 统计结果
    success = [s for s, df in results.items() if df is not None]
    failed = [s for s, df in results.items() if df is None]

    print(f"\n批量获取完成:")
    print(f"  - 成功: {len(success)} 只")
    print(f"  - 失败: {len(failed)} 只")

    if success:
        print(f"\n成功的股票: {', '.join(success)}")
        # 显示第一只股票的数据
        first_symbol = success[0]
        print(f"\n{first_symbol} 数据预览:")
        print(results[first_symbol].head())

    if failed:
        print(f"\n失败的股票: {', '.join(failed)}")


def example_date_ranges():
    """示例6: 不同的日期范围指定方式"""
    print("\n" + "=" * 60)
    print("示例6: 不同的日期范围指定方式")
    print("=" * 60)

    crawler = UnifiedCrawler(market=MarketType.A_SHARE)

    # 方式1: 字符串日期
    print("\n方式1: 使用字符串日期")
    df1 = crawler.fetch_daily_data(
        symbol="000001",
        start_date="2024-01-01",
        end_date="2024-03-31"
    )
    if df1 is not None:
        print(f"获取 {len(df1)} 条数据 (2024 Q1)")

    # 方式2: datetime对象
    print("\n方式2: 使用datetime对象")
    df2 = crawler.fetch_daily_data(
        symbol="000001",
        start_date=datetime(2024, 4, 1),
        end_date=datetime(2024, 6, 30)
    )
    if df2 is not None:
        print(f"获取 {len(df2)} 条数据 (2024 Q2)")

    # 方式3: 相对日期（最近N天）
    print("\n方式3: 使用相对日期（最近30天）")
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    df3 = crawler.fetch_daily_data(
        symbol="000001",
        start_date=start_date,
        end_date=end_date
    )
    if df3 is not None:
        print(f"获取 {len(df3)} 条数据 (最近30天)")

    # 方式4: 使用默认日期（最近5年）
    print("\n方式4: 使用默认日期（最近5年）")
    df4 = crawler.fetch_daily_data(symbol="000001")
    if df4 is not None:
        print(f"获取 {len(df4)} 条数据 (默认5年)")


def example_data_integration():
    """示例7: 与现有系统集成"""
    print("\n" + "=" * 60)
    print("示例7: 与现有系统集成")
    print("=" * 60)

    from stock_trading_system.data.loader import DataLoader
    import tempfile
    import os

    # 获取数据
    crawler = UnifiedCrawler(market=MarketType.A_SHARE)
    df = crawler.fetch_daily_data(
        symbol="000001",
        start_date="2024-01-01",
        end_date="2024-12-31"
    )

    if df is not None:
        # 保存到临时CSV文件
        temp_file = tempfile.mktemp(suffix='.csv')
        df.to_csv(temp_file)

        print(f"数据已保存到: {temp_file}")

        # 使用现有的DataLoader加载
        try:
            loader = DataLoader(
                file_path=temp_file,
                date_column='date',
                indicators=[
                    ('sma', {'window': 20}),
                    ('ema', {'window': 12}),
                    ('macd', {'fast': 12, 'slow': 26, 'signal': 9})
                ]
            )

            df_with_indicators = loader.load()

            print(f"\n使用DataLoader加载成功，添加了技术指标")
            print(f"数据列: {list(df_with_indicators.columns)}")
            print("\n包含技术指标的数据预览:")
            print(df_with_indicators.tail(10))

        finally:
            # 清理临时文件
            if os.path.exists(temp_file):
                os.remove(temp_file)
                print(f"\n临时文件已删除")


def example_error_handling():
    """示例8: 错误处理"""
    print("\n" + "=" * 60)
    print("示例8: 错误处理")
    print("=" * 60)

    crawler = UnifiedCrawler(
        market=MarketType.A_SHARE,
        max_retries=2,
        retry_delay=0.5
    )

    # 测试无效的股票代码
    print("\n测试1: 无效的A股代码")
    df = crawler.fetch_daily_data(symbol="999999")
    if df is None:
        print("正确处理：返回None")

    # 测试无效的日期范围
    print("\n测试2: 未来的日期范围")
    df = crawler.fetch_daily_data(
        symbol="000001",
        start_date="2030-01-01",
        end_date="2030-12-31"
    )
    if df is None:
        print("正确处理：返回None")


def main():
    """运行所有示例"""
    print("\n统一股票数据爬虫 - 使用示例")
    print("=" * 60)

    # 选择要运行的示例
    examples = {
        '1': ('A股数据', example_a_share),
        '2': ('港股数据', example_hk_stock),
        '3': ('美股数据', example_us_stock),
        '4': ('便捷函数', example_convenience_function),
        '5': ('批量获取', example_batch_fetch),
        '6': ('日期范围', example_date_ranges),
        '7': ('系统集成', example_data_integration),
        '8': ('错误处理', example_error_handling),
    }

    print("\n请选择要运行的示例:")
    for key, (name, _) in examples.items():
        print(f"  {key}. {name}")
    print("  0. 运行所有示例")
    print("  q. 退出")

    choice = input("\n请输入选项: ").strip()

    if choice.lower() == 'q':
        print("退出")
        return

    if choice == '0':
        # 运行所有示例
        for _, func in examples.values():
            try:
                func()
            except Exception as e:
                print(f"\n示例执行出错: {e}")
                import traceback
                traceback.print_exc()
    elif choice in examples:
        # 运行选定的示例
        name, func = examples[choice]
        try:
            func()
        except Exception as e:
            print(f"\n示例执行出错: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("无效的选项")

    print("\n" + "=" * 60)
    print("示例运行完成！")


if __name__ == '__main__':
    main()
