"""
参数优化示例

这个示例展示了如何使用Optimizer进行策略参数优化：
1. 定义参数搜索空间（网格搜索）
2. 配置优化器和优化目标
3. 运行参数优化
4. 分析优化结果
5. 选择最佳参数组合
6. 验证最佳参数

运行方式：
    python optimization_example.py
"""

import sys
from pathlib import Path
import pandas as pd

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.data.loader import DataLoader
from stock_trading_system.strategies.ma_strategy import MAStrategy
from stock_trading_system.analysis.optimizer import Optimizer
from stock_trading_system.core.engine import BacktestEngine


def example_1_basic_grid_search():
    """
    示例1：基础网格搜索
    演示如何进行简单的参数网格搜索
    """
    print("\n" + "=" * 70)
    print("示例1：基础网格搜索")
    print("=" * 70)

    # 加载数据
    data_file = project_root / 'data' / '000001.csv'
    print(f"\n数据文件: {data_file}")

    # 创建优化器
    optimizer = Optimizer(
        strategy_class=MAStrategy,
        data_file=str(data_file),
        optimization_target='sharpe_ratio',  # 以夏普比率作为优化目标
        initial_cash=100000.0,
        commission_rate=0.0003,
        slippage_rate=0.0001
    )

    # 定义参数搜索网格
    param_grid = {
        'short_window': [5, 10, 15],
        'long_window': [20, 30, 40],
        'ma_type': ['sma']
    }

    print("\n参数搜索空间:")
    print(f"  短期窗口: {param_grid['short_window']}")
    print(f"  长期窗口: {param_grid['long_window']}")
    print(f"  均线类型: {param_grid['ma_type']}")
    print(f"  总组合数: {len(param_grid['short_window']) * len(param_grid['long_window'])}")

    # 运行网格搜索
    print("\n开始优化...")
    results = optimizer.grid_search(param_grid)

    # 显示结果
    print("\n优化结果（按夏普比率排序，Top 5）:")
    print("=" * 70)
    print(results.head(5).to_string(index=False))

    # 获取最佳参数
    best_params = optimizer.get_best_params(results)
    print("\n最佳参数组合:")
    print(f"  {best_params}")

    # 验证最佳参数
    print("\n使用最佳参数进行验证...")
    loader = DataLoader(file_path=data_file, date_column='date')
    data = loader.load()

    best_strategy = MAStrategy(params=best_params)
    engine = BacktestEngine(
        strategy=best_strategy,
        initial_cash=100000.0,
        commission_rate=0.0003
    )
    validation_results = engine.run(data)

    print("\n验证结果:")
    print(f"  总收益率: {validation_results['total_return']*100:.2f}%")
    print(f"  夏普比率: {validation_results['sharpe_ratio']:.2f}")
    print(f"  最大回撤: {validation_results['max_drawdown']*100:.2f}%")

    return results, best_params


def example_2_multi_objective_optimization():
    """
    示例2：多目标优化
    演示如何针对不同目标进行优化
    """
    print("\n" + "=" * 70)
    print("示例2：多目标优化对比")
    print("=" * 70)

    # 加载数据
    data_file = project_root / 'data' / '000001.csv'

    # 定义相同的参数网格
    param_grid = {
        'short_window': [5, 10, 15, 20],
        'long_window': [20, 30, 40, 50],
        'ma_type': ['sma', 'ema']
    }

    # 不同的优化目标
    targets = ['sharpe_ratio', 'total_return', 'max_drawdown']
    all_results = {}

    for target in targets:
        print(f"\n{'='*60}")
        print(f"优化目标: {target}")
        print(f"{'='*60}")

        optimizer = Optimizer(
            strategy_class=MAStrategy,
            data_file=str(data_file),
            optimization_target=target,
            initial_cash=100000.0,
            commission_rate=0.0003
        )

        results = optimizer.grid_search(param_grid)
        all_results[target] = results

        best_params = optimizer.get_best_params(results)
        best_score = results.iloc[0][target] if len(results) > 0 else 'N/A'

        print(f"\n最佳参数: {best_params}")
        print(f"最佳 {target}: {best_score}")

    # 对比不同目标的结果
    print("\n" + "=" * 70)
    print("不同优化目标的最佳参数对比")
    print("=" * 70)

    comparison_data = []
    for target, results in all_results.items():
        if len(results) > 0:
            best_row = results.iloc[0]
            comparison_data.append({
                '优化目标': target,
                '短期窗口': best_row['short_window'],
                '长期窗口': best_row['long_window'],
                '均线类型': best_row['ma_type'],
                '夏普比率': best_row['sharpe_ratio'],
                '总收益率': best_row['total_return'],
                '最大回撤': best_row['max_drawdown']
            })

    comparison_df = pd.DataFrame(comparison_data)
    print(comparison_df.to_string(index=False))

    return all_results


