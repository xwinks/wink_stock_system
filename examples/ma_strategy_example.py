"""
移动平均线策略详细示例

这个示例展示了如何使用移动平均线（MA）策略进行深入分析：
1. 测试不同的均线参数组合（短期和长期窗口）
2. 比较SMA（简单移动平均）和EMA（指数移动平均）的效果
3. 对比不同参数组合的回测结果
4. 可视化结果（如果安装了matplotlib）
5. 找出最佳参数组合

运行方式：
    python ma_strategy_example.py
"""

import sys
from pathlib import Path
from typing import List, Dict, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.data.loader import DataLoader
from stock_trading_system.strategies.ma_strategy import MAStrategy
from stock_trading_system.core.engine import BacktestEngine
import pandas as pd


def run_single_backtest(
    data: pd.DataFrame,
    short_window: int,
    long_window: int,
    ma_type: str = 'sma',
    initial_cash: float = 100000.0
) -> Dict[str, Any]:
    """
    运行单次回测

    Args:
        data: 股票数据
        short_window: 短期均线窗口
        long_window: 长期均线窗口
        ma_type: 均线类型 ('sma' 或 'ema')
        initial_cash: 初始资金

    Returns:
        回测结果字典
    """
    # 创建策略
    strategy = MAStrategy(params={
        'short_window': short_window,
        'long_window': long_window,
        'ma_type': ma_type
    })

    # 创建回测引擎
    engine = BacktestEngine(
        strategy=strategy,
        initial_cash=initial_cash,
        commission_rate=0.0003,
        slippage_rate=0.0001
    )

    # 运行回测
    results = engine.run(data)

    # 添加参数信息到结果中
    results['short_window'] = short_window
    results['long_window'] = long_window
    results['ma_type'] = ma_type

    return results


def compare_parameter_combinations(data: pd.DataFrame) -> pd.DataFrame:
    """
    比较不同的参数组合

    Args:
        data: 股票数据

    Returns:
        包含所有参数组合结果的DataFrame
    """
    print("\n" + "=" * 70)
    print("参数组合对比分析")
    print("=" * 70)

    # 定义参数组合
    parameter_combinations = [
        # (短期窗口, 长期窗口, 均线类型)
        (5, 10, 'sma'),
        (5, 20, 'sma'),
        (5, 30, 'sma'),
        (10, 20, 'sma'),
        (10, 30, 'sma'),
        (10, 40, 'sma'),
        (20, 40, 'sma'),
        (20, 60, 'sma'),
        (5, 20, 'ema'),
        (10, 30, 'ema'),
        (12, 26, 'ema'),
    ]

    results_list = []
    total_tests = len(parameter_combinations)

    for i, (short, long, ma_type) in enumerate(parameter_combinations, 1):
        print(f"\n测试 {i}/{total_tests}: MA({short}, {long}, {ma_type.upper()})")

        try:
            result = run_single_backtest(data, short, long, ma_type)

            # 提取关键指标
            results_list.append({
                '短期窗口': short,
                '长期窗口': long,
                '均线类型': ma_type.upper(),
                '总收益率': f"{result['total_return']*100:.2f}%",
                '年化收益率': f"{result['annual_return']*100:.2f}%",
                '最大回撤': f"{result['max_drawdown']*100:.2f}%",
                '夏普比率': f"{result['sharpe_ratio']:.2f}",
                '胜率': f"{result['win_rate']*100:.2f}%",
                '交易次数': result['total_trades'],
                '最终资金': f"¥{result['final_value']:,.2f}"
            })

            print(f"  ✓ 总收益率: {result['total_return']*100:.2f}%, "
                  f"夏普比率: {result['sharpe_ratio']:.2f}")

        except Exception as e:
            print(f"  ✗ 测试失败: {str(e)}")
            continue

    # 创建结果DataFrame
    results_df = pd.DataFrame(results_list)

    return results_df


