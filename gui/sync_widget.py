from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QPushButton, QLabel, QLineEdit, QCheckBox,
                             QSpinBox, QTableWidget, QTableWidgetItem,
                             QHeaderView, QProgressBar, QMessageBox, QTextEdit,
                             QFormLayout)
from PyQt5.QtCore import Qt, QTimer

from sync.cloud_sync import CloudSync
from utils.backup_manager import BackupManager
from utils.logger import get_logger


class SyncWidget(QWidget):
    """Cloud synchronization widget"""

    def __init__(self, cloud_sync: CloudSync):
        super().__init__()
        self.cloud_sync = cloud_sync
        self.logger = get_logger()

        self.setup_ui()
        self.refresh_status()

        # Status update timer
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_status)
        self.timer.start(2000)

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Connection group
        conn_group = QGroupBox("Cloud Connection")
        conn_layout = QFormLayout(conn_group)

        self.lbl_connection_status = QLabel("Disconnected")
        self.lbl_connection_status.setStyleSheet("color: red; font-weight: bold;")
        conn_layout.addRow("Status:", self.lbl_connection_status)

        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("https://your-server.com/api")
        conn_layout.addRow("Endpoint:", self.url_edit)

        self.key_edit = QLineEdit()
        self.key_edit.setPlaceholderText("API Key")
        self.key_edit.setEchoMode(QLineEdit.Password)
        conn_layout.addRow("API Key:", self.key_edit)

        self.btn_connect = QPushButton("Connect")
        self.btn_disconnect = QPushButton("Disconnect")
        self.btn_disconnect.setEnabled(False)
        self.btn_test = QPushButton("Test Connection")

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(self.btn_connect)
        btn_layout.addWidget(self.btn_disconnect)
        btn_layout.addWidget(self.btn_test)
        conn_layout.addRow("", btn_layout)

        layout.addWidget(conn_group)

        # Sync control group
        control_group = QGroupBox("Synchronization")
        control_layout = QVBoxLayout(control_group)

        # Auto-sync
        auto_layout = QHBoxLayout()
        self.cb_auto_sync = QCheckBox("Auto-sync every")
        self.spin_interval = QSpinBox()
        self.spin_interval.setRange(1, 1440)
        self.spin_interval.setValue(30)
        self.spin_interval.setSuffix(" minutes")
        self.btn_sync_now = QPushButton("Sync Now")
        self.btn_sync_now.setMinimumWidth(120)

        auto_layout.addWidget(self.cb_auto_sync)
        auto_layout.addWidget(self.spin_interval)
        auto_layout.addStretch()
        auto_layout.addWidget(self.btn_sync_now)
        control_layout.addLayout(auto_layout)

        # Progress
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        control_layout.addWidget(self.progress)

        # Status
        self.lbl_sync_status = QLabel("Idle")
        control_layout.addWidget(self.lbl_sync_status)

        layout.addWidget(control_group)

        # Statistics group
        stats_group = QGroupBox("Statistics")
        stats_layout = QVBoxLayout(stats_group)

        stats_grid = QHBoxLayout()
        self.lbl_queued = QLabel("Pending: 0")
        self.lbl_attendance = QLabel("Unsynced Attendance: 0")
        self.lbl_employees = QLabel("Unsynced Employees: 0")
        self.lbl_last_sync = QLabel("Last sync: Never")
        stats_grid.addWidget(self.lbl_queued)
        stats_grid.addWidget(self.lbl_attendance)
        stats_grid.addWidget(self.lbl_employees)
        stats_grid.addStretch()
        stats_layout.addLayout(stats_grid)
        stats_layout.addWidget(self.lbl_last_sync)

        layout.addWidget(stats_group)

        # Sync history table
        history_group = QGroupBox("Recent Sync Activity")
        history_layout = QVBoxLayout(history_group)

        self.history_table = QTableWidget()
        self.history_table.setColumnCount(4)
        self.history_table.setHorizontalHeaderLabels(["Time", "Operation", "Items", "Status"])
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setMaximumHeight(150)
        history_layout.addWidget(self.history_table)

        layout.addWidget(history_group)

        # Connect signals
        self.btn_connect.clicked.connect(self.connect_cloud)
        self.btn_disconnect.clicked.connect(self.disconnect_cloud)
        self.btn_test.clicked.connect(self.test_connection)
        self.cb_auto_sync.toggled.connect(self.toggle_auto_sync)
        self.spin_interval.valueChanged.connect(self.update_auto_sync_interval)
        self.btn_sync_now.clicked.connect(self.sync_now)

        # Cloud sync signals
        self.cloud_sync.connection_changed.connect(self.on_connection_changed)
        self.cloud_sync.sync_started.connect(self.on_sync_started)
        self.cloud_sync.sync_completed.connect(self.on_sync_completed)
        self.cloud_sync.error_occurred.connect(self.on_error)

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Connection group
        conn_group = QGroupBox("Cloud Connection")
        conn_layout = QFormLayout(conn_group)

        self.lbl_connection_status = QLabel("Disconnected")
        self.lbl_connection_status.setStyleSheet("color: red; font-weight: bold;")
        conn_layout.addRow("Status:", self.lbl_connection_status)

        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("https://your-server.com/api")
        conn_layout.addRow("Endpoint:", self.url_edit)

        self.key_edit = QLineEdit()
        self.key_edit.setPlaceholderText("API Key")
        self.key_edit.setEchoMode(QLineEdit.Password)
        conn_layout.addRow("API Key:", self.key_edit)

        btn_layout = QHBoxLayout()
        self.btn_connect = QPushButton("Connect")
        self.btn_disconnect = QPushButton("Disconnect")
        self.btn_disconnect.setEnabled(False)
        self.btn_test = QPushButton("Test")
        btn_layout.addWidget(self.btn_connect)
        btn_layout.addWidget(self.btn_disconnect)
        btn_layout.addWidget(self.btn_test)
        conn_layout.addRow("", btn_layout)

        layout.addWidget(conn_group)

        # Sync control
        control_group = QGroupBox("Synchronization")
        control_layout = QVBoxLayout(control_group)

        auto_layout = QHBoxLayout()
        self.cb_auto_sync = QCheckBox("Auto-sync every")
        self.spin_interval = QSpinBox()
        self.spin_interval.setRange(1, 1440)
        self.spin_interval.setValue(30)
        self.spin_interval.setSuffix(" min")
        self.btn_sync_now = QPushButton("Sync Now")
        self.btn_sync_now.setMinimumWidth(100)

        auto_layout.addWidget(self.cb_auto_sync)
        auto_layout.addWidget(self.spin_interval)
        auto_layout.addStretch()
        auto_layout.addWidget(self.btn_sync_now)
        control_layout.addLayout(auto_layout)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        control_layout.addWidget(self.progress)

        self.lbl_status = QLabel("Status: Idle")
        control_layout.addWidget(self.lbl_status)

        layout.addWidget(control_group)

        # Stats
        stats_group = QGroupBox("Statistics")
        stats_layout = QHBoxLayout(stats_group)

        self.lbl_queued = QLabel("Queued: 0")
        self.lbl_attendance = QLabel("Unsynced Att: 0")
        self.lbl_employees = QLabel("Unsynced Emp: 0")
        self.lbl_last_sync = QLabel("Last sync: Never")

        stats_layout.addWidget(self.lbl_queued)
        stats_layout.addWidget(self.lbl_attendance)
        stats_layout.addWidget(self.lbl_employees)
        stats_layout.addStretch()
        stats_layout.addWidget(self.lbl_last_sync)

        layout.addWidget(stats_group)

        # Recent activity
        activity_group = QGroupBox("Recent Activity")
        activity_layout = QVBoxLayout(activity_group)

        self.activity_table = QTableWidget()
        self.activity_table.setColumnCount(4)
        self.activity_table.setHorizontalHeaderLabels(["Time", "Type", "Items", "Status"])
        self.activity_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.activity_table.verticalHeader().setVisible(False)
        self.activity_table.setMaximumHeight(200)
        activity_layout.addWidget(self.activity_table)

        layout.addWidget(activity_group)

        # Connect signals
        self.btn_connect.clicked.connect(self.connect_cloud)
        self.btn_disconnect.clicked.connect(self.disconnect_cloud)
        self.btn_test.clicked.connect(self.test_connection)
        self.cb_auto_sync.toggled.connect(self.toggle_auto_sync)
        self.spin_interval.valueChanged.connect(self.update_auto_sync_interval)
        self.btn_sync_now.clicked.connect(self.sync_now)

        self.cloud_sync.connection_changed.connect(self.on_connection_changed)
        self.cloud_sync.sync_started.connect(self.on_sync_started)
        self.cloud_sync.sync_completed.connect(self.on_sync_completed)
        self.cloud_sync.error_occurred.connect(self.on_error)
        self.cloud_sync.employee_uploaded.connect(self.add_activity_row)
        self.cloud_sync.attendance_uploaded.connect(self.add_activity_row)

    def refresh_status(self):
        """Refresh status display"""
        status = self.cloud_sync.get_sync_status()

        if status['connected']:
            self.lbl_connection_status.setText("Connected")
            self.lbl_connection_status.setStyleSheet("color: green; font-weight: bold;")
        else:
            self.lbl_connection_status.setText("Disconnected")
            self.lbl_connection_status.setStyleSheet("color: red; font-weight: bold;")

        self.lbl_queued.setText(f"Queued: {status['pending_items']}")
        self.lbl_attendance.setText(f"Unsynced Att: {status['unsynced_attendance']}")
        self.lbl_employees.setText(f"Unsynced Emp: {status['unsynced_employees']}")

        if status['last_sync']:
            self.lbl_last_sync.setText(f"Last sync: {status['last_sync'][:19]}")

        # Update button states
        connected = self.cloud_sync.is_connected()
        self.btn_disconnect.setEnabled(connected)
        self.btn_sync_now.setEnabled(connected)

    def connect_cloud(self):
        """Connect to cloud server"""
        endpoint = self.url_edit.text().strip()
        api_key = self.key_edit.text().strip()

        if not endpoint:
            QMessageBox.warning(self, "Error", "Please enter endpoint URL.")
            return

        if not api_key:
            QMessageBox.warning(self, "Error", "Please enter API key.")
            return

        success, message = self.cloud_sync.connect(endpoint, api_key)
        if success:
            QMessageBox.information(self, "Success", "Connected to cloud server.")
        else:
            QMessageBox.critical(self, "Error", f"Connection failed:\n{message}")

    def disconnect_cloud(self):
        """Disconnect from cloud"""
        self.cloud_sync.disconnect()

    def test_connection(self):
        """Test cloud connection"""
        endpoint = self.url_edit.text().strip()
        api_key = self.key_edit.text().strip()

        if not endpoint or not api_key:
            QMessageBox.warning(self, "Error", "Please enter endpoint and API key.")
            return

        from PyQt5.QtWidgets import QApplication
        QApplication.setOverrideCursor(Qt.WaitCursor)
        self.cloud_sync.connect(endpoint, api_key)
        QApplication.restoreOverrideCursor()

    def toggle_auto_sync(self, checked: bool):
        """Toggle auto-sync"""
        interval = self.spin_interval.value()
        self.cloud_sync.set_auto_sync(checked, interval)

    def update_auto_sync_interval(self, value: int):
        """Update auto-sync interval"""
        if self.cb_auto_sync.isChecked():
            self.cloud_sync.set_auto_sync(True, value)

    def sync_now(self):
        """Start sync"""
        # Would be handled by main window
        # Just emit signal for now
        self.on_sync_started()

    def on_connection_changed(self, connected: bool):
        self.refresh_status()
        if connected:
            endpoint = self.cloud_sync.api_endpoint
            self.url_edit.setText(endpoint)
            # Don't show API key for security

    def on_sync_started(self):
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)  # Indeterminate
        self.lbl_status.setText("Status: Syncing...")

    def on_sync_completed(self, success: bool, message: str):
        self.progress.setVisible(False)
        self.lbl_status.setText("Status: Idle" if success else f"Status: Error - {message}")
        self.add_activity_row({
            'timestamp': '',
            'type': 'Sync',
            'items': '',
            'status': 'Completed' if success else 'Failed'
        })

    def add_activity_row(self, data: dict):
        """Add row to activity table"""
        row = self.activity_table.rowCount()
        self.activity_table.insertRow(row)

        self.activity_table.setItem(row, 0, QTableWidgetItem(data.get('timestamp', '')))
        self.activity_table.setItem(row, 1, QTableWidgetItem(data.get('type', '')))
        self.activity_table.setItem(row, 2, QTableWidgetItem(str(data.get('items', ''))))
        status_item = QTableWidgetItem(data.get('status', ''))
        if data.get('status') == 'Completed' or data.get('status') == 'Success':
            status_item.setForeground(Qt.green)
        elif data.get('status') == 'Failed' or data.get('status') == 'Error':
            status_item.setForeground(Qt.red)
        self.activity_table.setItem(row, 3, status_item)

        # Keep only last 50 rows
        while self.activity_table.rowCount() > 50:
            self.activity_table.removeRow(0)

    def on_error(self, error: str):
        QMessageBox.warning(self, "Sync Error", error)