def example_3_fine_tuning():
    """
    示例3：精细调优
    在粗粒度搜索的基础上进行精细调优
    """
    print("\n" + "=" * 70)
    print("示例3：参数精细调优")
    print("=" * 70)

    data_file = project_root / 'data' / '000001.csv'

    # 第一步：粗粒度搜索
    print("\n第一步：粗粒度搜索...")
    coarse_grid = {
        'short_window': [5, 10, 15, 20, 25],
        'long_window': [20, 30, 40, 50, 60],
        'ma_type': ['sma']
    }

    optimizer = Optimizer(
        strategy_class=MAStrategy,
        data_file=str(data_file),
        optimization_target='sharpe_ratio',
        initial_cash=100000.0
    )

    coarse_results = optimizer.grid_search(coarse_grid)
    best_coarse = optimizer.get_best_params(coarse_results)

    print(f"粗粒度搜索最佳参数: {best_coarse}")
    print(f"夏普比率: {coarse_results.iloc[0]['sharpe_ratio']:.2f}")

    # 第二步：在最佳参数附近进行精细搜索
    print("\n第二步：精细搜索...")

    # 在最佳参数周围生成更密集的网格
    short_center = best_coarse['short_window']
    long_center = best_coarse['long_window']

    fine_grid = {
        'short_window': range(
            max(3, short_center - 3),
            min(30, short_center + 4)
        ),
        'long_window': range(
            max(10, long_center - 5),
            min(80, long_center + 6)
        ),
        'ma_type': ['sma', 'ema']  # 同时测试不同的均线类型
    }

    print(f"精细搜索范围:")
    print(f"  短期窗口: {list(fine_grid['short_window'])}")
    print(f"  长期窗口: {list(fine_grid['long_window'])}")

    fine_results = optimizer.grid_search(fine_grid)
    best_fine = optimizer.get_best_params(fine_results)

    print(f"\n精细搜索最佳参数: {best_fine}")
    print(f"夏普比率: {fine_results.iloc[0]['sharpe_ratio']:.2f}")

    # 对比改进
    improvement = (
        fine_results.iloc[0]['sharpe_ratio'] -
        coarse_results.iloc[0]['sharpe_ratio']
    )

    print(f"\n性能提升: {improvement:.2f} ({improvement/coarse_results.iloc[0]['sharpe_ratio']*100:.1f}%)")

    return fine_results, best_fine