def display_best_parameters(results_df: pd.DataFrame):
    """
    显示最佳参数组合

    Args:
        results_df: 参数对比结果DataFrame
    """
    print("\n" + "=" * 70)
    print("最佳参数组合分析")
    print("=" * 70)

    # 转换为数值类型进行排序
    def extract_value(s):
        if isinstance(s, str):
            return float(s.rstrip('%').replace('¥', '').replace(',', ''))
        return float(s)

    # 按不同指标排序
    print("\n【按总收益率排序（Top 5）】")
    top_return = results_df.copy()
    top_return['_sort_value'] = top_return['总收益率'].apply(extract_value)
    top_return = top_return.sort_values('_sort_value', ascending=False).head(5)
    print(top_return.drop('_sort_value', axis=1).to_string(index=False))

    print("\n【按夏普比率排序（Top 5）】")
    top_sharpe = results_df.copy()
    top_sharpe['_sort_value'] = top_sharpe['夏普比率'].apply(extract_value)
    top_sharpe = top_sharpe.sort_values('_sort_value', ascending=False).head(5)
    print(top_sharpe.drop('_sort_value', axis=1).to_string(index=False))

    print("\n【按最大回撤排序（最小回撤 Top 5）】")
    min_drawdown = results_df.copy()
    min_drawdown['_sort_value'] = min_drawdown['最大回撤'].apply(extract_value)
    min_drawdown = min_drawdown.sort_values('_sort_value', ascending=True).head(5)
    print(min_drawdown.drop('_sort_value', axis=1).to_string(index=False))


def visualize_results(data: pd.DataFrame, results_list: List[Dict]):
    """
    可视化回测结果（需要matplotlib）

    Args:
        data: 股票数据
        results_list: 回测结果列表
    """
    try:
        import matplotlib.pyplot as plt
        from matplotlib.font_manager import FontProperties

        # 设置中文字体
        plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False

        print("\n正在生成可视化图表...")

        # 创建图表
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        fig.suptitle('移动平均线策略参数对比', fontsize=16, fontweight='bold')

        # 1. 收益率对比
        ax1 = axes[0, 0]
        short_windows = [r['short_window'] for r in results_list]
        total_returns = [r['total_return'] * 100 for r in results_list]
        ax1.bar(range(len(results_list)), total_returns, color='steelblue', alpha=0.7)
        ax1.set_xlabel('参数组合')
        ax1.set_ylabel('总收益率 (%)')
        ax1.set_title('不同参数的收益率对比')
        ax1.set_xticks(range(len(results_list)))
        ax1.set_xticklabels([f"MA({r['short_window']},{r['long_window']})"
                            for r in results_list], rotation=45, ha='right')
        ax1.grid(True, alpha=0.3)

        # 2. 夏普比率对比
        ax2 = axes[0, 1]
        sharpe_ratios = [r['sharpe_ratio'] for r in results_list]
        ax2.plot(range(len(results_list)), sharpe_ratios,
                marker='o', linestyle='-', linewidth=2, markersize=8, color='darkorange')
        ax2.set_xlabel('参数组合')
        ax2.set_ylabel('夏普比率')
        ax2.set_title('不同参数的夏普比率对比')
        ax2.set_xticks(range(len(results_list)))
        ax2.set_xticklabels([f"MA({r['short_window']},{r['long_window']})"
                            for r in results_list], rotation=45, ha='right')
        ax2.grid(True, alpha=0.3)

        # 3. 最大回撤对比
        ax3 = axes[1, 0]
        max_drawdowns = [r['max_drawdown'] * 100 for r in results_list]
        colors = ['red' if d > 20 else 'orange' if d > 10 else 'green'
                 for d in max_drawdowns]
        ax3.barh(range(len(results_list)), max_drawdowns, color=colors, alpha=0.7)
        ax3.set_xlabel('最大回撤 (%)')
        ax3.set_ylabel('参数组合')
        ax3.set_title('不同参数的最大回撤对比')
        ax3.set_yticks(range(len(results_list)))
        ax3.set_yticklabels([f"MA({r['short_window']},{r['long_window']})"
                            for r in results_list])
        ax3.grid(True, alpha=0.3, axis='x')

        # 4. 胜率对比
        ax4 = axes[1, 1]
        win_rates = [r['win_rate'] * 100 for r in results_list]
        ax4.scatter(range(len(results_list)), win_rates,
                   s=200, c=win_rates, cmap='RdYlGn', alpha=0.7,
                   edgecolors='black', linewidths=1)
        ax4.set_xlabel('参数组合')
        ax4.set_ylabel('胜率 (%)')
        ax4.set_title('不同参数的胜率对比')
        ax4.set_xticks(range(len(results_list)))
        ax4.set_xticklabels([f"MA({r['short_window']},{r['long_window']})"
                            for r in results_list], rotation=45, ha='right')
        ax4.grid(True, alpha=0.3)
        ax4.axhline(y=50, color='gray', linestyle='--', linewidth=1, label='50%基准')
        ax4.legend()

        plt.tight_layout()

        # 保存图表
        results_dir = project_root / 'results'
        results_dir.mkdir(exist_ok=True)
        chart_file = results_dir / 'ma_strategy_comparison.png'
        plt.savefig(chart_file, dpi=300, bbox_inches='tight')
        print(f"✓ 图表已保存到: {chart_file}")

        plt.close()

    except ImportError:
        print("\n注意：未安装matplotlib，跳过可视化")
        print("如需生成图表，请安装：pip install matplotlib")


