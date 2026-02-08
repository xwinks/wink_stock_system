"""
批量回测示例

这个示例展示了如何对多只股票进行批量回测：
1. 批量加载多只股票的数据
2. 对每只股票运行相同的策略
3. 汇总所有回测结果
4. 按不同指标排序和筛选
5. 生成批量回测报告

运行方式：
    python batch_backtest.py
"""

import sys
from pathlib import Path
from typing import List, Dict, Any
import pandas as pd

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.data.loader import DataLoader
from stock_trading_system.strategies.ma_strategy import MAStrategy
from stock_trading_system.strategies.macd_strategy import MACDStrategy
from stock_trading_system.core.engine import BacktestEngine


def batch_backtest_stocks(
    stock_list: List[str],
    strategy,
    strategy_params: Dict[str, Any],
    initial_cash: float = 100000.0
) -> pd.DataFrame:
    """
    对多只股票进行批量回测

    Args:
        stock_list: 股票代码列表
        strategy: 策略类
        strategy_params: 策略参数
        initial_cash: 初始资金

    Returns:
        包含所有股票回测结果的DataFrame
    """
    results_list = []
    total_stocks = len(stock_list)

    print(f"\n开始批量回测 {total_stocks} 只股票...")
    print(f"策略参数: {strategy_params}")
    print("=" * 70)

    for i, stock_code in enumerate(stock_list, 1):
        data_file = project_root / 'data' / f'{stock_code}.csv'

        # 检查文件是否存在
        if not data_file.exists():
            print(f"[{i}/{total_stocks}] {stock_code} - 数据文件不存在，跳过")
            continue

        try:
            # 加载数据
            loader = DataLoader(
                file_path=data_file,
                date_column='date',
                start_date='2023-01-01',
                end_date='2023-12-31'
            )
            data = loader.load()

            # 创建策略实例
            strategy_instance = strategy(params=strategy_params)

            # 创建回测引擎
            engine = BacktestEngine(
                strategy=strategy_instance,
                initial_cash=initial_cash,
                commission_rate=0.0003,
                slippage_rate=0.0001
            )

            # 运行回测
            results = engine.run(data)

            # 提取关键指标
            result_summary = {
                '股票代码': stock_code,
                '初始资金': results['initial_cash'],
                '最终资金': results['final_value'],
                '总收益率': results['total_return'],
                '年化收益率': results['annual_return'],
                '最大回撤': results['max_drawdown'],
                '夏普比率': results['sharpe_ratio'],
                '胜率': results['win_rate'],
                '交易次数': results['total_trades'],
                '盈利次数': results['winning_trades'],
                '亏损次数': results['losing_trades'],
                '盈亏比': results['profit_loss_ratio'],
                '波动率': results['volatility']
            }

            results_list.append(result_summary)

            # 显示进度
            print(f"[{i}/{total_stocks}] {stock_code} - "
                  f"收益率: {results['total_return']*100:6.2f}%, "
                  f"夏普: {results['sharpe_ratio']:5.2f}, "
                  f"回撤: {results['max_drawdown']*100:5.2f}%")

        except Exception as e:
            print(f"[{i}/{total_stocks}] {stock_code} - 回测失败: {str(e)}")
            continue

    # 创建结果DataFrame
    results_df = pd.DataFrame(results_list)

    return results_df


