import sqlite3
import os
from datetime import datetime
from typing import Optional, Dict, List, Any
from PyQt5.QtCore import QObject, pyqtSignal


class DatabaseManager(QObject):
    """
    Manages all database operations for the ZKTeco application.
    Thread-safe using connection per thread or locks.
    """

    error_occurred = pyqtSignal(str)

    def __init__(self, db_path: str = 'data/zkteco.db'):
        super().__init__()
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_database()

    def _init_database(self):
        """Initialize database with schema if not exists"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Read schema
            schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
            with open(schema_path, 'r') as f:
                schema_sql = f.read()

            # Execute schema
            cursor.executescript(schema_sql)
            conn.commit()
            conn.close()
            self._log_info("Database initialized successfully")
        except Exception as e:
            self._log_error(f"Database initialization failed: {str(e)}")
            raise

    def get_connection(self):
        """Get a new database connection (use with context manager)"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def execute_query(self, query: str, params: tuple = (), fetch_one: bool = False, fetch_all: bool = False):
        """Execute a query and optionally return results"""
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(query, params)

            if fetch_one:
                result = cursor.fetchone()
                return dict(result) if result else None
            elif fetch_all:
                results = cursor.fetchall()
                return [dict(row) for row in results]
            else:
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            self._log_error(f"Query execution failed: {query} - {str(e)}")
            raise
        finally:
            if conn:
                conn.close()

    def _log_info(self, message: str):
        """Log info message to system logs"""
        self._log('INFO', message)

    def _log_error(self, message: str):
        """Log error message to system logs"""
        self._log('ERROR', message)

    def _log(self, level: str, message: str):
        """Internal log to database"""
        try:
            self.execute_query(
                "INSERT INTO system_logs (level, component, message) VALUES (?, ?, ?)",
                (level, 'Database', message)
            )
        except:
            pass  # Don't fail if logging fails

    # Device operations
    def add_device(self, device_data: Dict[str, Any]) -> int:
        """Add or update a device"""
        query = """
            INSERT OR REPLACE INTO devices
            (device_id, name, ip_address, port, mac_address, serial_number,
             model, firmware_version, connected_at, last_seen, status, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """
        params = (
            device_data.get('device_id'),
            device_data.get('name'),
            device_data.get('ip_address'),
            device_data.get('port', 4370),
            device_data.get('mac_address'),
            device_data.get('serial_number'),
            device_data.get('model'),
            device_data.get('firmware_version'),
            device_data.get('connected_at'),
            device_data.get('last_seen'),
            device_data.get('status', 'disconnected')
        )
        return self.execute_query(query, params)

    def update_device_status(self, device_id: str, status: str, last_seen: datetime = None):
        """Update device connection status"""
        query = """
            UPDATE devices
            SET status = ?, last_seen = ?, updated_at = CURRENT_TIMESTAMP
            WHERE device_id = ?
        """
        params = (status, last_seen or datetime.now(), device_id)
        self.execute_query(query, params)

    def get_device(self, device_id: str) -> Optional[Dict]:
        """Get device by device_id"""
        query = "SELECT * FROM devices WHERE device_id = ?"
        return self.execute_query(query, (device_id,), fetch_one=True)

    def get_device_by_ip(self, ip_address: str) -> Optional[Dict]:
        """Get device by IP address"""
        query = "SELECT * FROM devices WHERE ip_address = ?"
        return self.execute_query(query, (ip_address,), fetch_one=True)

    def get_all_devices(self) -> List[Dict]:
        """Get all devices"""
        query = "SELECT * FROM devices ORDER BY name"
        return self.execute_query(query, fetch_all=True)

    def delete_device(self, device_id: str) -> bool:
        """Delete a device and related records"""
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM device_employees WHERE device_id = ?", (device_id,))
            cursor.execute("DELETE FROM attendance_logs WHERE device_id = ?", (device_id,))
            cursor.execute("DELETE FROM devices WHERE device_id = ?", (device_id,))
            conn.commit()
            return True
        except Exception as e:
            self._log_error(f"Delete device failed: {str(e)}")
            return False
        finally:
            if conn:
                conn.close()

    # Employee operations
    def add_employee(self, employee_data: Dict[str, Any]) -> int:
        """Add or update an employee"""
        query = """
            INSERT OR REPLACE INTO employees
            (employee_id, name, card_number, privilege, password, group_id,
             user_group, department, position, phone, email, address, photo,
             updated_at, synced_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, NULL)
        """
        params = (
            employee_data.get('employee_id'),
            employee_data.get('name'),
            employee_data.get('card_number'),
            employee_data.get('privilege', 0),
            employee_data.get('password', ''),
            employee_data.get('group_id', 0),
            employee_data.get('user_group', ''),
            employee_data.get('department', ''),
            employee_data.get('position', ''),
            employee_data.get('phone', ''),
            employee_data.get('email', ''),
            employee_data.get('address', ''),
            employee_data.get('photo')
        )
        return self.execute_query(query, params)

    def get_employee(self, employee_id: str) -> Optional[Dict]:
        """Get employee by ID"""
        query = "SELECT * FROM employees WHERE employee_id = ?"
        return self.execute_query(query, (employee_id,), fetch_one=True)

    def get_all_employees(self, device_id: str = None) -> List[Dict]:
        """Get all employees, optionally filtered by device"""
        if device_id:
            query = """
                SELECT e.* FROM employees e
                JOIN device_employees de ON e.employee_id = de.employee_id
                WHERE de.device_id = ?
                ORDER BY e.name
            """
            return self.execute_query(query, (device_id,), fetch_all=True)
        else:
            query = "SELECT * FROM employees ORDER BY name"
            return self.execute_query(query, fetch_all=True)

    def delete_employee(self, employee_id: str) -> bool:
        """Delete an employee"""
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM device_employees WHERE employee_id = ?", (employee_id,))
            cursor.execute("DELETE FROM attendance_logs WHERE employee_id = ?", (employee_id,))
            cursor.execute("DELETE FROM employees WHERE employee_id = ?", (employee_id,))
            conn.commit()
            return True
        except Exception as e:
            self._log_error(f"Delete employee failed: {str(e)}")
            return False
        finally:
            if conn:
                conn.close()

    def map_employee_to_device(self, device_id: str, employee_id: str, pushed_status: str = None):
        """Map employee to device"""
        query = """
            INSERT OR REPLACE INTO device_employees (device_id, employee_id, pushed_at, pushed_status)
            VALUES (?, ?, CURRENT_TIMESTAMP, ?)
        """
        self.execute_query(query, (device_id, employee_id, pushed_status))

    # Attendance operations
    def save_attendance(self, device_id: str, employee_id: str, timestamp: datetime,
                        verification_method: int = None, status: int = 0,
                        work_code: str = None, reserved: str = None, raw_data: str = None) -> int:
        """Save attendance log"""
        query = """
            INSERT INTO attendance_logs
            (device_id, employee_id, timestamp, verification_method, status,
             work_code, reserved, raw_data, received_at, synced_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, NULL)
        """
        params = (
            device_id, employee_id, timestamp, verification_method, status,
            work_code, reserved, raw_data
        )
        return self.execute_query(query, params)

    def get_attendance_logs(self, start_date: datetime = None, end_date: datetime = None,
                           employee_id: str = None, device_id: str = None,
                           limit: int = None, offset: int = 0) -> List[Dict]:
        """Query attendance logs with filters"""
        query = """
            SELECT a.*, e.name as employee_name, d.name as device_name
            FROM attendance_logs a
            LEFT JOIN employees e ON a.employee_id = e.employee_id
            LEFT JOIN devices d ON a.device_id = d.device_id
            WHERE 1=1
        """
        params = []

        if start_date:
            query += " AND a.timestamp >= ?"
            params.append(start_date)
        if end_date:
            query += " AND a.timestamp <= ?"
            params.append(end_date)
        if employee_id:
            query += " AND a.employee_id = ?"
            params.append(employee_id)
        if device_id:
            query += " AND a.device_id = ?"
            params.append(device_id)

        query += " ORDER BY a.timestamp DESC"

        if limit:
            query += " LIMIT ? OFFSET ?"
            params.extend([limit, offset])

        return self.execute_query(query, tuple(params), fetch_all=True)

    def count_attendance_logs(self, start_date: datetime = None, end_date: datetime = None,
                            employee_id: str = None, device_id: str = None) -> int:
        """Count attendance logs with filters"""
        query = "SELECT COUNT(*) as count FROM attendance_logs a WHERE 1=1"
        params = []

        if start_date:
            query += " AND a.timestamp >= ?"
            params.append(start_date)
        if end_date:
            query += " AND a.timestamp <= ?"
            params.append(end_date)
        if employee_id:
            query += " AND a.employee_id = ?"
            params.append(employee_id)
        if device_id:
            query += " AND a.device_id = ?"
            params.append(device_id)

        result = self.execute_query(query, tuple(params), fetch_one=True)
        return result['count'] if result else 0

    def mark_attendance_synced(self, log_id: int):
        """Mark attendance log as synced"""
        query = "UPDATE attendance_logs SET synced_at = CURRENT_TIMESTAMP WHERE id = ?"
        self.execute_query(query, (log_id,))

    def get_unsynced_attendance(self, limit: int = 100) -> List[Dict]:
        """Get attendance logs that haven't been synced yet"""
        query = """
            SELECT * FROM attendance_logs
            WHERE synced_at IS NULL
            ORDER BY received_at ASC
            LIMIT ?
        """
        return self.execute_query(query, (limit,), fetch_all=True)

    # Sync queue operations
    def add_to_sync_queue(self, operation: str, table_name: str, record_id: str, data: str):
        """Add item to sync queue"""
        query = """
            INSERT INTO sync_queue (operation, table_name, record_id, data, status)
            VALUES (?, ?, ?, ?, 'pending')
        """
        self.execute_query(query, (operation, table_name, record_id, data))

    def get_pending_sync_items(self, limit: int = None) -> List[Dict]:
        """Get pending sync queue items"""
        query = """
            SELECT * FROM sync_queue
            WHERE status = 'pending'
            ORDER BY created_at ASC
        """
        if limit:
            query += f" LIMIT {limit}"
        return self.execute_query(query, fetch_all=True)

    def update_sync_item_status(self, item_id: int, status: str, error: str = None):
        """Update sync queue item status"""
        query = """
            UPDATE sync_queue
            SET status = ?, last_error = ?, attempted_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """
        self.execute_query(query, (status, error, item_id))

    def increment_sync_retry(self, item_id: int) -> int:
        """Increment retry count and return new count"""
        query = """
            UPDATE sync_queue
            SET retry_count = retry_count + 1
            WHERE id = ?
        """
        self.execute_query(query, (item_id,))

        # Get new retry count
        result = self.execute_query("SELECT retry_count FROM sync_queue WHERE id = ?", (item_id,), fetch_one=True)
        return result['retry_count'] if result else 0

    # Settings operations
    def get_setting(self, key: str, default: Any = None) -> Any:
        """Get setting value"""
        query = "SELECT value FROM settings WHERE key = ?"
        result = self.execute_query(query, (key,), fetch_one=True)
        return result['value'] if result else default

    def set_setting(self, key: str, value: Any, description: str = None):
        """Set setting value"""
        query = """
            INSERT OR REPLACE INTO settings (key, value, description, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        """
        self.execute_query(query, (key, str(value), description))

    # System logs
    def log_system(self, level: str, component: str, message: str):
        """Write system log"""
        query = "INSERT INTO system_logs (level, component, message) VALUES (?, ?, ?)"
        self.execute_query(query, (level, component, message))

    def get_system_logs(self, level: str = None, limit: int = 1000) -> List[Dict]:
        """Get system logs"""
        query = "SELECT * FROM system_logs"
        params = []

        if level:
            query += " WHERE level = ?"
            params.append(level)

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        return self.execute_query(query, tuple(params), fetch_all=True)

    # Backup history
    def add_backup_record(self, backup_file: str, backup_type: str, size_bytes: int, status: str = 'success'):
        """Record backup operation"""
        query = """
            INSERT INTO backup_history (backup_file, backup_type, size_bytes, status, created_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """
        self.execute_query(query, (backup_file, backup_type, size_bytes, status))

    def get_backup_history(self, limit: int = 50) -> List[Dict]:
        """Get backup history"""
        query = "SELECT * FROM backup_history ORDER BY created_at DESC LIMIT ?"
        return self.execute_query(query, (limit,), fetch_all=True)

    def mark_backup_restored(self, backup_id: int):
        """Mark backup as restored"""
        query = "UPDATE backup_history SET restored_at = CURRENT_TIMESTAMP WHERE id = ?"
        self.execute_query(query, (backup_id,))

    # Maintenance
    def vacuum(self):
        """Optimize database"""
        conn = None
        try:
            conn = self.get_connection()
            conn.execute("VACUUM")
            conn.commit()
            self._log_info("Database vacuum completed")
        except Exception as e:
            self._log_error(f"Database vacuum failed: {str(e)}")
        finally:
            if conn:
                conn.close()

    def cleanup_old_logs(self, days: int = 30):
        """Clean up old system logs"""
        query = "DELETE FROM system_logs WHERE timestamp < datetime('now', '-' || ? || ' days')"
        self.execute_query(query, (days,))

    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        stats = {}

        # Device counts
        device_stats = self.execute_query(
            "SELECT COUNT(*) as total, COUNT(CASE WHEN status = 'connected' THEN 1 END) as online FROM devices",
            fetch_one=True
        )
        stats['devices_total'] = device_stats['total']
        stats['devices_online'] = device_stats['online']

        # Employee counts
        emp_stats = self.execute_query(
            "SELECT COUNT(*) as total FROM employees",
            fetch_one=True
        )
        stats['employees_total'] = emp_stats['total']

        # Attendance counts
        att_stats = self.execute_query(
            "SELECT COUNT(*) as total FROM attendance_logs",
            fetch_one=True
        )
        stats['attendance_total'] = att_stats['total']

        # Today's attendance
        today = datetime.now().strftime('%Y-%m-%d')
        today_stats = self.execute_query(
            "SELECT COUNT(*) as total FROM attendance_logs WHERE date(timestamp) = ?",
            (today,),
            fetch_one=True
        )
        stats['attendance_today'] = today_stats['total']

        # Sync queue count
        sync_stats = self.execute_query(
            "SELECT COUNT(*) as total FROM sync_queue WHERE status = 'pending'",
            fetch_one=True
        )
        stats['sync_pending'] = sync_stats['total']

        return stats
