"""
基础回测示例

这个示例展示了如何使用股票交易系统进行最基础的回测流程：
1. 加载股票数据
2. 创建策略实例
3. 初始化回测引擎
4. 运行回测
5. 输出和分析结果

运行方式：
    python basic_backtest.py
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.data.loader import DataLoader
from stock_trading_system.strategies.ma_strategy import MAStrategy
from stock_trading_system.core.engine import BacktestEngine


def main():
    """
    执行基础回测流程
    """
    print("=" * 70)
    print("股票交易系统 - 基础回测示例")
    print("=" * 70)
    print()

    # ==================== 步骤1：加载数据 ====================
    print("步骤1: 加载股票数据...")
    data_file = project_root / 'data' / '000001.csv'

    # 创建数据加载器
    loader = DataLoader(
        file_path=data_file,
        date_column='date',
        start_date='2023-01-01',  # 可选：指定起始日期
        end_date='2023-12-31'     # 可选：指定结束日期
    )

    # 加载数据
    data = loader.load()
    print(f"✓ 数据加载成功")
    print(f"  - 数据文件: {data_file}")
    print(f"  - 数据行数: {len(data)}")
    print(f"  - 日期范围: {data.index[0].date()} 到 {data.index[-1].date()}")
    print(f"  - 数据列: {list(data.columns)}")
    print()

    # ==================== 步骤2：创建策略 ====================
    print("步骤2: 创建交易策略...")
    # 使用双均线策略
    # 短期均线: 5天
    # 长期均线: 20天
    strategy_params = {
        'short_window': 5,
        'long_window': 20,
        'ma_type': 'sma'  # 简单移动平均
    }

    strategy = MAStrategy(params=strategy_params)
    print(f"✓ 策略创建成功")
    print(f"  - 策略类型: {strategy.name}")
    print(f"  - 短期均线窗口: {strategy_params['short_window']}")
    print(f"  - 长期均线窗口: {strategy_params['long_window']}")
    print(f"  - 均线类型: {strategy_params['ma_type']}")
    print()

    # ==================== 步骤3：初始化回测引擎 ====================
    print("步骤3: 初始化回测引擎...")
    engine = BacktestEngine(
        strategy=strategy,
        initial_cash=100000.0,    # 初始资金10万元
        commission_rate=0.0003,    # 手续费率0.03%
        slippage_rate=0.0001,      # 滑点率0.01%
        position_size=0.95         # 每次使用95%的资金
    )
    print(f"✓ 回测引擎初始化成功")
    print(f"  - 初始资金: ¥{engine.initial_cash:,.2f}")
    print(f"  - 手续费率: {engine.commission_rate*100:.3f}%")
    print(f"  - 滑点率: {engine.slippage_rate*100:.3f}%")
    print(f"  - 仓位比例: {engine.position_size*100:.1f}%")
    print()

    # ==================== 步骤4：运行回测 ====================
    print("步骤4: 运行回测...")
    results = engine.run(data)
    print(f"✓ 回测完成")
    print()

    # ==================== 步骤5：输出结果 ====================
    print("步骤5: 回测结果分析")
    print("=" * 70)

    # 基本指标
    print("\n【基本指标】")
    print(f"初始资金:         ¥{results['initial_cash']:,.2f}")
    print(f"最终资金:         ¥{results['final_value']:,.2f}")
    print(f"总收益率:         {results['total_return']*100:,.2f}%")
    print(f"年化收益率:       {results['annual_return']*100:,.2f}%")
    print(f"最大回撤:         {results['max_drawdown']*100:,.2f}%")
    print(f"夏普比率:         {results['sharpe_ratio']:,.2f}")

    # 交易统计
    print("\n【交易统计】")
    print(f"总交易次数:       {results['total_trades']}")
    print(f"盈利交易次数:     {results['winning_trades']}")
    print(f"亏损交易次数:     {results['losing_trades']}")
    print(f"胜率:             {results['win_rate']*100:,.2f}%")

    # 风险指标
    print("\n【风险指标】")
    print(f"波动率:           {results['volatility']*100:,.2f}%")
    print(f"最大连续亏损:     {results['max_consecutive_losses']}")
    print(f"盈亏比:           {results['profit_loss_ratio']:,.2f}")

    # 交易详情
    if results['trades']:
        print("\n【交易详情（前10笔）】")
        trades_df = results['trades']
        for idx, trade in trades_df.head(10).iterrows():
            trade_type = "买入" if trade['signal'] == 1 else "卖出"
            print(f"  {trade['date'].date()} - {trade_type}: "
                  f"{trade['shares']:.0f}股 @ ¥{trade['price']:.2f}, "
                  f"金额: ¥{trade['value']:,.2f}")

        if len(trades_df) > 10:
            print(f"  ... 还有 {len(trades_df) - 10} 笔交易")

    print("\n" + "=" * 70)
    print("回测完成！")
    print("=" * 70)

    # 可选：保存结果到CSV
    results_dir = project_root / 'results'
    results_dir.mkdir(exist_ok=True)
    results_file = results_dir / 'basic_backtest_results.csv'

    if results['trades'] is not None and not results['trades'].empty:
        results['trades'].to_csv(results_file, index=False, encoding='utf-8-sig')
        print(f"\n✓ 交易详情已保存到: {results_file}")


if __name__ == '__main__':
    main()