def analyze_batch_results(results_df: pd.DataFrame):
    """
    分析批量回测结果

    Args:
        results_df: 批量回测结果DataFrame
    """
    print("\n" + "=" * 70)
    print("批量回测结果分析")
    print("=" * 70)

    if len(results_df) == 0:
        print("没有有效的回测结果")
        return

    # 基本统计
    print("\n【整体统计】")
    print(f"回测股票数量: {len(results_df)}")
    print(f"盈利股票数: {(results_df['总收益率'] > 0).sum()}")
    print(f"亏损股票数: {(results_df['总收益率'] <= 0).sum()}")
    print(f"盈利比例: {(results_df['总收益率'] > 0).sum() / len(results_df) * 100:.1f}%")

    # 平均表现
    print("\n【平均表现】")
    print(f"平均收益率: {results_df['总收益率'].mean()*100:.2f}%")
    print(f"收益率中位数: {results_df['总收益率'].median()*100:.2f}%")
    print(f"平均夏普比率: {results_df['夏普比率'].mean():.2f}")
    print(f"平均最大回撤: {results_df['最大回撤'].mean()*100:.2f}%")
    print(f"平均胜率: {results_df['胜率'].mean()*100:.2f}%")

    # 最佳表现
    print("\n【最佳表现 Top 5】")
    print("(按总收益率排序)")
    best_performance = results_df.nlargest(5, '总收益率')
    for idx, row in best_performance.iterrows():
        print(f"  {row['股票代码']} - "
              f"收益率: {row['总收益率']*100:6.2f}%, "
              f"夏普: {row['夏普比率']:5.2f}, "
              f"回撤: {row['最大回撤']*100:5.2f}%")

    # 最差表现
    print("\n【最差表现 Bottom 5】")
    print("(按总收益率排序)")
    worst_performance = results_df.nsmallest(5, '总收益率')
    for idx, row in worst_performance.iterrows():
        print(f"  {row['股票代码']} - "
              f"收益率: {row['总收益率']*100:6.2f}%, "
              f"夏普: {row['夏普比率']:5.2f}, "
              f"回撤: {row['最大回撤']*100:5.2f}%")

    # 风险收益分析
    print("\n【风险收益分析 Top 5】")
    print("(按夏普比率排序)")
    best_sharpe = results_df.nlargest(5, '夏普比率')
    for idx, row in best_sharpe.iterrows():
        print(f"  {row['股票代码']} - "
              f"夏普: {row['夏普比率']:5.2f}, "
              f"收益率: {row['总收益率']*100:6.2f}%, "
              f"回撤: {row['最大回撤']*100:5.2f}%")

    # 稳定性分析（低回撤）
    print("\n【最稳定表现 Top 5】")
    print("(按最大回撤排序，回撤越小越好)")
    lowest_drawdown = results_df.nsmallest(5, '最大回撤')
    for idx, row in lowest_drawdown.iterrows():
        print(f"  {row['股票代码']} - "
              f"回撤: {row['最大回撤']*100:5.2f}%, "
              f"收益率: {row['总收益率']*100:6.2f}%, "
              f"夏普: {row['夏普比率']:5.2f}")


