"""
工具模块单元测试

测试异常类和日志工具的功能
"""

import unittest
import logging
import os
import tempfile
import shutil
from datetime import datetime
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from stock_trading_system.utils.exceptions import (
    BacktestError,
    DataNotFoundError,
    InvalidParameterError,
    InsufficientDataError,
    StrategyError
)
from stock_trading_system.utils.logger import setup_logger


class TestExceptions(unittest.TestCase):
    """测试异常类"""

    def test_backtest_error(self):
        """测试基础异常类"""
        msg = "Test backtest error"
        with self.assertRaises(BacktestError) as context:
            raise BacktestError(msg)
        self.assertEqual(str(context.exception), msg)
        self.assertIn("回测系统基础异常", BacktestError.__doc__)

    def test_data_not_found_error(self):
        """测试数据未找到异常"""
        msg = "Data not found"
        with self.assertRaises(DataNotFoundError) as context:
            raise DataNotFoundError(msg)
        self.assertEqual(str(context.exception), msg)
        self.assertIn("数据未找到异常", DataNotFoundError.__doc__)
        # 验证继承关系
        self.assertIsInstance(context.exception, BacktestError)

    def test_invalid_parameter_error(self):
        """测试无效参数异常"""
        msg = "Invalid parameter"
        with self.assertRaises(InvalidParameterError) as context:
            raise InvalidParameterError(msg)
        self.assertEqual(str(context.exception), msg)
        self.assertIn("无效参数异常", InvalidParameterError.__doc__)
        self.assertIsInstance(context.exception, BacktestError)

    def test_insufficient_data_error(self):
        """测试数据不足异常"""
        msg = "Insufficient data"
        with self.assertRaises(InsufficientDataError) as context:
            raise InsufficientDataError(msg)
        self.assertEqual(str(context.exception), msg)
        self.assertIn("数据不足异常", InsufficientDataError.__doc__)
        self.assertIsInstance(context.exception, BacktestError)

    def test_strategy_error(self):
        """测试策略异常"""
        msg = "Strategy error"
        with self.assertRaises(StrategyError) as context:
            raise StrategyError(msg)
        self.assertEqual(str(context.exception), msg)
        self.assertIn("策略相关异常", StrategyError.__doc__)
        self.assertIsInstance(context.exception, BacktestError)

    def test_exception_catching(self):
        """测试异常可以被正确捕获"""
        # 测试可以用基类捕获子类异常
        with self.assertRaises(BacktestError):
            raise DataNotFoundError("test")
        with self.assertRaises(BacktestError):
            raise InvalidParameterError("test")
        with self.assertRaises(BacktestError):
            raise InsufficientDataError("test")
        with self.assertRaises(BacktestError):
            raise StrategyError("test")


