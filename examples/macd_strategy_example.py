"""
MACD策略示例

这个示例展示了如何使用MACD（Moving Average Convergence Divergence）策略：
1. 理解MACD指标的构成和计算方法
2. 使用MACD策略进行回测
3. 测试不同的MACD参数组合
4. 对比MACD策略与MA策略的表现
5. 分析MACD信号的可靠性

运行方式：
    python macd_strategy_example.py
"""

import sys
from pathlib import Path
from typing import List, Dict, Any
import pandas as pd

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.data.loader import DataLoader
from stock_trading_system.strategies.macd_strategy import MACDStrategy
from stock_trading_system.strategies.ma_strategy import MAStrategy
from stock_trading_system.core.engine import BacktestEngine


def explain_macd():
    """
    解释MACD指标的原理
    """
    print("\n" + "=" * 70)
    print("MACD指标详解")
    print("=" * 70)

    print("""
MACD（Moving Average Convergence Divergence）是一种趋势跟踪动量指标

【组成部分】
1. MACD线（快线）= EMA(12) - EMA(26)
   - 12日EMA与26日EMA的差值
   - 反映短期趋势与长期趋势的差异

2. Signal线（慢线）= EMA(MACD, 9)
   - MACD线的9日EMA
   - 作为信号确认线

3. Histogram（柱状图）= MACD - Signal
   - MACD线与Signal线的差值
   - 反映趋势的强弱

【交易信号】
- 金叉（买入信号）：MACD线上穿Signal线
- 死叉（卖出信号）：MACD线下穿Signal线

【特点】
- 对趋势变化较为敏感
- 在震荡市场中可能产生较多假信号
- 适合单边行情，不适合震荡盘整
- 参数(12, 26, 9)是最常用的经典组合
    """)


def example_1_basic_macd_backtest():
    """
    示例1：基础MACD回测
    使用经典参数(12, 26, 9)进行回测
    """
    print("\n" + "=" * 70)
    print("示例1：基础MACD策略回测（经典参数）")
    print("=" * 70)

    # 加载数据
    data_file = project_root / 'data' / '000001.csv'
    print(f"\n数据文件: {data_file}")

    loader = DataLoader(
        file_path=data_file,
        date_column='date',
        start_date='2023-01-01',
        end_date='2023-12-31'
    )
    data = loader.load()
    print(f"✓ 数据加载成功: {len(data)} 行")
    print(f"  日期范围: {data.index[0].date()} 到 {data.index[-1].date()}")

    # 创建MACD策略（经典参数）
    strategy_params = {
        'fast': 12,      # 快速EMA周期
        'slow': 26,      # 慢速EMA周期
        'signal': 9      # Signal线周期
    }

    print(f"\n策略参数:")
    print(f"  快速EMA周期: {strategy_params['fast']}")
    print(f"  慢速EMA周期: {strategy_params['slow']}")
    print(f"  Signal周期: {strategy_params['signal']}")

    strategy = MACDStrategy(params=strategy_params)

    # 创建回测引擎
    engine = BacktestEngine(
        strategy=strategy,
        initial_cash=100000.0,
        commission_rate=0.0003,
        slippage_rate=0.0001
    )

    # 运行回测
    print("\n开始回测...")
    results = engine.run(data)
    print("✓ 回测完成")

    # 显示结果
    print("\n" + "=" * 70)
    print("回测结果")
    print("=" * 70)

    print(f"\n【基本指标】")
    print(f"初始资金:     ¥{results['initial_cash']:,.2f}")
    print(f"最终资金:     ¥{results['final_value']:,.2f}")
    print(f"总收益率:     {results['total_return']*100:.2f}%")
    print(f"年化收益率:   {results['annual_return']*100:.2f}%")
    print(f"最大回撤:     {results['max_drawdown']*100:.2f}%")
    print(f"夏普比率:     {results['sharpe_ratio']:.2f}")

    print(f"\n【交易统计】")
    print(f"总交易次数:   {results['total_trades']}")
    print(f"盈利次数:     {results['winning_trades']}")
    print(f"亏损次数:     {results['losing_trades']}")
    print(f"胜率:         {results['win_rate']*100:.2f}%")
    print(f"盈亏比:       {results['profit_loss_ratio']:.2f}")

    print(f"\n【风险指标】")
    print(f"波动率:       {results['volatility']*100:.2f}%")
    print(f"最大连续亏损: {results['max_consecutive_losses']}")

    # 显示部分交易记录
    if results['trades'] is not None and len(results['trades']) > 0:
        print(f"\n【交易记录（前10笔）】")
        for idx, trade in results['trades'].head(10).iterrows():
            signal_type = "买入" if trade['signal'] == 1 else "卖出"
            print(f"  {trade['date'].date()} - {signal_type}: "
                  f"{trade['shares']:.0f}股 @ ¥{trade['price']:.2f}")

    return results


