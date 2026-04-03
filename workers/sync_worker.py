from PyQt5.QtCore import QThread, pyqtSignal
from typing import Dict, Any
from datetime import datetime

from sync.cloud_sync import CloudSync
from database.manager import DatabaseManager
from utils.logger import get_logger


class SyncWorker(QThread):
    """
    Background worker for cloud synchronization.
    Manages sync operations without blocking GUI.
    """
    started = pyqtSignal()
    progress = pyqtSignal(int, int)  # current, total
    completed = pyqtSignal(bool, str)  # success, message
    error_occurred = pyqtSignal(str)

    def __init__(self, db_manager: DatabaseManager, cloud_sync: CloudSync):
        super().__init__()
        self.db = db_manager
        self.cloud_sync = cloud_sync
        self.logger = get_logger()

    def run(self):
        """Run sync operation"""
        try:
            self.started.emit()
            self.logger.info("Sync worker started")

            if not self.cloud_sync.is_connected():
                message = "Not connected to cloud server"
                self.completed.emit(False, message)
                self.error_occurred.emit(message)
                return

            # Connect progress signals
            self.cloud_sync.sync_progress.connect(self.progress)

            # Perform sync
            success = self.cloud_sync.sync()

            if success:
                self.completed.emit(True, "Sync completed successfully")
                self.logger.info("Sync worker completed")
            else:
                message = "Sync operation failed"
                self.completed.emit(False, message)
                self.error_occurred.emit(message)

        except Exception as e:
            error_msg = f"Sync worker error: {str(e)}"
            self.completed.emit(False, error_msg)
            self.error_occurred.emit(error_msg)
            self.logger.error(error_msg)