def generate_batch_report(results_df: pd.DataFrame, strategy_name: str):
    """
    生成批量回测报告

    Args:
        results_df: 批量回测结果DataFrame
        strategy_name: 策略名称
    """
    results_dir = project_root / 'results'
    results_dir.mkdir(exist_ok=True)

    # 保存完整结果
    report_file = results_dir / f'batch_backtest_{strategy_name}_results.csv'
    results_df.to_csv(report_file, index=False, encoding='utf-8-sig')
    print(f"\n✓ 完整结果已保存到: {report_file}")

    # 生成汇总报告
    summary_file = results_dir / f'batch_backtest_{strategy_name}_summary.txt'

    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write("=" * 70 + "\n")
        f.write(f"批量回测汇总报告 - {strategy_name}\n")
        f.write("=" * 70 + "\n\n")

        f.write(f"回测时间: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"回测股票数: {len(results_df)}\n\n")

        f.write("【整体统计】\n")
        f.write(f"盈利股票数: {(results_df['总收益率'] > 0).sum()}\n")
        f.write(f"亏损股票数: {(results_df['总收益率'] <= 0).sum()}\n")
        f.write(f"盈利比例: {(results_df['总收益率'] > 0).sum() / len(results_df) * 100:.1f}%\n\n")

        f.write("【平均表现】\n")
        f.write(f"平均收益率: {results_df['总收益率'].mean()*100:.2f}%\n")
        f.write(f"收益率中位数: {results_df['总收益率'].median()*100:.2f}%\n")
        f.write(f"收益率标准差: {results_df['总收益率'].std()*100:.2f}%\n")
        f.write(f"平均夏普比率: {results_df['夏普比率'].mean():.2f}\n")
        f.write(f"平均最大回撤: {results_df['最大回撤'].mean()*100:.2f}%\n\n")

        f.write("【最佳表现 Top 10】\n")
        best = results_df.nlargest(10, '总收益率')
        for idx, row in best.iterrows():
            f.write(f"{row['股票代码']} - "
                   f"收益率: {row['总收益率']*100:6.2f}%, "
                   f"夏普: {row['夏普比率']:5.2f}, "
                   f"回撤: {row['最大回撤']*100:5.2f}%\n")

    print(f"✓ 汇总报告已保存到: {summary_file}")


def example_1_single_strategy_batch():
    """
    示例1：单一策略批量回测
    使用MA策略对多只股票进行回测
    """
    print("\n" + "=" * 70)
    print("示例1：单一策略批量回测（MA策略）")
    print("=" * 70)

    # 定义股票列表
    # 注意：这里使用示例股票代码，请根据实际数据文件调整
    stock_list = ['000001']  # 可以添加更多股票代码

    # 策略参数
    strategy_params = {
        'short_window': 5,
        'long_window': 20,
        'ma_type': 'sma'
    }

    # 运行批量回测
    results = batch_backtest_stocks(
        stock_list=stock_list,
        strategy=MAStrategy,
        strategy_params=strategy_params,
        initial_cash=100000.0
    )

    # 分析结果
    if len(results) > 0:
        analyze_batch_results(results)

        # 生成报告
        generate_batch_report(results, 'MA_5_20')

        return results
    else:
        print("\n没有获得有效的回测结果")
        return None


def example_2_multi_strategy_comparison():
    """
    示例2：多策略对比
    对同一批股票使用不同策略进行回测对比
    """
    print("\n" + "=" * 70)
    print("示例2：多策略对比")
    print("=" * 70)

    # 定义股票列表
    stock_list = ['000001']

    # 定义多个策略
    strategies = [
        {
            'name': 'MA_5_20',
            'strategy': MAStrategy,
            'params': {'short_window': 5, 'long_window': 20, 'ma_type': 'sma'}
        },
        {
            'name': 'MA_10_30',
            'strategy': MAStrategy,
            'params': {'short_window': 10, 'long_window': 30, 'ma_type': 'sma'}
        },
        {
            'name': 'MA_EMA_12_26',
            'strategy': MAStrategy,
            'params': {'short_window': 12, 'long_window': 26, 'ma_type': 'ema'}
        }
    ]

    all_results = {}

    for config in strategies:
        print(f"\n{'='*60}")
        print(f"测试策略: {config['name']}")
        print(f"{'='*60}")

        results = batch_backtest_stocks(
            stock_list=stock_list,
            strategy=config['strategy'],
            strategy_params=config['params'],
            initial_cash=100000.0
        )

        if len(results) > 0:
            all_results[config['name']] = results

    # 对比分析
    if all_results:
        print("\n" + "=" * 70)
        print("策略对比分析")
        print("=" * 70)

        comparison_data = []
        for strategy_name, results in all_results.items():
            comparison_data.append({
                '策略': strategy_name,
                '平均收益率': f"{results['总收益率'].mean()*100:.2f}%",
                '平均夏普比率': f"{results['夏普比率'].mean():.2f}",
                '平均最大回撤': f"{results['最大回撤'].mean()*100:.2f}%",
                '盈利比例': f"{(results['总收益率'] > 0).sum() / len(results) * 100:.1f}%"
            })

        comparison_df = pd.DataFrame(comparison_data)
        print(comparison_df.to_string(index=False))

        return all_results

    return None


def example_3_screening_stocks():
    """
    示例3：股票筛选
    根据回测结果筛选优质股票
    """
    print("\n" + "=" * 70)
    print("示例3：股票筛选")
    print("=" * 70)

    # 定义股票列表
    stock_list = ['000001']

    # 运行批量回测
    results = batch_backtest_stocks(
        stock_list=stock_list,
        strategy=MAStrategy,
        strategy_params={'short_window': 5, 'long_window': 20, 'ma_type': 'sma'},
        initial_cash=100000.0
    )

    if len(results) == 0:
        print("\n没有获得有效的回测结果")
        return None

    # 定义筛选条件
    print("\n【筛选条件】")
    print("1. 总收益率 > 0")
    print("2. 夏普比率 > 1.0")
    print("3. 最大回撤 < 20%")
    print("4. 交易次数 > 5")

    # 应用筛选条件
    screened = results[
        (results['总收益率'] > 0) &
        (results['夏普比率'] > 1.0) &
        (results['最大回撤'] < 0.20) &
        (results['交易次数'] > 5)
    ].copy()

    # 按综合得分排序（收益率 * 夏普比率）
    screened['综合得分'] = screened['总收益率'] * screened['夏普比率']
    screened = screened.sort_values('综合得分', ascending=False)

    print(f"\n筛选结果: {len(screened)} 只股票符合条件")

    if len(screened) > 0:
        print("\n【筛选后的股票列表（按综合得分排序）】")
        for idx, row in screened.iterrows():
            print(f"  {row['股票代码']} - "
                  f"收益率: {row['总收益率']*100:6.2f}%, "
                  f"夏普: {row['夏普比率']:5.2f}, "
                  f"回撤: {row['最大回撤']*100:5.2f}%, "
                  f"得分: {row['综合得分']:6.2f}")

        # 保存筛选结果
        results_dir = project_root / 'results'
        results_dir.mkdir(exist_ok=True)
        screened_file = results_dir / 'screened_stocks.csv'
        screened.to_csv(screened_file, index=False, encoding='utf-8-sig')
        print(f"\n✓ 筛选结果已保存到: {screened_file}")

        return screened
    else:
        print("\n没有股票符合所有筛选条件")
        return None


def main():
    """
    主函数
    """
    print("=" * 70)
    print("批量回测示例")
    print("=" * 70)
    print()
    print("本示例将展示：")
    print("1. 单一策略批量回测")
    print("2. 多策略对比")
    print("3. 股票筛选")
    print()
    print("注意：请确保data目录下有相应的股票数据文件")
    print()

    # 运行示例
    try:
        # 示例1：单一策略批量回测
        print("\n" + "▶" * 35)
        example_1_single_strategy_batch()

        # 示例2：多策略对比
        print("\n" + "▶" * 35)
        example_2_multi_strategy_comparison()

        # 示例3：股票筛选
        print("\n" + "▶" * 35)
        example_3_screening_stocks()

    except KeyboardInterrupt:
        print("\n\n批量回测被用户中断")
    except Exception as e:
        print(f"\n\n批量回测过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()

    print("\n" + "=" * 70)
    print("批量回测示例完成！")
    print("=" * 70)
    print("\n关键要点:")
    print("1. 批量回测可以快速评估策略在多只股票上的表现")
    print("2. 不同股票对同一策略的反应可能差异很大")
    print("3. 通过筛选条件可以找到最适合该策略的股票")
    print("4. 多策略对比有助于选择最优策略")
    print("\n建议:")
    print("- 在批量回测中使用统一的参数和日期范围")
    print("- 关注策略的整体平均表现而非单一股票")
    print("- 结合基本面分析选择股票池")
    print("- 定期重新评估策略在股票池上的表现")


if __name__ == '__main__':
    main()