def example_2_macd_parameter_comparison():
    """
    示例2：MACD参数对比
    测试不同的MACD参数组合
    """
    print("\n" + "=" * 70)
    print("示例2：MACD参数组合对比")
    print("=" * 70)

    # 加载数据
    data_file = project_root / 'data' / '000001.csv'
    loader = DataLoader(file_path=data_file, date_column='date')
    data = loader.load()

    # 定义不同的MACD参数组合
    macd_params = [
        {'fast': 8, 'slow': 17, 'signal': 9, 'name': '快速响应(8,17,9)'},
        {'fast': 12, 'slow': 26, 'signal': 9, 'name': '经典参数(12,26,9)'},
        {'fast': 5, 'slow': 35, 'signal': 5, 'name': '灵敏参数(5,35,5)'},
        {'fast': 15, 'slow': 30, 'signal': 12, 'name': '平滑参数(15,30,12)'},
    ]

    results_list = []

    for params in macd_params:
        print(f"\n{'='*60}")
        print(f"测试: {params['name']}")
        print(f"{'='*60}")

        # 创建策略
        strategy = MACDStrategy(params={
            'fast': params['fast'],
            'slow': params['slow'],
            'signal': params['signal']
        })

        # 创建回测引擎
        engine = BacktestEngine(
            strategy=strategy,
            initial_cash=100000.0,
            commission_rate=0.0003,
            slippage_rate=0.0001
        )

        # 运行回测
        results = engine.run(data)

        # 记录结果
        results_list.append({
            '参数组合': params['name'],
            'Fast': params['fast'],
            'Slow': params['slow'],
            'Signal': params['signal'],
            '总收益率': f"{results['total_return']*100:.2f}%",
            '年化收益率': f"{results['annual_return']*100:.2f}%",
            '最大回撤': f"{results['max_drawdown']*100:.2f}%",
            '夏普比率': f"{results['sharpe_ratio']:.2f}",
            '胜率': f"{results['win_rate']*100:.2f}%",
            '交易次数': results['total_trades'],
            '最终资金': f"¥{results['final_value']:,.2f}"
        })

        # 显示简要结果
        print(f"总收益率: {results['total_return']*100:.2f}%, "
              f"夏普比率: {results['sharpe_ratio']:.2f}, "
              f"交易次数: {results['total_trades']}")

    # 创建对比表
    results_df = pd.DataFrame(results_list)

    print("\n" + "=" * 70)
    print("参数组合对比表")
    print("=" * 70)
    print(results_df.to_string(index=False))

    # 找出最佳参数
    print("\n" + "=" * 70)
    print("最佳参数组合")
    print("=" * 70)

    # 按夏普比率排序
    results_df_copy = results_df.copy()
    results_df_copy['_sharpe'] = results_df_copy['夏普比率'].str.extract(r'([-+]?\d*\.?\d+)').astype(float)
    best = results_df_copy.loc[results_df_copy['_sharpe'].idxmax()]

    print(f"按夏普比率最佳: {best['参数组合']}")
    print(f"  参数: Fast={best['Fast']}, Slow={best['Slow']}, Signal={best['Signal']}")
    print(f"  夏普比率: {best['夏普比率']}")
    print(f"  总收益率: {best['总收益率']}")
    print(f"  最大回撤: {best['最大回撤']}")

    return results_df


