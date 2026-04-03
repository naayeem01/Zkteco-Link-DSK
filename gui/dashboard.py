from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QLabel, QTableWidget, QTableWidgetItem, QHeaderView,
                             QPushButton)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QColor
from datetime import datetime

from database.manager import DatabaseManager
from workers.device_worker import DeviceWorker
from utils.helpers import format_datetime, format_file_size
from utils.logger import get_logger


class DashboardWidget(QWidget):
    """Dashboard showing overview statistics"""

    def __init__(self, db_manager: DatabaseManager, device_worker: DeviceWorker = None):
        super().__init__()
        self.db = db_manager
        self.device_worker = device_worker
        self.logger = get_logger()

        self.setup_ui()
        self.refresh()

        # Auto refresh timer
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_stats)
        self.timer.start(5000)  # Refresh every 5 seconds

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Statistics row
        stats_layout = QHBoxLayout()

        self.devices_box = self.create_stat_box("Devices", "0", "Online: 0")
        stats_layout.addWidget(self.devices_box)

        self.employees_box = self.create_stat_box("Employees", "0", "Synced: 0")
        stats_layout.addWidget(self.employees_box)

        self.attendance_box = self.create_stat_box("Today's Attendance", "0", "Total: 0")
        stats_layout.addWidget(self.attendance_box)

        self.sync_box = self.create_stat_box("Sync Status", "Idle", "Queue: 0")
        stats_layout.addWidget(self.sync_box)

        layout.addLayout(stats_layout)

        # Recent activity table
        activity_group = QGroupBox("Recent Activity")
        activity_layout = QVBoxLayout(activity_group)

        self.activity_table = QTableWidget()
        self.activity_table.setColumnCount(4)
        self.activity_table.setHorizontalHeaderLabels(["Time", "Device", "Event", "Details"])
        self.activity_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.activity_table.verticalHeader().setVisible(False)
        self.activity_table.setAlternatingRowColors(True)
        self.activity_table.setEditTriggers(QTableWidget.NoEditTriggers)
        activity_layout.addWidget(self.activity_table)

        layout.addWidget(activity_group)

        # Quick actions
        actions_layout = QHBoxLayout()
        actions_layout.addWidget(QLabel("Quick Actions:"))
        from PyQt5.QtWidgets import QPushButton
        self.btn_sync = QPushButton("Sync Now")
        self.btn_backup = QPushButton("Backup Now")
        actions_layout.addWidget(self.btn_sync)
        actions_layout.addWidget(self.btn_backup)
        actions_layout.addStretch()
        layout.addLayout(actions_layout)

    def create_stat_box(self, title: str, main_value: str, sub_value: str) -> QGroupBox:
        """Create statistics display box"""
        box = QGroupBox(title)
        layout = QVBoxLayout(box)

        main_label = QLabel(main_value)
        main_label.setObjectName("value")
        main_label.setAlignment(Qt.AlignCenter)
        main_font = QFont()
        main_font.setPointSize(24)
        main_font.setBold(True)
        main_label.setFont(main_font)

        sub_label = QLabel(sub_value)
        sub_label.setObjectName("sub")
        sub_label.setAlignment(Qt.AlignCenter)
        sub_font = QFont()
        sub_font.setPointSize(10)
        sub_label.setFont(sub_font)

        layout.addWidget(main_label)
        layout.addWidget(sub_label)

        return box

    def refresh(self):
        """Refresh all statistics"""
        self.refresh_stats()
        self.refresh_activity()

    def refresh_stats(self):
        """Refresh statistics"""
        try:
            stats = self.db.get_statistics()

            # Update devices
            devices_total = stats.get('devices_total', 0)
            devices_online = stats.get('devices_online', 0)
            self.devices_box.setTitle(f"Devices ({devices_total})")
            main_label = self.devices_box.findChild(QLabel, "value")
            if main_label:
                main_label.setText(str(devices_online))
            sub_label = self.devices_box.findChild(QLabel, "sub")
            if sub_label:
                sub_label.setText(f"Online: {devices_online} / Total: {devices_total}")

            # Update employees
            employees_total = stats.get('employees_total', 0)
            synced_q = self.db.execute_query(
                "SELECT COUNT(*) as count FROM employees WHERE synced_at IS NOT NULL",
                fetch_one=True
            )
            employees_synced = synced_q['count'] if synced_q else 0
            self.employees_box.setTitle(f"Employees ({employees_total})")
            main_label = self.employees_box.findChild(QLabel, "value")
            if main_label:
                main_label.setText(str(employees_total))
            sub_label = self.employees_box.findChild(QLabel, "sub")
            if sub_label:
                sub_label.setText(f"Synced: {employees_synced}")

            # Update attendance
            attendance_today = stats.get('attendance_today', 0)
            attendance_total = stats.get('attendance_total', 0)
            self.attendance_box.setTitle("Today")
            main_label = self.attendance_box.findChild(QLabel, "value")
            if main_label:
                main_label.setText(str(attendance_today))
            sub_label = self.attendance_box.findChild(QLabel, "sub")
            if sub_label:
                sub_label.setText(f"Total: {attendance_total:,}")

            # Update sync
            sync_pending = stats.get('sync_pending', 0)
            self.sync_box.setTitle("Cloud Sync")
            main_label = self.sync_box.findChild(QLabel, "value")
            if main_label:
                main_label.setText("Active" if self.device_worker and self.device_worker.isRunning() else "Stopped")
            sub_label = self.sync_box.findChild(QLabel, "sub")
            if sub_label:
                sub_label.setText(f"Pending: {sync_pending}")

        except Exception as e:
            self.logger.error(f"Dashboard refresh failed: {e}")

    def refresh_activity(self):
        """Refresh recent activity table"""
        try:
            # Get recent logs
            logs = self.db.get_system_logs(limit=50)

            self.activity_table.setRowCount(len(logs))
            for row, log in enumerate(logs):
                # Time
                time_item = QTableWidgetItem(format_datetime(
                    log['timestamp'] if isinstance(log['timestamp'], datetime) else datetime.now()
                ))
                self.activity_table.setItem(row, 0, time_item)

                # Component
                comp_item = QTableWidgetItem(log['component'])
                self.activity_table.setItem(row, 1, comp_item)

                # Level
                level_item = QTableWidgetItem(log['level'])
                if log['level'] == 'ERROR':
                    level_item.setForeground(QColor('#ff6b6b'))
                elif log['level'] == 'WARNING':
                    level_item.setForeground(QColor('#ffd93d'))
                else:
                    level_item.setForeground(QColor('#6bcb77'))
                self.activity_table.setItem(row, 2, level_item)

                # Message
                msg_item = QTableWidgetItem(log['message'][:100])
                self.activity_table.setItem(row, 3, msg_item)

            self.activity_table.resizeRowsToContents()
        except Exception as e:
            self.logger.error(f"Activity refresh failed: {e}")
