"""
回测API模块

提供回测相关的HTTP API端点。
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
import pandas as pd
import numpy as np


router = APIRouter(
    prefix="/api/backtest",
    tags=["backtest"]
)


class BacktestRequest(BaseModel):
    """回测请求模型"""
    strategy: str = Field(..., description="策略名称")
    symbol: str = Field(..., description="股票代码")
    params: Dict[str, Any] = Field(..., description="策略参数")
    start_date: str = Field(..., description="开始日期 (YYYY-MM-DD)")
    end_date: str = Field(..., description="结束日期 (YYYY-MM-DD)")
    initial_capital: float = Field(100000, description="初始资金")

    class Config:
        json_schema_extra = {
            "example": {
                "strategy": "MACDStrategy",
                "symbol": "000001.SZ",
                "params": {
                    "fast_period": 12,
                    "slow_period": 26,
                    "signal_period": 9
                },
                "start_date": "2023-01-01",
                "end_date": "2023-12-31",
                "initial_capital": 100000
            }
        }


class BacktestResponse(BaseModel):
    """回测响应模型"""
    task_id: str = Field(..., description="任务ID")
    status: str = Field(..., description="任务状态")
    message: str = Field(..., description="消息")


class BacktestResult(BaseModel):
    """回测结果模型"""
    task_id: str = Field(..., description="任务ID")
    status: str = Field(..., description="任务状态")
    symbol: str = Field(..., description="股票代码")
    strategy: str = Field(..., description="策略名称")
    start_date: str = Field(..., description="开始日期")
    end_date: str = Field(..., description="结束日期")
    initial_capital: float = Field(..., description="初始资金")
    final_capital: float = Field(..., description="最终资金")
    total_return: float = Field(..., description="总收益率")
    annual_return: float = Field(..., description="年化收益率")
    max_drawdown: float = Field(..., description="最大回撤")
    sharpe_ratio: Optional[float] = Field(None, description="夏普比率")
    win_rate: float = Field(..., description="胜率")
    total_trades: int = Field(..., description="总交易次数")
    profitable_trades: int = Field(..., description="盈利交易次数")
    loss_trades: int = Field(..., description="亏损交易次数")
    profit_factor: Optional[float] = Field(None, description="盈利因子")
    trades: Optional[list] = Field(None, description="交易记录")
    equity_curve: Optional[list] = Field(None, description="权益曲线")
    created_at: str = Field(..., description="创建时间")
    completed_at: Optional[str] = Field(None, description="完成时间")


class BacktestHistoryItem(BaseModel):
    """回测历史记录项"""
    task_id: str = Field(..., description="任务ID")
    status: str = Field(..., description="任务状态")
    symbol: str = Field(..., description="股票代码")
    strategy: str = Field(..., description="策略名称")
    total_return: float = Field(..., description="总收益率")
    created_at: str = Field(..., description="创建时间")


# 临时存储（后续会替换为数据库）
_backtest_tasks: Dict[str, Dict[str, Any]] = {}
_backtest_history: list = []


@router.post("/run")
async def run_backtest(request: BacktestRequest) -> BacktestResult:
    """
    运行回测（同步执行）

    Args:
        request: 回测请求参数

    Returns:
        BacktestResult: 回测结果

    Raises:
        HTTPException: 当回测失败时返回错误
    """
    from stock_trading_system.data.data_manager import DataManager
    from stock_trading_system.data.unified_crawler import MarketType

    # 生成任务ID
    task_id = f"bt_{datetime.now().strftime('%Y%m%d%H%M%S')}"

    try:
        # 解析股票代码
        symbol = request.symbol
        market = MarketType.A_SHARE  # 默认 A 股

        # 加载数据
        dm = DataManager()
        df = dm.get_daily_data(symbol, market, request.start_date, request.end_date)

        if df.empty:
            raise HTTPException(
                status_code=404,
                detail=f"未找到股票数据: {symbol}, 日期范围: {request.start_date} - {request.end_date}"
            )

        # 执行回测逻辑
        result = execute_backtest(
            df=df,
            strategy=request.strategy,
            params=request.params,
            initial_capital=request.initial_capital
        )

        # 构建响应
        return BacktestResult(
            task_id=task_id,
            status="completed",
            symbol=symbol,
            strategy=request.strategy,
            start_date=request.start_date,
            end_date=request.end_date,
            initial_capital=request.initial_capital,
            final_capital=result['final_capital'],
            total_return=result['total_return'],
            annual_return=result['annual_return'],
            max_drawdown=result['max_drawdown'],
            sharpe_ratio=result.get('sharpe_ratio'),
            win_rate=result['win_rate'],
            total_trades=result['total_trades'],
            profitable_trades=result['profitable_trades'],
            loss_trades=result['loss_trades'],
            profit_factor=result.get('profit_factor'),
            trades=result.get('trades', []),
            equity_curve=result.get('equity_curve', []),
            created_at=datetime.now().isoformat(),
            completed_at=datetime.now().isoformat()
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"回测执行失败: {str(e)}"
        )


def calculate_bollinger_bands(df: pd.DataFrame, period: int = 20, std_dev: float = 2) -> pd.DataFrame:
    """
    计算布林带指标

    Args:
        df: 包含close价格的数据框
        period: 均线周期
        std_dev: 标准差倍数

    Returns:
        添加了布林带指标的数据框
    """
    df = df.copy()
    # 中轨：SMA
    df['middle_band'] = df['close'].rolling(window=period).mean()
    # 标准差
    std = df['close'].rolling(window=period).std()
    # 上轨：中轨 + K倍标准差
    df['upper_band'] = df['middle_band'] + (std * std_dev)
    # 下轨：中轨 - K倍标准差
    df['lower_band'] = df['middle_band'] - (std * std_dev)

    return df


def calculate_moving_averages(df: pd.DataFrame, short_period: int = 5, long_period: int = 20) -> pd.DataFrame:
    """
    计算移动平均线

    Args:
        df: 包含close价格的数据框
        short_period: 短期均线周期
        long_period: 长期均线周期

    Returns:
        添加了均线指标的数据框
    """
    df = df.copy()
    df['short_ma'] = df['close'].rolling(window=short_period).mean()
    df['long_ma'] = df['close'].rolling(window=long_period).mean()

    return df


def calculate_macd(df: pd.DataFrame, fast_period: int = 12, slow_period: int = 26, signal_period: int = 9) -> pd.DataFrame:
    """
    计算MACD指标

    Args:
        df: 包含close价格的数据框
        fast_period: 快线周期
        slow_period: 慢线周期
        signal_period: 信号线周期

    Returns:
        添加了MACD指标的数据框
    """
    df = df.copy()
    # 计算EMA
    ema_fast = df['close'].ewm(span=fast_period, adjust=False).mean()
    ema_slow = df['close'].ewm(span=slow_period, adjust=False).mean()

    # MACD线 = 快线 - 慢线
    df['macd'] = ema_fast - ema_slow

    # 信号线 = MACD的EMA
    df['macd_signal'] = df['macd'].ewm(span=signal_period, adjust=False).mean()

    # 柱状图 = MACD - 信号线
    df['macd_hist'] = df['macd'] - df['macd_signal']

    return df


def execute_backtest(df: pd.DataFrame, strategy: str, params: dict, initial_capital: float) -> dict:
    """
    执行回测逻辑

    支持的策略：
    - BollingerBandsStrategy: 布林带策略
    - MovingAverageStrategy: 双均线策略
    - MACDStrategy: MACD策略

    Args:
        df: 价格数据（必须包含close列）
        strategy: 策略名称
        params: 策略参数
        initial_capital: 初始资金

    Returns:
        dict: 回测结果
    """
    # 复制数据，避免修改原始数据
    df = df.copy()

    # 根据策略类型计算技术指标
    if strategy == "BollingerBandsStrategy":
        period = params.get('period', 20)
        std_dev = params.get('std_dev', 2)
        df = calculate_bollinger_bands(df, period, std_dev)
        # 需要足够的数据来计算指标
        min_periods = period
    elif strategy == "MovingAverageStrategy":
        short_period = params.get('short_period', 5)
        long_period = params.get('long_period', 20)
        df = calculate_moving_averages(df, short_period, long_period)
        # 需要足够的数据来计算指标
        min_periods = long_period
    elif strategy == "MACDStrategy":
        fast_period = params.get('fast_period', 12)
        slow_period = params.get('slow_period', 26)
        signal_period = params.get('signal_period', 9)
        df = calculate_macd(df, fast_period, slow_period, signal_period)
        # MACD需要足够的数据来计算
        min_periods = slow_period + signal_period
    else:
        raise ValueError(f"不支持的策略: {strategy}")

    # 回测状态变量
    cash = initial_capital
    position = 0  # 持仓数量
    trades = []  # 交易记录
    equity_values = []  # 权益曲线
    buy_trades = []  # 买入交易记录（用于计算盈亏）

    # 前一天的指标值（用于判断交叉）
    prev_short_ma = None
    prev_long_ma = None
    prev_macd = None
    prev_macd_signal = None
    prev_price = None
    prev_upper_band = None
    prev_lower_band = None

    # 遍历每个交易日
    for i, (date, row) in enumerate(df.iterrows()):
        # 跳过数据不足的期间
        if i < min_periods:
            # 仍然记录权益
            market_value = position * row['close']
            total_equity = cash + market_value
            equity_values.append({
                'date': date,
                'equity': total_equity
            })
            prev_price = row['close']
            if 'short_ma' in df.columns and not pd.isna(row['short_ma']):
                prev_short_ma = row['short_ma']
            if 'long_ma' in df.columns and not pd.isna(row['long_ma']):
                prev_long_ma = row['long_ma']
            if 'macd' in df.columns and not pd.isna(row['macd']):
                prev_macd = row['macd']
            if 'macd_signal' in df.columns and not pd.isna(row['macd_signal']):
                prev_macd_signal = row['macd_signal']
            if 'upper_band' in df.columns and not pd.isna(row['upper_band']):
                prev_upper_band = row['upper_band']
            if 'lower_band' in df.columns and not pd.isna(row['lower_band']):
                prev_lower_band = row['lower_band']
            continue

        price = row['close']

        # 生成交易信号
        signal = None  # 'BUY' 或 'SELL'

        if strategy == "BollingerBandsStrategy":
            # 布林带策略
            # 当价格跌破下轨时买入，涨破上轨时卖出
            upper_band = row['upper_band']
            lower_band = row['lower_band']

            if prev_price is not None and prev_lower_band is not None and prev_upper_band is not None:
                # 价格从上轨上方跌破上轨 -> 卖出信号
                if prev_price > prev_upper_band and price <= upper_band:
                    signal = 'SELL'
                # 价格从下轨下方涨破下轨 -> 买入信号
                elif prev_price < prev_lower_band and price >= lower_band:
                    signal = 'BUY'
                # 价格直接跌破下轨 -> 买入信号（超卖）
                elif price < lower_band:
                    signal = 'BUY'
                # 价格直接涨破上轨 -> 卖出信号（超买）
                elif price > upper_band:
                    signal = 'SELL'

        elif strategy == "MovingAverageStrategy":
            # 双均线策略
            # 短期均线上穿长期均线时买入（金叉），下穿时卖出（死叉）
            short_ma = row['short_ma']
            long_ma = row['long_ma']

            if prev_short_ma is not None and prev_long_ma is not None:
                # 金叉：短期均线上穿长期均线
                if prev_short_ma <= prev_long_ma and short_ma > long_ma:
                    signal = 'BUY'
                # 死叉：短期均线下穿长期均线
                elif prev_short_ma >= prev_long_ma and short_ma < long_ma:
                    signal = 'SELL'

        elif strategy == "MACDStrategy":
            # MACD策略
            # MACD线上穿信号线时买入，下穿时卖出
            macd = row['macd']
            macd_signal = row['macd_signal']

            if prev_macd is not None and prev_macd_signal is not None:
                # MACD上穿信号线 -> 买入
                if prev_macd <= prev_macd_signal and macd > macd_signal:
                    signal = 'BUY'
                # MACD下穿信号线 -> 卖出
                elif prev_macd >= prev_macd_signal and macd < macd_signal:
                    signal = 'SELL'

        # 执行交易
        if signal == 'BUY' and position == 0:
            # 买入：全仓买入
            shares_to_buy = int(cash / price)
            if shares_to_buy > 0:
                cash -= shares_to_buy * price
                position = shares_to_buy
                trades.append({
                    'date': date,
                    'action': 'BUY',
                    'price': price,
                    'quantity': shares_to_buy
                })
                # 记录买入交易
                buy_trades.append({
                    'date': date,
                    'price': price,
                    'quantity': shares_to_buy
                })

        elif signal == 'SELL' and position > 0:
            # 卖出：全部卖出
            cash += position * price
            trades.append({
                'date': date,
                'action': 'SELL',
                'price': price,
                'quantity': position
            })
            # 计算这笔交易的盈亏
            if buy_trades:
                last_buy = buy_trades[-1]
                profit = (price - last_buy['price']) * last_buy['quantity']
                trades[-1]['profit'] = profit
            position = 0

        # 最后一天强制平仓
        is_last_day = i == len(df) - 1
        if is_last_day and position > 0:
            cash += position * price
            trades.append({
                'date': date,
                'action': 'SELL',
                'price': price,
                'quantity': position
            })
            # 计算这笔交易的盈亏
            if buy_trades:
                last_buy = buy_trades[-1]
                profit = (price - last_buy['price']) * last_buy['quantity']
                trades[-1]['profit'] = profit
            position = 0

        # 计算当前权益
        market_value = position * price
        total_equity = cash + market_value
        equity_values.append({
            'date': date,
            'equity': total_equity
        })

        # 更新前一天的值
        prev_price = price
        if 'short_ma' in df.columns:
            prev_short_ma = row['short_ma']
        if 'long_ma' in df.columns:
            prev_long_ma = row['long_ma']
        if 'macd' in df.columns:
            prev_macd = row['macd']
        if 'macd_signal' in df.columns:
            prev_macd_signal = row['macd_signal']
        if 'upper_band' in df.columns:
            prev_upper_band = row['upper_band']
        if 'lower_band' in df.columns:
            prev_lower_band = row['lower_band']

    # 最终价值
    final_capital = cash

    # 计算收益
    total_return = ((final_capital - initial_capital) / initial_capital) * 100

    # 计算年化收益
    days = (df.index[-1] - df.index[0]).days
    if days > 0:
        years = days / 365.25
        annual_return = ((final_capital / initial_capital) ** (1 / years) - 1) * 100
    else:
        annual_return = 0.0

    # 计算最大回撤
    peak = initial_capital
    max_drawdown = 0.0
    for equity in equity_values:
        if equity['equity'] > peak:
            peak = equity['equity']
        drawdown = (peak - equity['equity']) / peak * 100
        if drawdown > max_drawdown:
            max_drawdown = drawdown

    # 计算夏普比率（简化版）
    if len(equity_values) > 1:
        returns = []
        for i in range(1, len(equity_values)):
            ret = (equity_values[i]['equity'] - equity_values[i-1]['equity']) / equity_values[i-1]['equity']
            returns.append(ret)

        if len(returns) > 0:
            avg_return = np.mean(returns)
            std_return = np.std(returns)
            if std_return > 0:
                # 年化夏普比率（假设无风险利率为0）
                sharpe_ratio = (avg_return * 252) / (std_return * np.sqrt(252))
            else:
                sharpe_ratio = 0.0
        else:
            sharpe_ratio = 0.0
    else:
        sharpe_ratio = 0.0

    # 计算交易统计
    # 将买卖交易配对，计算每笔完整交易的盈亏
    trade_pairs = []
    i = 0
    while i < len(trades):
        if trades[i]['action'] == 'BUY':
            # 找到对应的卖出
            for j in range(i + 1, len(trades)):
                if trades[j]['action'] == 'SELL':
                    trade_pairs.append({
                        'buy': trades[i],
                        'sell': trades[j],
                        'profit': trades[j].get('profit', (trades[j]['price'] - trades[i]['price']) * trades[i]['quantity'])
                    })
                    i = j
                    break
        i += 1

    total_trades = len(trade_pairs)
    profitable_trades = sum(1 for t in trade_pairs if t['profit'] > 0)
    loss_trades = sum(1 for t in trade_pairs if t['profit'] < 0)

    # 计算总盈利和总亏损
    total_profit = sum(t['profit'] for t in trade_pairs if t['profit'] > 0)
    total_loss = abs(sum(t['profit'] for t in trade_pairs if t['profit'] < 0))

    # 计算胜率
    if total_trades > 0:
        win_rate = (profitable_trades / total_trades) * 100
    else:
        win_rate = 0.0

    # 计算盈利因子
    if total_loss > 0:
        profit_factor = total_profit / total_loss
    else:
        # 如果没有亏损，盈利因子设为一个较大的值
        profit_factor = 999.99 if total_profit > 0 else 0.0

    # 格式化交易记录的日期
    formatted_trades = []
    for trade in trades:
        formatted_trades.append({
            'date': trade['date'].strftime('%Y-%m-%d') if hasattr(trade['date'], 'strftime') else str(trade['date']),
            'action': trade['action'],
            'price': float(trade['price']),
            'quantity': int(trade['quantity'])
        })

    # 格式化权益曲线的日期
    formatted_equity = []
    for item in equity_values:
        formatted_equity.append({
            'date': item['date'].strftime('%Y-%m-%d') if hasattr(item['date'], 'strftime') else str(item['date']),
            'equity': float(item['equity'])
        })

    return {
        'final_capital': final_capital,
        'total_return': total_return,
        'annual_return': annual_return,
        'max_drawdown': max_drawdown,
        'sharpe_ratio': sharpe_ratio,
        'win_rate': win_rate,
        'total_trades': total_trades,
        'profitable_trades': profitable_trades,
        'loss_trades': loss_trades,
        'profit_factor': profit_factor,
        'trades': formatted_trades,
        'equity_curve': formatted_equity
    }


@router.get("/results/{task_id}", response_model=BacktestResult)
async def get_backtest_result(task_id: str) -> BacktestResult:
    """
    获取回测结果

    根据任务ID获取回测结果。

    Args:
        task_id: 任务ID

    Returns:
        BacktestResult: 回测结果详情

    Raises:
        HTTPException: 当任务不存在时返回404

    TODO:
        - 实现结果查询
        - 从实际数据源获取结果
        - 添加缓存机制
    """
    if task_id not in _backtest_tasks:
        raise HTTPException(status_code=404, detail=f"任务 {task_id} 不存在")

    task = _backtest_tasks[task_id]

    # 如果任务还在pending状态，返回基本信息
    if task["status"] == "pending":
        return BacktestResult(
            task_id=task_id,
            status="pending",
            symbol=task["request"]["symbol"],
            strategy=task["request"]["strategy"],
            start_date=task["request"]["start_date"],
            end_date=task["request"]["end_date"],
            initial_capital=task["request"]["initial_capital"],
            final_capital=0.0,
            total_return=0.0,
            annual_return=0.0,
            max_drawdown=0.0,
            sharpe_ratio=None,
            win_rate=0.0,
            total_trades=0,
            profitable_trades=0,
            loss_trades=0,
            created_at=task["created_at"],
            completed_at=None
        )

    # TODO: 返回实际的回测结果
    raise HTTPException(
        status_code=501,
        detail="获取回测结果功能尚未实现，将在后续任务中完成"
    )


@router.get("/history", response_model=list[BacktestHistoryItem])
async def get_backtest_history(
    limit: int = 50,
    offset: int = 0
) -> list[BacktestHistoryItem]:
    """
    获取历史回测列表

    获取历史回测任务列表，支持分页。

    Args:
        limit: 返回记录数量限制
        offset: 偏移量

    Returns:
        list[BacktestHistoryItem]: 历史回测记录列表

    TODO:
        - 实现历史记录查询
        - 从数据库获取数据
        - 添加过滤和排序功能
    """
    # 返回历史记录（倒序）
    history = sorted(
        _backtest_history,
        key=lambda x: x["created_at"],
        reverse=True
    )

    # 应用分页
    paginated_history = history[offset:offset + limit]

    return [
        BacktestHistoryItem(**item)
        for item in paginated_history
    ]


@router.delete("/tasks/{task_id}")
async def delete_backtest_task(task_id: str):
    """
    删除回测任务

    根据任务ID删除回测任务。

    Args:
        task_id: 任务ID

    Returns:
        dict: 删除结果

    Raises:
        HTTPException: 当任务不存在时返回404

    TODO:
        - 实现任务删除功能
        - 清理相关数据
    """
    if task_id not in _backtest_tasks:
        raise HTTPException(status_code=404, detail=f"任务 {task_id} 不存在")

    # 删除任务
    del _backtest_tasks[task_id]

    # 从历史记录中删除
    _backtest_history[:] = [
        item for item in _backtest_history
        if item["task_id"] != task_id
    ]

    return {
        "task_id": task_id,
        "status": "deleted",
        "message": f"任务 {task_id} 已删除"
    }


@router.get("/tasks/{task_id}/status")
async def get_backtest_status(task_id: str):
    """
    获取回测任务状态

    根据任务ID获取任务当前状态。

    Args:
        task_id: 任务ID

    Returns:
        dict: 任务状态信息

    Raises:
        HTTPException: 当任务不存在时返回404

    TODO:
        - 实现状态查询
        - 添加进度信息
    """
    if task_id not in _backtest_tasks:
        raise HTTPException(status_code=404, detail=f"任务 {task_id} 不存在")

    task = _backtest_tasks[task_id]

    return {
        "task_id": task_id,
        "status": task["status"],
        "created_at": task["created_at"],
        "message": task.get("message", "")
    }
