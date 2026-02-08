"""
策略基类模块

定义所有交易策略的抽象基类接口。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple
import inspect


class BaseStrategy(ABC):
    """
    交易策略抽象基类

    所有交易策略都必须继承此类并实现其抽象方法。
    提供参数管理、参数验证和参数空间定义的通用接口。

    Attributes:
        params (Dict[str, Any]): 策略参数字典
        name (str): 策略名称，默认为类名

    Example:
        >>> class MyStrategy(BaseStrategy):
        ...     def __init__(self, params=None):
        ...         default_params = {'period': 20, 'threshold': 0.5}
        ...         if params:
        ...             default_params.update(params)
        ...         super().__init__(default_params)
        ...
        ...     def generate_signals(self, data):
        ...         # 实现信号生成逻辑
        ...         return data
        ...
        ...     def validate_params(self):
        ...         if self.params['period'] <= 0:
        ...             raise InvalidParameterError("period must be positive")
        ...
        ...     def get_param_space(self):
        ...         return {'period': (5, 50), 'threshold': (0.1, 1.0)}
    """

    def __init__(self, params: Dict[str, Any] = None):
        """
        初始化策略

        Args:
            params: 策略参数字典，如果为None则使用空字典
        """
        self.params = params if params is not None else {}
        self.name = self.__class__.__name__

    @abstractmethod
    def generate_signals(self, data):
        """
        生成交易信号的抽象方法

        所有子类必须实现此方法。该方法接收市场数据，
        分析后返回包含交易信号的DataFrame。

        Args:
            data: 包含OHLCV数据的DataFrame，必须包含以下列：
                  - open: 开盘价
                  - high: 最高价
                  - low: 最低价
                  - close: 收盘价
                  - volume: 成交量

        Returns:
            DataFrame: 输入数据的副本，添加了'signal'列。
                      signal列的值：
                      - 1: 买入信号
                      - -1: 卖出信号
                      - 0: 无信号/持有

        Raises:
            InsufficientDataError: 当数据不足以生成信号时
            StrategyError: 当信号生成过程中出现错误时

        Example:
            >>> def generate_signals(self, data):
            ...     signals = data.copy()
            ...     signals['signal'] = 0
            ...     # 简单的移动平均线策略
            ...     ma_short = data['close'].rolling(window=5).mean()
            ...     ma_long = data['close'].rolling(window=20).mean()
            ...     signals['signal'] = np.where(ma_short > ma_long, 1, -1)
            ...     return signals
        """
        pass

    def validate_params(self) -> None:
        """
        验证策略参数的有效性

        子类应该重写此方法以实现特定的参数验证逻辑。
        默认实现不做任何验证。

        Raises:
            InvalidParameterError: 当参数无效时

        Example:
            >>> def validate_params(self):
            ...     if 'period' not in self.params:
            ...         raise InvalidParameterError("period is required")
            ...     if self.params['period'] <= 0:
            ...         raise InvalidParameterError("period must be positive")
            ...     if not isinstance(self.params['period'], int):
            ...         raise InvalidParameterError("period must be an integer")
        """
        pass

    def get_param_space(self) -> Dict[str, Tuple[float, float]]:
        """
        获取参数优化空间

        定义每个参数的取值范围，用于参数优化和网格搜索。
        返回的字典中，每个参数对应一个(min, max)元组。

        子类应该重写此方法以定义其参数空间。
        默认实现返回空字典。

        Returns:
            Dict[str, Tuple[float, float]]: 参数空间字典
                键: 参数名
                值: (min_value, max_value) 元组

        Example:
            >>> def get_param_space(self):
            ...     return {
            ...         'short_period': (5, 20),
            ...         'long_period': (20, 60),
            ...         'threshold': (0.1, 0.9)
            ...     }
        """
        return {}

    def __repr__(self) -> str:
        """
        策略的字符串表示

        Returns:
            str: 包含策略名称和参数的字符串
        """
        params_str = ', '.join(f'{k}={v}' for k, v in self.params.items())
        return f"{self.name}({params_str})"

    def __str__(self) -> str:
        """
        策略的可读字符串表示

        Returns:
            str: 策略的友好描述
        """
        return self.__repr__()

    def get_params(self) -> Dict[str, Any]:
        """
        获取策略参数的副本

        Returns:
            Dict[str, Any]: 参数字典的副本，防止外部修改
        """
        return self.params.copy()

    def set_param(self, name: str, value: Any) -> None:
        """
        设置单个参数值

        Args:
            name: 参数名
            value: 参数值

        Note:
            设置参数后应该调用validate_params()来验证新值
        """
        self.params[name] = value

    def set_params(self, params: Dict[str, Any]) -> None:
        """
        批量设置参数

        Args:
            params: 参数字典

        Note:
            设置参数后应该调用validate_params()来验证新值
        """
        self.params.update(params)

    def get_required_columns(cls) -> list:
        """
        获取生成信号所需的数据列

        Returns:
            list: 必需的列名列表
        """
        return ['open', 'high', 'low', 'close', 'volume']

    def get_signal_stats(self, data_with_signals) -> dict:
        """
        获取信号统计信息

        Args:
            data_with_signals: 包含signal列的DataFrame

        Returns:
            dict: 信号统计信息，包含：
                - total_signals: 总信号数
                - buy_signals: 买入信号数
                - sell_signals: 卖出信号数
                - hold_signals: 持有信号数
                - buy_ratio: 买入信号比例
                - sell_ratio: 卖出信号比例
        """
        if 'signal' not in data_with_signals.columns:
            return {
                'total_signals': 0,
                'buy_signals': 0,
                'sell_signals': 0,
                'hold_signals': len(data_with_signals),
                'buy_ratio': 0.0,
                'sell_ratio': 0.0
            }

        total = len(data_with_signals)
        buy_count = (data_with_signals['signal'] == 1).sum()
        sell_count = (data_with_signals['signal'] == -1).sum()
        hold_count = (data_with_signals['signal'] == 0).sum()

        return {
            'total_signals': int(buy_count + sell_count),
            'buy_signals': int(buy_count),
            'sell_signals': int(sell_count),
            'hold_signals': int(hold_count),
            'buy_ratio': float(buy_count / total) if total > 0 else 0.0,
            'sell_ratio': float(sell_count / total) if total > 0 else 0.0
        }

    def validate_data(self, data) -> None:
        """
        验证数据是否符合策略要求

        Args:
            data: 要验证的DataFrame

        Raises:
            ValueError: 当数据不符合要求时
        """
        required_cols = self.get_required_columns()
        missing = [col for col in required_cols if col not in data.columns]

        if missing:
            raise ValueError(
                f"数据缺少必需列: {missing}. "
                f"策略 '{self.name}' 需要列: {required_cols}"
            )

        if len(data) == 0:
            raise ValueError("数据不能为空")
