import logging
import os
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from typing import Optional


class ZKLogger:
    """Application logger with file and console output"""

    _instance = None
    _logger = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._setup_logger()
        return cls._instance

    def _setup_logger(self):
        """Setup logger with handlers"""
        app_name = "ZKTecoADMS"

        self._logger = logging.getLogger(app_name)
        self._logger.setLevel(logging.DEBUG)

        # Prevent duplicate handlers
        if self._logger.handlers:
            return

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        self._logger.addHandler(console_handler)

        # File handler (will be updated after config load)
        self.file_handler = None

    def set_file_logging(self, log_dir: str, level=logging.DEBUG,
                        max_files=10, max_size_mb=10):
        """Configure file logging"""
        os.makedirs(log_dir, exist_ok=True)

        log_file = os.path.join(log_dir, 'zkteco_adms.log')

        # Remove existing file handler if any
        if self.file_handler:
            self._logger.removeHandler(self.file_handler)

        # Create rotating file handler
        self.file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_size_mb * 1024 * 1024,
            backupCount=max_files,
            encoding='utf-8'
        )
        self.file_handler.setLevel(level)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        self.file_handler.setFormatter(file_formatter)
        self._logger.addHandler(self.file_handler)

    def set_level(self, level: str):
        """Set logger level"""
        level_map = {
            'DEBUG': logging.DEBUG,
            'INFO': logging.INFO,
            'WARNING': logging.WARNING,
            'ERROR': logging.ERROR,
            'CRITICAL': logging.CRITICAL
        }
        log_level = level_map.get(level.upper(), logging.INFO)
        self._logger.setLevel(log_level)

        # Update console handler level
        if self._logger.handlers:
            for handler in self._logger.handlers:
                if isinstance(handler, logging.StreamHandler):
                    handler.setLevel(log_level)

    def debug(self, message: str):
        """Log debug message"""
        self._logger.debug(message)

    def info(self, message: str):
        """Log info message"""
        self._logger.info(message)

    def warning(self, message: str):
        """Log warning message"""
        self._logger.warning(message)

    def error(self, message: str, exc_info=True):
        """Log error message"""
        self._logger.error(message, exc_info=exc_info)

    def critical(self, message: str, exc_info=True):
        """Log critical message"""
        self._logger.critical(message, exc_info=exc_info)

    def exception(self, message: str):
        """Log exception with traceback"""
        self._logger.exception(message)


# Module-level convenient functions
def get_logger() -> ZKLogger:
    """Get singleton logger instance"""
    return ZKLogger()


def debug(message: str):
    """Quick debug log"""
    get_logger().debug(message)


def info(message: str):
    """Quick info log"""
    get_logger().info(message)


def warning(message: str):
    """Quick warning log"""
    get_logger().warning(message)


def error(message: str, exc_info=True):
    """Quick error log"""
    get_logger().error(message, exc_info=exc_info)


def critical(message: str, exc_info=True):
    """Quick critical log"""
    get_logger().critical(message, exc_info=exc_info)
