#!/usr/bin/env python3
"""
ZKTeco ADMS Manager - Main Entry Point

Desktop application for managing ZKTeco biometric devices
with ADMS push protocol support.
"""

import sys
import os
import traceback
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import Qt, QDir

# Set application info
QApplication.setApplicationName("ZKTeco ADMS Manager")
QApplication.setOrganizationName("ZKTeco")
QApplication.setApplicationVersion("1.0.0")

# Enable High DPI support
QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

from utils.logger import get_logger
from utils.config import ConfigManager
from database.manager import DatabaseManager
from gui.main_window import MainWindow


def exception_hook(exc_type, exc_value, exc_traceback):
    """Global exception handler to log unhandled exceptions"""
    logger = get_logger()
    logger.critical("Unhandled exception", exc_info=(exc_type, exc_value, exc_traceback))
    # Also print to stderr
    traceback.print_exception(exc_type, exc_value, exc_traceback)


def main():
    """Application entry point"""
    # Set exception hook
    sys.excepthook = exception_hook

    # Initialize logger
    logger = get_logger()
    logger.info("Starting ZKTeco ADMS Manager...")

    try:
        # Create application
        app = QApplication(sys.argv)

        # Set working directory to executable location
        if getattr(sys, 'frozen', False):
            # Running as compiled executable
            os.chdir(sys._MEIPASS)
        else:
            # Running as script
            os.chdir(os.path.dirname(os.path.abspath(__file__)))

        # Load config
        config = ConfigManager()

        # Setup file logging
        log_path = config.get('logging', 'log_path', 'logs/')
        os.makedirs(log_path, exist_ok=True)
        logger.set_file_logging(
            log_dir=log_path,
            level=config.get('logging', 'level', 'INFO'),
            max_files=config.get_int('logging', 'max_log_files', 10),
            max_size_mb=config.get_int('logging', 'max_log_size_mb', 10)
        )
        logger.set_level(config.get('logging', 'level', 'INFO'))

        # Create data directories
        db_path = config.get('database', 'path', 'data/zkteco.db')
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        backup_dir = config.get('backup', 'backup_dir', 'backups/')
        os.makedirs(backup_dir, exist_ok=True)

        # Show splash screen would be nice

        # Create main window
        window = MainWindow()
        window.show()

        # Run application
        exit_code = app.exec_()

        logger.info("Application exiting normally")
        sys.exit(exit_code)

    except Exception as e:
        logger.critical(f"Failed to start application: {e}")
        # Show error dialog
        try:
            QMessageBox.critical(None, "Fatal Error",
                                f"Application failed to start:\n\n{str(e)}\n\n"
                                "Check logs for more details.")
        except:
            pass
        sys.exit(1)


if __name__ == '__main__':
    main()
