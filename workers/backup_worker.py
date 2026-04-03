from PyQt5.QtCore import QThread, pyqtSignal
from typing import Tuple

from utils.backup_manager import BackupWorker as BackupWorkerBase
from utils.logger import get_logger


class BackupWorker(BackupWorkerBase):
    """
    Background worker for backup operations.
    Extends base BackupWorker to handle Qt signals.
    """
    def __init__(self, backup_manager, backup_type: str = 'manual'):
        super().__init__(backup_manager, backup_type)
        self.logger = get_logger()

    def run(self):
        """Run backup with signal emission"""
        try:
            self.backup_manager.backup_started.emit(self.backup_type)
            self.logger.info(f"Starting {self.backup_type} backup...")

            success, message = self.backup_manager._create_backup_impl(self.backup_type)

            if success:
                self.backup_manager.backup_completed.emit(True, message, message)  # message is filepath
                self.logger.info(f"Backup completed: {message}")
            else:
                self.backup_manager.backup_completed.emit(False, message, '')
                self.logger.error(f"Backup failed: {message}")

        except Exception as e:
            error_msg = f"Backup worker error: {str(e)}"
            self.backup_manager.backup_completed.emit(False, error_msg, '')
            self.logger.error(error_msg)