def example_3_macd_vs_ma():
    """
    示例3：MACD策略 vs MA策略对比
    对比两种不同类型策略的表现
    """
    print("\n" + "=" * 70)
    print("示例3：MACD策略 vs MA策略对比")
    print("=" * 70)

    # 加载数据
    data_file = project_root / 'data' / '000001.csv'
    loader = DataLoader(file_path=data_file, date_column='date')
    data = loader.load()

    # 定义策略
    strategies = [
        {
            'name': 'MACD(12,26,9)',
            'strategy': MACDStrategy,
            'params': {'fast': 12, 'slow': 26, 'signal': 9}
        },
        {
            'name': 'MA(5,20,SMA)',
            'strategy': MAStrategy,
            'params': {'short_window': 5, 'long_window': 20, 'ma_type': 'sma'}
        },
        {
            'name': 'MA(12,26,EMA)',
            'strategy': MAStrategy,
            'params': {'short_window': 12, 'long_window': 26, 'ma_type': 'ema'}
        }
    ]

    all_results = []

    for config in strategies:
        print(f"\n{'='*60}")
        print(f"测试策略: {config['name']}")
        print(f"{'='*60}")

        # 创建策略
        strategy = config['strategy'](params=config['params'])

        # 创建回测引擎
        engine = BacktestEngine(
            strategy=strategy,
            initial_cash=100000.0,
            commission_rate=0.0003,
            slippage_rate=0.0001
        )

        # 运行回测
        results = engine.run(data)

        # 记录结果
        all_results.append({
            '策略': config['name'],
            '总收益率': results['total_return'],
            '年化收益率': results['annual_return'],
            '最大回撤': results['max_drawdown'],
            '夏普比率': results['sharpe_ratio'],
            '胜率': results['win_rate'],
            '交易次数': results['total_trades'],
            '盈亏比': results['profit_loss_ratio']
        })

        # 显示简要结果
        print(f"总收益率: {results['total_return']*100:.2f}%, "
              f"夏普比率: {results['sharpe_ratio']:.2f}, "
              f"交易次数: {results['total_trades']}")

    # 创建对比表
    comparison_df = pd.DataFrame(all_results)

    print("\n" + "=" * 70)
    print("策略对比表")
    print("=" * 70)

    # 格式化输出
    for col in ['总收益率', '年化收益率', '最大回撤', '胜率']:
        comparison_df[col] = comparison_df[col].apply(lambda x: f"{x*100:.2f}%")

    print(comparison_df.to_string(index=False))

    # 详细对比
    print("\n" + "=" * 70)
    print("详细对比分析")
    print("=" * 70)

    print("\n【按收益率排序】")
    top_return = comparison_df.iloc[comparison_df['总收益率'].str.extract(r'([-+]?\d*\.?\d+)').astype(float)[0].astype(float).argsort()[::-1]]
    print(top_return[['策略', '总收益率', '夏普比率', '交易次数']].to_string(index=False))

    print("\n【按夏普比率排序】")
    top_sharpe = comparison_df.iloc[comparison_df['夏普比率'].str.extract(r'([-+]?\d*\.?\d+)').astype(float)[0].astype(float).argsort()[::-1]]
    print(top_sharpe[['策略', '夏普比率', '总收益率', '最大回撤']].to_string(index=False))

    print("\n【按风险调整（收益率/回撤）】")
    # 计算风险调整收益
    risk_adjusted = []
    for idx, row in comparison_df.iterrows():
        return_val = float(row['总收益率'].rstrip('%'))
        drawdown = float(row['最大回撤'].rstrip('%'))
        ratio = return_val / drawdown if drawdown != 0 else 0
        risk_adjusted.append({
            '策略': row['策略'],
            '总收益率': row['总收益率'],
            '最大回撤': row['最大回撤'],
            '收益/回撤比': f"{ratio:.2f}"
        })

    risk_df = pd.DataFrame(risk_adjusted)
    print(risk_df.to_string(index=False))

    return comparison_df


