"""
投资组合测试

测试投资组合管理功能。
"""

import pytest
from datetime import datetime
from stock_trading_system.core.portfolio import Portfolio


class TestPortfolio:
    """投资组合测试类"""

    def test_initialization(self):
        """测试投资组合初始化"""
        portfolio = Portfolio(initial_cash=100000.0)

        assert portfolio.cash == 100000.0
        assert portfolio.current_value == 100000.0
        assert portfolio.positions == {}
        assert portfolio.avg_costs == {}
        assert len(portfolio.value_history) == 0

    def test_initialization_with_zero_cash(self):
        """测试零资金初始化"""
        portfolio = Portfolio(initial_cash=0.0)

        assert portfolio.cash == 0.0
        assert portfolio.current_value == 0.0

    def test_buy_stock(self):
        """测试买入股票"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 买入股票
        portfolio.buy("000001.SZ", 100, 10.0)

        # 检查持仓
        assert "000001.SZ" in portfolio.positions
        assert portfolio.positions["000001.SZ"] == 100
        assert portfolio.avg_costs["000001.SZ"] == 10.0

        # 检查现金扣除
        expected_cash = 100000.0 - 100 * 10.0
        assert portfolio.cash == expected_cash

    def test_buy_same_stock_multiple_times(self):
        """测试多次买入同一股票（平均成本计算）"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 第一次买入
        portfolio.buy("000001.SZ", 100, 10.0)
        assert portfolio.positions["000001.SZ"] == 100
        assert portfolio.avg_costs["000001.SZ"] == 10.0

        # 第二次买入（不同价格）
        portfolio.buy("000001.SZ", 200, 12.0)

        # 检查持仓增加
        assert portfolio.positions["000001.SZ"] == 300

        # 检查平均成本：(100*10 + 200*12) / 300 = 11.33
        expected_avg_cost = (100 * 10.0 + 200 * 12.0) / 300
        assert abs(portfolio.avg_costs["000001.SZ"] - expected_avg_cost) < 0.01

    def test_sell_stock(self):
        """测试卖出股票"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 先买入
        portfolio.buy("000001.SZ", 100, 10.0)
        initial_cash = portfolio.cash

        # 卖出
        portfolio.sell("000001.SZ", 50, 12.0)

        # 检查持仓减少
        assert portfolio.positions["000001.SZ"] == 50

        # 检查现金增加
        expected_cash = initial_cash + 50 * 12.0
        assert portfolio.cash == expected_cash

    def test_sell_all_stock(self):
        """测试清仓"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 先买入
        portfolio.buy("000001.SZ", 100, 10.0)

        # 全部卖出
        portfolio.sell("000001.SZ", 100, 12.0)

        # 检查持仓清空
        assert "000001.SZ" not in portfolio.positions
        assert "000001.SZ" not in portfolio.avg_costs

    def test_sell_insufficient_shares(self):
        """测试卖出超过持仓数量"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 先买入100股
        portfolio.buy("000001.SZ", 100, 10.0)

        # 尝试卖出150股（应该失败）
        with pytest.raises(ValueError, match="Insufficient shares"):
            portfolio.sell("000001.SZ", 150, 12.0)

    def test_sell_nonexistent_stock(self):
        """测试卖出不存在的股票"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 尝试卖出未持有的股票
        with pytest.raises(ValueError, match="No position"):
            portfolio.sell("000001.SZ", 100, 12.0)

    def test_buy_insufficient_cash(self):
        """测试资金不足时买入"""
        portfolio = Portfolio(initial_cash=1000.0)

        # 尝试买入超过资金能力的股票
        with pytest.raises(ValueError, match="Insufficient cash"):
            portfolio.buy("000001.SZ", 200, 10.0)  # 需要2000，但只有1000

    def test_has_position(self):
        """测试检查是否有持仓"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 初始状态：无持仓
        assert not portfolio.has_position("000001.SZ")

        # 买入后：有持仓
        portfolio.buy("000001.SZ", 100, 10.0)
        assert portfolio.has_position("000001.SZ")

        # 清仓后：无持仓
        portfolio.sell("000001.SZ", 100, 12.0)
        assert not portfolio.has_position("000001.SZ")

    def test_update_value(self):
        """测试更新当前净值"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 买入股票
        portfolio.buy("000001.SZ", 100, 10.0)
        portfolio.buy("000002.SZ", 200, 15.0)

        # 更新净值（假设价格上涨）
        prices = {
            "000001.SZ": 12.0,  # 盈利
            "000002.SZ": 14.0,  # 亏损
        }
        portfolio.update_value(prices)

        # 计算期望的净值
        # 现金 = 100000 - 100*10 - 200*15 = 100000 - 1000 - 3000 = 96000
        # 持仓价值 = 100*12 + 200*14 = 1200 + 2800 = 4000
        # 总净值 = 96000 + 4000 = 100000
        expected_value = 96000 + 4000
        assert portfolio.current_value == expected_value

    def test_update_value_with_partial_positions(self):
        """测试部分持仓更新净值"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 买入两只股票
        portfolio.buy("000001.SZ", 100, 10.0)
        portfolio.buy("000002.SZ", 200, 15.0)

        # 只更新一只股票的价格
        prices = {
            "000001.SZ": 12.0,
            # 000002.SZ 不在价格字典中，应该使用成本价
        }
        portfolio.update_value(prices)

        # 计算期望的净值
        # 现金 = 100000 - 100*10 - 200*15 = 96000
        # 持仓价值 = 100*12 + 200*15 = 1200 + 3000 = 4200
        # 总净值 = 96000 + 4200 = 100200
        expected_value = 96000 + 100 * 12.0 + 200 * 15.0
        assert portfolio.current_value == expected_value

    def test_track_history(self):
        """测试记录净值历史"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 记录初始净值
        portfolio.track_history(datetime(2024, 1, 1))
        assert len(portfolio.value_history) == 1
        assert datetime(2024, 1, 1) in portfolio.value_history
        assert portfolio.value_history[datetime(2024, 1, 1)] == 100000.0

        # 买入股票并记录
        portfolio.buy("000001.SZ", 100, 10.0)
        portfolio.track_history(datetime(2024, 1, 2))

        assert len(portfolio.value_history) == 2
        # 净值应该是现金 + 持仓成本（因为没有更新市值）
        expected_value = portfolio.cash + 100 * 10.0
        assert portfolio.value_history[datetime(2024, 1, 2)] == expected_value

    def test_get_equity_curve(self):
        """测试获取净值曲线"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 记录多个时间点
        dates = [
            datetime(2024, 1, 1),
            datetime(2024, 1, 2),
            datetime(2024, 1, 3),
        ]
        values = [100000.0, 101000.0, 102000.0]

        for date, value in zip(dates, values):
            portfolio.current_value = value
            portfolio.track_history(date)

        # 获取净值曲线
        equity_curve = portfolio.get_equity_curve()

        assert len(equity_curve) == 3
        assert list(equity_curve.index) == dates
        assert list(equity_curve.values) == values

    def test_get_equity_curve_empty_history(self):
        """测试空历史记录时获取净值曲线"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 没有历史记录
        equity_curve = portfolio.get_equity_curve()

        assert len(equity_curve) == 0

    def test_get_position_value(self):
        """测试获取持仓市值"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 买入股票
        portfolio.buy("000001.SZ", 100, 10.0)

        # 计算持仓市值（使用成本价）
        position_value = portfolio.get_position_value("000001.SZ", None)
        assert position_value == 100 * 10.0

        # 计算持仓市值（使用市场价）
        position_value = portfolio.get_position_value("000001.SZ", 12.0)
        assert position_value == 100 * 12.0

    def test_get_position_value_nonexistent(self):
        """测试获取不存在股票的持仓市值"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 未持有的股票
        position_value = portfolio.get_position_value("000001.SZ", 12.0)
        assert position_value == 0.0

    def test_get_total_position_value(self):
        """测试获取总持仓市值"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 买入多只股票
        portfolio.buy("000001.SZ", 100, 10.0)
        portfolio.buy("000002.SZ", 200, 15.0)

        # 计算总持仓市值（使用成本价）
        total_value = portfolio.get_total_position_value(None)
        expected_value = 100 * 10.0 + 200 * 15.0
        assert total_value == expected_value

        # 计算总持仓市值（使用市场价）
        prices = {
            "000001.SZ": 12.0,
            "000002.SZ": 14.0,
        }
        total_value = portfolio.get_total_position_value(prices)
        expected_value = 100 * 12.0 + 200 * 14.0
        assert total_value == expected_value

    def test_get_cash_ratio(self):
        """测试获取现金占比"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 初始状态：100%现金
        ratio = portfolio.get_cash_ratio()
        assert ratio == 1.0

        # 买入一半
        portfolio.buy("000001.SZ", 5000, 10.0)  # 花费50000
        ratio = portfolio.get_cash_ratio()
        assert ratio == 0.5

    def test_get_return(self):
        """测试获取收益率"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 初始收益率
        ret = portfolio.get_return()
        assert ret == 0.0

        # 盈利20%
        portfolio.current_value = 120000.0
        ret = portfolio.get_return()
        assert ret == 0.2

        # 亏损10%
        portfolio.current_value = 90000.0
        ret = portfolio.get_return()
        assert ret == -0.1

    def test_multiple_positions(self):
        """测试多持仓管理"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 买入多只股票
        stocks = [
            ("000001.SZ", 100, 10.0),
            ("000002.SZ", 200, 15.0),
            ("600000.SH", 150, 20.0),
        ]

        for symbol, shares, price in stocks:
            portfolio.buy(symbol, shares, price)

        # 检查所有持仓
        assert len(portfolio.positions) == 3
        assert portfolio.has_position("000001.SZ")
        assert portfolio.has_position("000002.SZ")
        assert portfolio.has_position("600000.SH")

        # 检查现金
        expected_cash = 100000.0 - (100 * 10.0 + 200 * 15.0 + 150 * 20.0)
        assert portfolio.cash == expected_cash

    def test_buy_zero_shares(self):
        """测试买入零股"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 买入零股应该失败
        with pytest.raises(ValueError, match="shares must be positive"):
            portfolio.buy("000001.SZ", 0, 10.0)

    def test_sell_zero_shares(self):
        """测试卖出零股"""
        portfolio = Portfolio(initial_cash=100000.0)

        portfolio.buy("000001.SZ", 100, 10.0)

        # 卖出零股应该失败
        with pytest.raises(ValueError, match="shares must be positive"):
            portfolio.sell("000001.SZ", 0, 12.0)

    def test_buy_negative_price(self):
        """测试负价格买入"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 负价格应该失败
        with pytest.raises(ValueError, match="price must be positive"):
            portfolio.buy("000001.SZ", 100, -10.0)

    def test_comprehensive_trading_scenario(self):
        """测试综合交易场景"""
        portfolio = Portfolio(initial_cash=100000.0)

        # 第一天：买入
        portfolio.buy("000001.SZ", 1000, 10.0)
        portfolio.track_history(datetime(2024, 1, 1))

        # 第二天：价格更新，继续买入
        portfolio.update_value({"000001.SZ": 11.0})
        portfolio.buy("000002.SZ", 500, 20.0)
        portfolio.track_history(datetime(2024, 1, 2))

        # 第三天：部分卖出
        portfolio.update_value({"000001.SZ": 12.0, "000002.SZ": 22.0})
        portfolio.sell("000001.SZ", 500, 12.0)
        portfolio.track_history(datetime(2024, 1, 3))

        # 验证历史记录
        equity_curve = portfolio.get_equity_curve()
        assert len(equity_curve) == 3

        # 验证最终状态
        assert portfolio.positions["000001.SZ"] == 500
        assert portfolio.positions["000002.SZ"] == 500
        assert portfolio.current_value > 100000.0  # 应该盈利