class TestSetupLogger(unittest.TestCase):
    """测试日志工具"""

    def setUp(self):
        """测试前准备：创建临时目录"""
        self.test_dir = tempfile.mkdtemp()
        self.log_dir = os.path.join(self.test_dir, 'logs')
        self.test_logger_names = []

    def tearDown(self):
        """测试后清理：删除临时目录和logger"""
        # 清理创建的logger
        for name in self.test_logger_names:
            logger = logging.getLogger(name)
            for handler in logger.handlers[:]:
                handler.close()
                logger.removeHandler(handler)

        # 删除临时目录
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_setup_logger_basic(self):
        """测试基本logger创建"""
        logger_name = 'test_logger'
        self.test_logger_names.append(logger_name)
        logger = setup_logger(logger_name)

        # 验证logger创建成功
        self.assertIsNotNone(logger)
        self.assertEqual(logger.name, logger_name)
        self.assertEqual(logger.level, logging.INFO)

        # 验证logger可以正常使用
        logger.info("Test info message")
        logger.warning("Test warning message")

    def test_setup_logger_with_file(self):
        """测试带文件日志的logger创建"""
        logger_name = 'test_file_logger'
        log_file = 'test.log'
        self.test_logger_names.append(logger_name)

        logger = setup_logger(
            logger_name,
            log_file=log_file,
            log_dir=self.log_dir
        )

        # 验证日志目录创建
        self.assertTrue(os.path.exists(self.log_dir))

        # 验证日志文件创建（带日期前缀）
        today = datetime.now().strftime('%Y%m%d')
        expected_log_file = os.path.join(self.log_dir, f'{today}_{log_file}')
        self.assertTrue(os.path.exists(expected_log_file))

        # 写入日志并验证
        test_message = "Test file logging message"
        logger.info(test_message)

        # 确保日志写入文件
        for handler in logger.handlers:
            if isinstance(handler, logging.FileHandler):
                handler.flush()

        # 读取日志文件验证内容
        with open(expected_log_file, 'r', encoding='utf-8') as f:
            content = f.read()
            self.assertIn(test_message, content)
            self.assertIn(logger_name, content)
            self.assertIn('INFO', content)

    def test_setup_logger_levels(self):
        """测试不同日志级别"""
        logger_name = 'test_level_logger'
        self.test_logger_names.append(logger_name)

        # 测试DEBUG级别
        logger_debug = setup_logger(logger_name + '_debug', level=logging.DEBUG)
        self.assertEqual(logger_debug.level, logging.DEBUG)

        # 测试WARNING级别
        logger_warning = setup_logger(logger_name + '_warning', level=logging.WARNING)
        self.assertEqual(logger_warning.level, logging.WARNING)

        # 测试ERROR级别
        logger_error = setup_logger(logger_name + '_error', level=logging.ERROR)
        self.assertEqual(logger_error.level, logging.ERROR)

        self.test_logger_names.extend([logger_name + '_debug', logger_name + '_warning', logger_name + '_error'])

    def test_setup_logger_format(self):
        """测试日志格式"""
        logger_name = 'test_format_logger'
        log_file = 'test_format.log'
        self.test_logger_names.append(logger_name)

        logger = setup_logger(
            logger_name,
            log_file=log_file,
            log_dir=self.log_dir
        )

        # 验证handler数量（应该有文件和控制台两个handler）
        self.assertEqual(len(logger.handlers), 2)

        # 验证文件handler格式
        file_handler = None
        console_handler = None
        for handler in logger.handlers:
            if isinstance(handler, logging.FileHandler):
                file_handler = handler
            elif isinstance(handler, logging.StreamHandler):
                console_handler = handler

        self.assertIsNotNone(file_handler, "File handler should exist")
        self.assertIsNotNone(console_handler, "Console handler should exist")

        # 验证文件日志格式
        file_format = file_handler.formatter._fmt
        self.assertIn('%(asctime)s', file_format)
        self.assertIn('%(name)s', file_format)
        self.assertIn('%(levelname)s', file_format)
        self.assertIn('%(message)s', file_format)

        # 验证控制台日志格式
        console_format = console_handler.formatter._fmt
        self.assertIn('%(levelname)s', console_format)
        self.assertIn('%(message)s', console_format)

    def test_setup_logger_no_duplicate_handlers(self):
        """测试避免重复添加handler"""
        logger_name = 'test_duplicate_logger'
        self.test_logger_names.append(logger_name)

        # 多次调用setup_logger
        logger1 = setup_logger(logger_name, log_file='test.log', log_dir=self.log_dir)
        handlers_count_1 = len(logger1.handlers)

        logger2 = setup_logger(logger_name, log_file='test.log', log_dir=self.log_dir)
        handlers_count_2 = len(logger2.handlers)

        # 验证handler数量没有增加
        self.assertEqual(handlers_count_1, handlers_count_2)
        self.assertEqual(handlers_count_1, 2)  # 应该只有文件和控制台两个handler

    def test_setup_logger_console_only(self):
        """测试只使用控制台日志（不指定log_file）"""
        logger_name = 'test_console_logger'
        self.test_logger_names.append(logger_name)

        logger = setup_logger(logger_name)

        # 验证只有控制台handler
        self.assertEqual(len(logger.handlers), 1)
        self.assertIsInstance(logger.handlers[0], logging.StreamHandler)

        # 验证可以正常记录日志
        logger.info("Console only message")

    def test_setup_logger_custom_log_dir(self):
        """测试自定义日志目录"""
        logger_name = 'test_custom_dir_logger'
        custom_dir = os.path.join(self.test_dir, 'custom_logs')
        log_file = 'custom.log'
        self.test_logger_names.append(logger_name)

        logger = setup_logger(
            logger_name,
            log_file=log_file,
            log_dir=custom_dir
        )

        # 验证自定义目录创建
        self.assertTrue(os.path.exists(custom_dir))

        # 验证日志文件在自定义目录中
        today = datetime.now().strftime('%Y%m%d')
        expected_log_file = os.path.join(custom_dir, f'{today}_{log_file}')
        self.assertTrue(os.path.exists(expected_log_file))

    def test_logger_output_levels(self):
        """测试不同级别日志的输出"""
        logger_name = 'test_output_logger'
        log_file = 'test_output.log'
        self.test_logger_names.append(logger_name)

        logger = setup_logger(
            logger_name,
            log_file=log_file,
            level=logging.WARNING,
            log_dir=self.log_dir
        )

        # 记录不同级别的日志
        logger.debug("Debug message")  # 不应该输出
        logger.info("Info message")    # 不应该输出
        logger.warning("Warning message")  # 应该输出
        logger.error("Error message")      # 应该输出

        # 刷新handler
        for handler in logger.handlers:
            handler.flush()

        # 验证日志文件内容
        today = datetime.now().strftime('%Y%m%d')
        log_path = os.path.join(self.log_dir, f'{today}_{log_file}')
        with open(log_path, 'r', encoding='utf-8') as f:
            content = f.read()
            self.assertNotIn('Debug message', content)
            self.assertNotIn('Info message', content)
            self.assertIn('Warning message', content)
            self.assertIn('Error message', content)


if __name__ == '__main__':
    unittest.main()