def example_4_signal_analysis():
    """
    示例4：MACD信号分析
    分析MACD交易信号的质量
    """
    print("\n" + "=" * 70)
    print("示例4：MACD信号质量分析")
    print("=" * 70)

    # 加载数据
    data_file = project_root / 'data' / '000001.csv'
    loader = DataLoader(file_path=data_file, date_column='date')
    data = loader.load()

    # 生成信号
    strategy = MACDStrategy(params={'fast': 12, 'slow': 26, 'signal': 9})
    signals = strategy.generate_signals(data)

    # 统计信号
    buy_signals = (signals['signal'] == 1).sum()
    sell_signals = (signals['signal'] == -1).sum()
    hold_signals = (signals['signal'] == 0).sum()

    print("\n【信号统计】")
    print(f"总天数: {len(signals)}")
    print(f"买入信号: {buy_signals} 次 ({buy_signals/len(signals)*100:.1f}%)")
    print(f"卖出信号: {sell_signals} 次 ({sell_signals/len(signals)*100:.1f}%)")
    print(f"持有/观望: {hold_signals} 次 ({hold_signals/len(signals)*100:.1f}%)")

    # 分析信号序列
    print("\n【信号序列分析】")

    # 找出所有买入点
    buy_points = signals[signals['signal'] == 1]
    if len(buy_points) > 0:
        print(f"\n买入信号示例（前5个）:")
        for idx, row in buy_points.head(5).iterrows():
            print(f"  {idx.date()} - "
                  f"价格: ¥{row['close']:.2f}, "
                  f"MACD: {row['MACD']:.4f}, "
                  f"Signal: {row['Signal']:.4f}")

    # 找出所有卖出点
    sell_points = signals[signals['signal'] == -1]
    if len(sell_points) > 0:
        print(f"\n卖出信号示例（前5个）:")
        for idx, row in sell_points.head(5).iterrows():
            print(f"  {idx.date()} - "
                  f"价格: ¥{row['close']:.2f}, "
                  f"MACD: {row['MACD']:.4f}, "
                  f"Signal: {row['Signal']:.4f}")

    # 分析MACD和Signal的关系
    print("\n【MACD指标统计】")
    print(f"MACD均值: {signals['MACD'].mean():.4f}")
    print(f"MACD标准差: {signals['MACD'].std():.4f}")
    print(f"MACD最大值: {signals['MACD'].max():.4f}")
    print(f"MACD最小值: {signals['MACD'].min():.4f}")

    print(f"\nSignal均值: {signals['Signal'].mean():.4f}")
    print(f"Signal标准差: {signals['Signal'].std():.4f}")

    print(f"\nHistogram均值: {signals['Histogram'].mean():.4f}")
    print(f"Histogram标准差: {signals['Histogram'].std():.4f}")

    # 信号持续性分析
    print("\n【信号持续性分析】")
    signal_changes = (signals['signal'].diff() != 0).sum()
    print(f"信号变化次数: {signal_changes}")
    print(f"平均信号持续: {len(signals) / signal_changes:.1f} 天")

    # 计算如果每次信号都交易的表现
    print("\n【信号效果模拟】")
    engine = BacktestEngine(
        strategy=strategy,
        initial_cash=100000.0,
        commission_rate=0.0003
    )
    results = engine.run(data)

    print(f"使用MACD信号的回测结果:")
    print(f"  总收益率: {results['total_return']*100:.2f}%")
    print(f"  夏普比率: {results['sharpe_ratio']:.2f}")
    print(f"  交易次数: {results['total_trades']}")
    print(f"  胜率: {results['win_rate']*100:.2f}%")

    return signals


def main():
    """
    主函数
    """
    print("=" * 70)
    print("MACD策略示例集")
    print("=" * 70)
    print()
    print("本示例将展示：")
    print("1. MACD指标原理和基本回测")
    print("2. 不同MACD参数组合对比")
    print("3. MACD策略 vs MA策略对比")
    print("4. MACD信号质量分析")
    print()

    # 运行示例
    try:
        # MACD原理说明
        explain_macd()

        # 示例1：基础回测
        print("\n" + "▶" * 35)
        example_1_basic_macd_backtest()

        # 示例2：参数对比
        print("\n" + "▶" * 35)
        example_2_macd_parameter_comparison()

        # 示例3：策略对比
        print("\n" + "▶" * 35)
        example_3_macd_vs_ma()

        # 示例4：信号分析
        print("\n" + "▶" * 35)
        example_4_signal_analysis()

    except KeyboardInterrupt:
        print("\n\n示例被用户中断")
    except Exception as e:
        print(f"\n\n运行过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()

    print("\n" + "=" * 70)
    print("MACD策略示例完成！")
    print("=" * 70)
    print("\n关键要点:")
    print("1. MACD是趋势跟踪指标，适合单边行情")
    print("2. 经典参数(12,26,9)适用于大多数情况")
    print("3. MACD比MA策略更敏感，交易频率更高")
    print("4. 在震荡市中MACD可能产生较多假信号")
    print("\n建议:")
    print("- 结合趋势过滤器使用MACD")
    print("- 在震荡行情中谨慎使用MACD信号")
    print("- 可以调整参数以适应不同周期的交易")
    print("- 关注Histogram的变化趋势，它往往领先于价格")


if __name__ == '__main__':
    main()
