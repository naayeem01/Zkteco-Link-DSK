from PyQt5.QtCore import QObject, QTimer, pyqtSignal, QThread
from typing import Dict, Any, List, Optional
from datetime import datetime
import time

from .api_client import APIClient
from database.manager import DatabaseManager
from utils.logger import get_logger


class CloudSync(QObject):
    """
    Manages cloud synchronization between local database and remote server.
    Handles connection management, scheduled sync, and conflict resolution.
    """
    connection_changed = pyqtSignal(bool)  # connected status
    sync_started = pyqtSignal()
    sync_progress = pyqtSignal(int, int)  # current, total
    sync_completed = pyqtSignal(bool, str)  # success, message
    error_occurred = pyqtSignal(str)  # error message
    employee_uploaded = pyqtSignal(str)  # employee_id
    attendance_uploaded = pyqtSignal(str)  # log_id
    updates_received = pyqtSignal(dict)  # updates data

    def __init__(self, db_manager: DatabaseManager, api_endpoint: str = None,
                 api_key: str = None, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.api_endpoint = api_endpoint
        self.api_key = api_key
        self.client = None

        self._connected = False
        self._sync_timer = QTimer()
        self._sync_timer.timeout.connect(self._auto_sync)
        self._sync_interval = 30  # minutes
        self._auto_sync_enabled = True

        self._backup_manager = None  # Optional reference

        # Stats
        self.last_sync = None
        self.last_sync_status = None

        if api_endpoint and api_key:
            self.connect(api_endpoint, api_key)

    def set_backup_manager(self, backup_manager):
        """Set backup manager reference for pre-sync backup"""
        self._backup_manager = backup_manager

    def connect(self, endpoint: str, api_key: str, timeout: int = 30) -> tuple[bool, str]:
        """Connect to cloud server"""
        try:
            self.api_endpoint = endpoint
            self.api_key = api_key
            self.client = APIClient(endpoint, api_key, timeout)

            success, message = self.client.test_connection()

            if success:
                self._connected = True
                self.connection_changed.emit(True)
                self.db.log_system('INFO', 'CloudSync', f'Connected to {endpoint}')

                # Save to settings
                self.db.set_setting('cloud_endpoint', endpoint)
                self.db.set_setting('cloud_api_key', api_key)
                self.db.set_setting('cloud_connected', 'true')

                # Start auto-sync timer if enabled
                if self._auto_sync_enabled:
                    self._sync_timer.start(self._sync_interval * 60 * 1000)
            else:
                self._connected = False
                self.connection_changed.emit(False)
                self.db.log_system('ERROR', 'CloudSync', f'Connection failed: {message}')

            return success, message
        except Exception as e:
            error_msg = f"Connection error: {str(e)}"
            self.error_occurred.emit(error_msg)
            return False, error_msg

    def disconnect(self):
        """Disconnect from cloud server"""
        self._sync_timer.stop()
        self._connected = False
        self.client = None
        self.connection_changed.emit(False)
        self.db.set_setting('cloud_connected', 'false')
        self.db.log_system('INFO', 'CloudSync', 'Disconnected from cloud server')

    def is_connected(self) -> bool:
        """Check if connected to cloud"""
        return self._connected

    def set_auto_sync(self, enabled: bool, interval_minutes: int = 30):
        """Configure auto-sync"""
        self._auto_sync_enabled = enabled
        self._sync_interval = interval_minutes

        if enabled:
            self._sync_timer.start(interval_minutes * 60 * 1000)
        else:
            self._sync_timer.stop()

        self.db.set_setting('sync_auto', str(enabled).lower())
        self.db.set_setting('sync_interval_minutes', str(interval_minutes))

    def _auto_sync(self):
        """Auto-sync triggered by timer"""
        if self._connected:
            self.sync()

    def sync(self, backup_first: bool = None) -> bool:
        """Perform synchronization"""
        if not self._connected or not self.client:
            self.error_occurred.emit("Not connected to cloud server")
            return False

        backup_first = backup_first if backup_first is not None else self.db.get_setting('backup_on_sync', 'true').lower() == 'true'

        self.sync_started.emit()
        self.db.log_system('INFO', 'CloudSync', 'Starting sync operation')

        try:
            # Optional pre-sync backup
            if backup_first and self._backup_manager:
                self.error_occurred.emit("Creating pre-sync backup...")
                self._backup_manager.create_backup(manual=False)

            total_items = 0
            processed_items = 0

            # Step 1: Upload unsynced attendance
            unsynced_logs = self.db.get_unsynced_attendance(limit=1000)
            total_items += len(unsynced_logs)

            if unsynced_logs:
                self.db.log_system('INFO', 'CloudSync', f'Uploading {len(unsynced_logs)} attendance logs')

                # Group by device and format
                formatted_logs = []
                for log in unsynced_logs:
                    formatted_log = {
                        'device_id': log['device_id'],
                        'employee_id': log['employee_id'],
                        'timestamp': log['timestamp'],
                        'verification_method': log['verification_method'],
                        'status': log['status'],
                        'work_code': log['work_code'],
                        'local_id': log['id']  # For marking as synced
                    }
                    formatted_logs.append(formatted_log)

                success, result = self.client.upload_attendance(formatted_logs)

                if success:
                    # Mark as synced
                    for log in unsynced_logs:
                        self.db.mark_attendance_synced(log['id'])
                        processed_items += 1
                        self.attendance_uploaded.emit(str(log['id']))
                        self.sync_progress.emit(processed_items, total_items)

                    self.db.log_system('INFO', 'CloudSync', f'Successfully uploaded {len(unsynced_logs)} attendance logs')
                else:
                    error_msg = f"Attendance upload failed: {result.get('error', 'Unknown error')}"
                    self.db.log_system('ERROR', 'CloudSync', error_msg)
                    self.error_occurred.emit(error_msg)
                    # Don't stop sync for attendance failures

            # Step 2: Upload employees not synced
            employees = self.db.execute_query(
                "SELECT * FROM employees WHERE synced_at IS NULL",
                fetch_all=True
            )
            total_items += len(employees)

            if employees:
                self.db.log_system('INFO', 'CloudSync', f'Uploading {len(employees)} employees')

                formatted_emps = []
                for emp in employees:
                    formatted_emp = {
                        'employee_id': emp['employee_id'],
                        'name': emp['name'],
                        'card_number': emp['card_number'],
                        'privilege': emp['privilege'],
                        'department': emp['department'],
                        'position': emp['position'],
                        'phone': emp['phone'],
                        'email': emp['email'],
                        'address': emp['address'],
                        'local_id': emp['employee_id']
                    }
                    formatted_emps.append(formatted_emp)

                success, result = self.client.upload_employees(formatted_emps)

                if success:
                    # Mark as synced
                    for emp in employees:
                        self.db.execute_query(
                            "UPDATE employees SET synced_at = CURRENT_TIMESTAMP WHERE employee_id = ?",
                            (emp['employee_id'],)
                        )
                        processed_items += 1
                        self.employee_uploaded.emit(emp['employee_id'])
                        self.sync_progress.emit(processed_items, total_items)

                    self.db.log_system('INFO', 'CloudSync', f'Successfully uploaded {len(employees)} employees')
                else:
                    error_msg = f"Employee upload failed: {result.get('error', 'Unknown error')}"
                    self.db.log_system('ERROR', 'CloudSync', error_msg)
                    self.error_occurred.emit(error_msg)

            # Step 3: Upload device info (if configured)
            if self.db.get_setting('sync_device_info', 'true').lower() == 'true':
                devices = self.db.get_all_devices()
                for device in devices:
                    success, result = self.client.upload_device_info(device)
                    if not success:
                        self.db.log_system('WARNING', 'CloudSync',
                                         f"Failed to upload device {device['device_id']}: {result.get('error')}")

            # Step 4: Download updates from server
            last_sync = self.db.get_setting('sync_last_run')
            if last_sync:
                try:
                    last_sync_dt = datetime.fromisoformat(last_sync)
                except:
                    last_sync_dt = None
            else:
                last_sync_dt = None

            success, result = self.client.download_updates(last_sync_dt)

            if success:
                updates = result.get('updates', {})
                if updates:
                    self._process_updates(updates)
                    self.updates_received.emit(updates)
                    self.db.log_system('INFO', 'CloudSync', f'Received {len(updates.get("employees", []))} updates')
                else:
                    self.db.log_system('INFO', 'CloudSync', 'No updates from server')
            else:
                self.db.log_system('WARNING', 'CloudSync', f'Download updates failed: {result.get("error")}')

            # Update last sync time
            self.last_sync = datetime.now()
            self.db.set_setting('sync_last_run', self.last_sync.isoformat())

            self.sync_completed.emit(True, f"Sync completed: {processed_items} items processed")
            self.db.log_system('INFO', 'CloudSync', 'Sync operation completed successfully')
            return True

        except Exception as e:
            error_msg = f"Sync failed: {str(e)}"
            self.sync_completed.emit(False, error_msg)
            self.error_occurred.emit(error_msg)
            self.db.log_system('ERROR', 'CloudSync', error_msg)
            return False

    def _process_updates(self, updates: Dict[str, Any]):
        """Process updates received from server"""
        # Handle employee updates
        employees = updates.get('employees', [])
        for emp in employees:
            # Determine operation (create/update/delete)
            operation = emp.get('_operation', 'update')
            employee_id = emp.get('employee_id')

            if operation == 'delete':
                self.db.delete_employee(employee_id)
            else:
                # Add/update employee
                emp_data = {
                    'employee_id': employee_id,
                    'name': emp.get('name'),
                    'card_number': emp.get('card_number'),
                    'privilege': emp.get('privilege', 0),
                    'department': emp.get('department', ''),
                    'position': emp.get('position', ''),
                    'phone': emp.get('phone', ''),
                    'email': emp.get('email', ''),
                    'address': emp.get('address', '')
                }
                self.db.add_employee(emp_data)

        # Handle other update types as needed

    def get_sync_status(self) -> Dict[str, Any]:
        """Get current sync status"""
        stats = self.db.get_statistics()
        pending_sync = self.db.execute_query("SELECT COUNT(*) as count FROM sync_queue WHERE status='pending'", fetch_one=True)

        return {
            'connected': self._connected,
            'last_sync': self.last_sync.isoformat() if self.last_sync else None,
            'last_sync_status': self.last_sync_status,
            'auto_sync': self._auto_sync_enabled,
            'sync_interval_minutes': self._sync_interval,
            'pending_items': pending_sync['count'] if pending_sync else 0,
            'unsynced_attendance': stats.get('attendance_total', 0) - (stats.get('synced_attendance', 0)),
            'unsynced_employees': self.db.execute_query(
                "SELECT COUNT(*) as count FROM employees WHERE synced_at IS NULL",
                fetch_one=True
            )['count']
        }
