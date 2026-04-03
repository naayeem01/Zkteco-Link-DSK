import os
import shutil
import gzip
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from PyQt5.QtCore import QObject, QTimer, pyqtSignal, QThread
from pathlib import Path

from utils.logger import get_logger
from utils.helpers import format_file_size, ensure_dir, get_file_size


class BackupWorker(QThread):
    """Worker thread for backup operations"""
    progress = pyqtSignal(int, int)  # current, total
    completed = pyqtSignal(bool, str)  # success, message

    def __init__(self, backup_manager, backup_type: str = 'manual'):
        super().__init__()
        self.backup_manager = backup_manager
        self.backup_type = backup_type

    def run(self):
        """Run backup operation"""
        try:
            success, message = self.backup_manager._create_backup_impl(self.backup_type)
            self.completed.emit(success, message)
        except Exception as e:
            self.completed.emit(False, f"Backup failed: {str(e)}")


class BackupManager(QObject):
    """
    Manages database backups with scheduling, compression, and retention.
    Supports manual, automatic, and pre-sync backups.
    """
    backup_started = pyqtSignal(str)  # backup_type
    backup_completed = pyqtSignal(bool, str, str)  # success, message, filepath
    restore_started = pyqtSignal()
    restore_completed = pyqtSignal(bool, str)  # success, message
    cleanup_completed = pyqtSignal(int)  # number of backups deleted

    def __init__(self, db_path: str, backup_dir: str = 'backups/',
                 retention_days: int = 30, compress: bool = True):
        super().__init__()
        self.db_path = db_path
        self.backup_dir = backup_dir
        self.retention_days = retention_days
        self.compress = compress

        ensure_dir(backup_dir)

        self._auto_timer = QTimer()
        self._auto_timer.timeout.connect(self._auto_backup_timer)

        self._logger = get_logger()

    def set_auto_backup(self, enabled: bool, interval_hours: int = 24):
        """Configure automatic backups"""
        if enabled:
            self._auto_timer.start(interval_hours * 60 * 60 * 1000)
        else:
            self._auto_timer.stop()

    def _auto_backup_timer(self):
        """Auto-backup timer triggered"""
        self.create_backup(backup_type='auto')

    def create_backup(self, backup_type: str = 'manual') -> Tuple[bool, str]:
        """Create backup (runs in thread if called from GUI)"""
        # This method can be called synchronously or via BackupWorker
        return self._create_backup_impl(backup_type)

    def _create_backup_impl(self, backup_type: str) -> Tuple[bool, str]:
        """Implementation of backup creation"""
        try:
            if not os.path.exists(self.db_path):
                return False, f"Database file not found: {self.db_path}"

            self.backup_started.emit(backup_type)
            self._logger.info(f"Creating {backup_type} backup...")

            # Generate backup filename
            timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
            base_name = f"zkteco_backup_{timestamp}.db"
            backup_path = os.path.join(self.backup_dir, base_name)
            compressed_path = backup_path + '.gz'

            # Copy database file
            shutil.copy2(self.db_path, backup_path)

            # Get file size
            file_size = get_file_size(backup_path)

            # Optional compression
            final_path = backup_path
            if self.compress:
                compressed_path = compress_file(backup_path, compressed_path)
                if compressed_path:
                    os.remove(backup_path)
                    final_path = compressed_path
                    self._logger.info(f"Backup compressed: {format_file_size(file_size)} -> {format_file_size(get_file_size(compressed_path))}")

            # Record in backup history
            self._record_backup(final_path, backup_type, file_size, 'success')

            self.backup_completed.emit(True, f"Backup created: {os.path.basename(final_path)}", final_path)
            self._logger.info(f"Backup created successfully: {os.path.basename(final_path)}")

            # Cleanup old backups
            self._cleanup_old_backups()

            return True, final_path

        except Exception as e:
            error_msg = f"Backup creation failed: {str(e)}"
            self._logger.error(error_msg)
            self.backup_completed.emit(False, error_msg, '')
            return False, error_msg

    def create_backup_async(self, backup_type: str = 'manual') -> BackupWorker:
        """Create backup in background thread"""
        worker = BackupWorker(self, backup_type)
        worker.start()
        return worker

    def restore_backup(self, backup_file: str) -> Tuple[bool, str]:
        """Restore database from backup"""
        try:
            self.restore_started.emit()
            self._logger.info(f"Restoring backup: {backup_file}")

            if not os.path.exists(backup_file):
                return False, f"Backup file not found: {backup_file}"

            # Check if file is compressed
            is_compressed = backup_file.endswith('.gz')

            # Stop all database operations (handled by caller)
            # Create temporary extracted file if compressed
            temp_db = None
            if is_compressed:
                temp_db = decompress_file(backup_file, backup_file.replace('.gz', '.temp'))
                if not temp_db:
                    return False, "Failed to decompress backup"
                source_db = temp_db
            else:
                source_db = backup_file

            # Validate backup file
            if not self._validate_backup(source_db):
                if temp_db:
                    os.remove(temp_db)
                return False, "Invalid backup file"

            # Backup current database before restore
            current_backup = None
            if os.path.exists(self.db_path):
                current_backup = self._quick_backup_current()

            # Replace database
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            shutil.copy2(source_db, self.db_path)

            # Cleanup temp file
            if temp_db and os.path.exists(temp_db):
                os.remove(temp_db)

            # Record restore in history
            self._record_restore(backup_file)

            message = f"Database restored from {os.path.basename(backup_file)}"
            self.restore_completed.emit(True, message)
            self._logger.info(message)

            return True, message

        except Exception as e:
            error_msg = f"Restore failed: {str(e)}"
            self._logger.error(error_msg)
            self.restore_completed.emit(False, error_msg)
            return False, error_msg

    def _validate_backup(self, db_file: str) -> bool:
        """Validate backup database file"""
        import sqlite3
        try:
            conn = sqlite3.connect(db_file)
            cursor = conn.cursor()

            # Check essential tables exist
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='devices'")
            if not cursor.fetchone():
                conn.close()
                return False

            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='employees'")
            if not cursor.fetchone():
                conn.close()
                return False

            conn.close()
            return True
        except:
            return False

    def _quick_backup_current(self) -> Optional[str]:
        """Quick backup of current database before restore"""
        try:
            timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
            backup_path = os.path.join(self.backup_dir, f"pre_restore_{timestamp}.db")
            shutil.copy2(self.db_path, backup_path)
            return backup_path
        except:
            return None

    def _record_backup(self, filepath: str, backup_type: str, size_bytes: int, status: str):
        """Record backup in history database"""
        try:
            from database.manager import DatabaseManager
            db = DatabaseManager()
            db.add_backup_record(filepath, backup_type, size_bytes, status)
        except Exception as e:
            self._logger.error(f"Failed to record backup: {e}")

    def _record_restore(self, backup_file: str):
        """Record restore operation in history"""
        try:
            from database.manager import DatabaseManager
            db = DatabaseManager()

            # Find backup record
            result = db.execute_query(
                "SELECT id FROM backup_history WHERE backup_file = ? ORDER BY created_at DESC LIMIT 1",
                (backup_file,),
                fetch_one=True
            )
            if result:
                db.mark_backup_restored(result['id'])
        except Exception as e:
            self._logger.error(f"Failed to record restore: {e}")

    def _cleanup_old_backups(self):
        """Remove backups older than retention period"""
        try:
            cutoff_date = datetime.now() - timedelta(days=self.retention_days)
            deleted_count = 0

            for filename in os.listdir(self.backup_dir):
                filepath = os.path.join(self.backup_dir, filename)
                if os.path.isfile(filepath):
                    file_mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                    if file_mtime < cutoff_date:
                        os.remove(filepath)
                        deleted_count += 1

            if deleted_count > 0:
                self.cleanup_completed.emit(deleted_count)
                self._logger.info(f"Cleaned up {deleted_count} old backups")

        except Exception as e:
            self._logger.error(f"Cleanup failed: {e}")

    def list_backups(self) -> List[Dict[str, Any]]:
        """List all available backups"""
        backups = []

        try:
            from database.manager import DatabaseManager
            db = DatabaseManager()
            backups = db.get_backup_history(limit=100)

            # Enrich with file info
            for backup in backups:
                if os.path.exists(backup['backup_file']):
                    backup['size_formatted'] = format_file_size(backup['size_bytes'])
                    backup['exists'] = True
                    backup['can_restore'] = True
                else:
                    backup['exists'] = False
                    backup['can_restore'] = False

        except Exception as e:
            self._logger.error(f"Failed to list backups: {e}")

        return backups

    def get_backup_info(self, backup_file: str) -> Optional[Dict[str, Any]]:
        """Get information about specific backup"""
        try:
            if not os.path.exists(backup_file):
                return None

            stat = os.stat(backup_file)
            return {
                'filepath': backup_file,
                'filename': os.path.basename(backup_file),
                'size_bytes': stat.st_size,
                'size_formatted': format_file_size(stat.st_size),
                'created_at': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified_at': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'is_compressed': backup_file.endswith('.gz')
            }
        except Exception as e:
            self._logger.error(f"Failed to get backup info: {e}")
            return None

    def prune_backups(self, keep_count: int = None) -> int:
        """Manually prune old backups"""
        if keep_count is None:
            keep_count = 10  # Default keep last 10

        try:
            backups = []
            for filename in os.listdir(self.backup_dir):
                filepath = os.path.join(self.backup_dir, filename)
                if os.path.isfile(filepath) and filepath.endswith('.db'):
                    backups.append((
                        filepath,
                        os.path.getmtime(filepath)
                    ))

            # Sort by date, newest first
            backups.sort(key=lambda x: x[1], reverse=True)

            # Delete old ones
            deleted = 0
            for filepath, mtime in backups[keep_count:]:
                try:
                    os.remove(filepath)
                    # Also delete compressed version if exists
                    gz_path = filepath + '.gz'
                    if os.path.exists(gz_path):
                        os.remove(gz_path)
                    deleted += 1
                except Exception as e:
                    self._logger.error(f"Failed to delete backup {filepath}: {e}")

            if deleted > 0:
                self.cleanup_completed.emit(deleted)
                self._logger.info(f"Pruned {deleted} backups")

            return deleted

        except Exception as e:
            self._logger.error(f"Prune backups failed: {e}")
            return 0