def example_4_comprehensive_optimization():
    """
    示例4：综合优化分析
    进行全面的参数优化和结果分析
    """
    print("\n" + "=" * 70)
    print("示例4：综合优化分析")
    print("=" * 70)

    data_file = project_root / 'data' / '000001.csv'

    # 定义更大的搜索空间
    param_grid = {
        'short_window': [5, 8, 10, 12, 15, 18, 20],
        'long_window': [20, 25, 30, 35, 40, 45, 50, 60],
        'ma_type': ['sma', 'ema']
    }

    print(f"\n参数组合总数: {len(param_grid['short_window']) * len(param_grid['long_window']) * len(param_grid['ma_type'])}")

    # 创建优化器
    optimizer = Optimizer(
        strategy_class=MAStrategy,
        data_file=str(data_file),
        optimization_target='sharpe_ratio',
        initial_cash=100000.0,
        commission_rate=0.0003
    )

    # 运行优化
    print("\n开始优化（可能需要一些时间）...")
    results = optimizer.grid_search(param_grid)

    # 保存完整结果
    results_dir = project_root / 'results'
    results_dir.mkdir(exist_ok=True)
    results_file = results_dir / 'optimization_full_results.csv'
    results.to_csv(results_file, index=False, encoding='utf-8-sig')
    print(f"\n✓ 完整优化结果已保存到: {results_file}")

    # 统计分析
    print("\n" + "=" * 70)
    print("优化结果统计分析")
    print("=" * 70)

    print("\n各指标的分布:")
    print(f"夏普比率:")
    print(f"  最大值: {results['sharpe_ratio'].max():.2f}")
    print(f"  平均值: {results['sharpe_ratio'].mean():.2f}")
    print(f"  中位数: {results['sharpe_ratio'].median():.2f}")

    print(f"\n总收益率:")
    print(f"  最大值: {results['total_return'].max()*100:.2f}%")
    print(f"  平均值: {results['total_return'].mean()*100:.2f}%")

    print(f"\n最大回撤:")
    print(f"  最小值: {results['max_drawdown'].min()*100:.2f}%")
    print(f"  平均值: {results['max_drawdown'].mean()*100:.2f}%")

    # Top 10 参数组合
    print("\n" + "=" * 70)
    print("Top 10 最佳参数组合（按夏普比率）")
    print("=" * 70)
    print(results.head(10).to_string(index=False))

    # 参数敏感性分析
    print("\n" + "=" * 70)
    print("参数敏感性分析")
    print("=" * 70)

    # 按短期窗口分组
    print("\n按短期窗口分组的平均表现:")
    short_group = results.groupby('short_window').agg({
        'sharpe_ratio': 'mean',
        'total_return': 'mean',
        'max_drawdown': 'mean',
        'total_trades': 'mean'
    }).round(2)
    print(short_group)

    # 按均线类型分组
    print("\n按均线类型分组的平均表现:")
    ma_type_group = results.groupby('ma_type').agg({
        'sharpe_ratio': 'mean',
        'total_return': 'mean',
        'max_drawdown': 'mean',
        'total_trades': 'mean'
    }).round(2)
    print(ma_type_group)

    return results


def main():
    """
    主函数 - 运行所有优化示例
    """
    print("=" * 70)
    print("参数优化示例集")
    print("=" * 70)
    print()
    print("本示例将展示：")
    print("1. 基础网格搜索")
    print("2. 多目标优化对比")
    print("3. 参数精细调优")
    print("4. 综合优化分析")
    print()
    print("注意：某些示例可能需要较长时间运行")
    print()

    # 运行示例
    try:
        # 示例1：基础网格搜索
        print("\n" + "▶" * 35)
        example_1_basic_grid_search()

        # 示例2：多目标优化
        print("\n" + "▶" * 35)
        example_2_multi_objective_optimization()

        # 示例3：精细调优
        print("\n" + "▶" * 35)
        example_3_fine_tuning()

        # 示例4：综合优化（可选，耗时较长）
        print("\n" + "▶" * 35)
        response = input("\n是否运行综合优化分析？这可能需要几分钟时间。(y/n): ")
        if response.lower() == 'y':
            example_4_comprehensive_optimization()
        else:
            print("\n跳过综合优化分析。")

    except KeyboardInterrupt:
        print("\n\n优化被用户中断")
    except Exception as e:
        print(f"\n\n优化过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()

    print("\n" + "=" * 70)
    print("优化示例完成！")
    print("=" * 70)
    print("\n关键要点:")
    print("1. 网格搜索是找到最优参数的有效方法")
    print("2. 不同的优化目标会产生不同的最优参数")
    print("3. 分阶段优化（粗搜索+细搜索）可以提高效率")
    print("4. 参数优化需要平衡收益和风险")
    print("\n建议:")
    print("- 在实盘使用前，务必进行充分的参数优化")
    print("- 定期重新优化参数以适应市场变化")
    print("- 考虑使用交叉验证验证参数的稳定性")


if __name__ == '__main__':
    main()