def main():
    """
    主函数
    """
    print("=" * 70)
    print("移动平均线策略 - 详细示例")
    print("=" * 70)
    print()
    print("本示例将：")
    print("1. 加载股票数据")
    print("2. 测试多种均线参数组合")
    print("3. 对比不同参数的回测表现")
    print("4. 生成可视化结果（如果matplotlib可用）")
    print()

    # ==================== 步骤1：加载数据 ====================
    print("步骤1: 加载股票数据...")
    data_file = project_root / 'data' / '000001.csv'

    loader = DataLoader(
        file_path=data_file,
        date_column='date',
        start_date='2023-01-01',
        end_date='2023-12-31'
    )

    data = loader.load()
    print(f"✓ 数据加载成功: {len(data)} 行")
    print(f"  日期范围: {data.index[0].date()} 到 {data.index[-1].date()}")

    # ==================== 步骤2：测试经典参数组合 ====================
    print("\n步骤2: 测试经典参数组合...")

    classic_params = [
        (5, 20, 'sma', '经典双均线(5,20)'),
        (10, 30, 'sma', '双均线(10,30)'),
        (12, 26, 'ema', 'MACD参数组合'),
    ]

    print("\n【经典参数组合详细分析】")
    detailed_results = []

    for short, long, ma_type, description in classic_params:
        print(f"\n{'='*60}")
        print(f"测试: {description} - MA({short}, {long}, {ma_type.upper()})")
        print(f"{'='*60}")

        result = run_single_backtest(data, short, long, ma_type)

        # 显示详细结果
        print(f"\n回测结果:")
        print(f"  初始资金:     ¥{result['initial_cash']:,.2f}")
        print(f"  最终资金:     ¥{result['final_value']:,.2f}")
        print(f"  总收益率:     {result['total_return']*100:.2f}%")
        print(f"  年化收益率:   {result['annual_return']*100:.2f}%")
        print(f"  最大回撤:     {result['max_drawdown']*100:.2f}%")
        print(f"  夏普比率:     {result['sharpe_ratio']:.2f}")
        print(f"  胜率:         {result['win_rate']*100:.2f}%")
        print(f"  交易次数:     {result['total_trades']}")
        print(f"  盈亏比:       {result['profit_loss_ratio']:.2f}")

        detailed_results.append(result)

    # ==================== 步骤3：参数组合对比 ====================
    print("\n步骤3: 运行参数组合对比...")
    comparison_results = compare_parameter_combinations(data)

    # 显示完整对比表
    print("\n" + "=" * 70)
    print("完整参数对比表")
    print("=" * 70)
    print(comparison_results.to_string(index=False))

    # ==================== 步骤4：显示最佳参数 ====================
    display_best_parameters(comparison_results)

    # ==================== 步骤5：可视化 ====================
    print("\n步骤5: 生成可视化...")
    visualize_results(data, detailed_results)

    # ==================== 步骤6：保存结果 ====================
    print("\n步骤6: 保存结果...")
    results_dir = project_root / 'results'
    results_dir.mkdir(exist_ok=True)

    # 保存参数对比表
    comparison_file = results_dir / 'ma_strategy_comparison.csv'
    comparison_results.to_csv(comparison_file, index=False, encoding='utf-8-sig')
    print(f"✓ 参数对比表已保存到: {comparison_file}")

    print("\n" + "=" * 70)
    print("示例运行完成！")
    print("=" * 70)
    print("\n关键发现:")
    print("1. 不同参数组合对策略表现有显著影响")
    print("2. 短期均线窗口对交易频率影响较大")
    print("3. 长期均线窗口影响趋势判断的稳定性")
    print("4. EMA比SMA对价格变化更敏感")
    print("\n建议:")
    print("- 根据交易风格选择参数：短线交易用小窗口，长线投资用大窗口")
    print("- 关注夏普比率和最大回撤的平衡")
    print("- 在实盘前进行充分的参数优化和回测验证")


if __name__ == '__main__':
    main()
