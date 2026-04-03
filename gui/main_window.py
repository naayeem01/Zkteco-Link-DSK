import sys
import os
from PyQt5.QtWidgets import (QMainWindow, QTabWidget, QStatusBar, QMenuBar,
                             QMenu, QAction, QSystemTrayIcon, QMessageBox,
                             QApplication, QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QLabel, QDialog, QFormLayout,
                             QLineEdit, QDialogButtonBox, QMessageBox)
from PyQt5.QtCore import Qt, QTimer, QSettings, pyqtSignal, QObject
from PyQt5.QtGui import QIcon, QFont

from utils.config import ConfigManager
from database.manager import DatabaseManager
from server.adms_server import ADMSServer
from sync.cloud_sync import CloudSync
from utils.backup_manager import BackupManager
from workers.device_worker import DeviceWorker
from workers.sync_worker import SyncWorker
from workers.monitor_worker import MonitorWorker
from utils.logger import get_logger

from .dashboard import DashboardWidget
from .device_widget import DeviceWidget
from .employee_widget import EmployeeWidget
from .attendance_widget import AttendanceWidget
from .monitoring_widget import MonitoringWidget
from .sync_widget import SyncWidget
from .testing_widget import TestingWidget


class MainWindow(QMainWindow):
    """Main application window"""

    def __init__(self):
        super().__init__()
        self.logger = get_logger()
        self.logger.info("Initializing MainWindow...")

        # Load config
        self.config = ConfigManager()
        self.db = DatabaseManager()

        # Initialize components
        self._init_components()

        # Setup UI
        self._init_ui()
        self._load_settings()

        # Start services based on config
        if self.config.get_boolean('server', 'autostart', True):
            QTimer.singleShot(100, self._start_server)

        if self.config.get_boolean('cloud', 'auto_connect', False):
            QTimer.singleShot(200, self._auto_connect_cloud)

        # System tray
        self._setup_tray()

        self.status_bar.showMessage("Ready", 5000)
        self.logger.info("MainWindow initialized")

    def _init_components(self):
        """Initialize backend components"""
        # ADMS Server
        self.server = None
        self.device_worker = DeviceWorker(
            host=self.config.get('server', 'host', '0.0.0.0'),
            port=self.config.get_int('server', 'port', 4370),
            db_manager=self.db
        )

        # Cloud Sync
        endpoint = self.config.get('cloud', 'api_endpoint', '')
        api_key = self.config.get('cloud', 'api_key', '')
        self.cloud_sync = CloudSync(self.db, endpoint, api_key)

        # Backup Manager
        backup_dir = self.config.get('backup', 'backup_dir', 'backups/')
        retention = self.config.get_int('backup', 'retention_days', 30)
        compress = self.config.get_boolean('backup', 'compress_backups', True)
        self.backup_manager = BackupManager(
            db_path=self.config.get('database', 'path', 'data/zkteco.db'),
            backup_dir=backup_dir,
            retention_days=retention,
            compress=compress
        )

        # Connect backup to cloud sync
        self.cloud_sync.set_backup_manager(self.backup_manager)

        # Monitor worker
        self.monitor_worker = MonitorWorker(self.db)
        self.monitor_worker.set_server(self.device_worker.server if self.device_worker else None)

        # Sync worker
        self.sync_worker = None

        # Connect signals
        self._connect_signals()

    def _connect_signals(self):
        """Connect component signals"""
        # Device worker
        self.device_worker.server_started.connect(self._on_server_started)
        self.device_worker.server_stopped.connect(self._on_server_stopped)
        self.device_worker.server_error.connect(self._on_server_error)
        self.device_worker.device_connected.connect(self._on_device_connected)
        self.device_worker.device_disconnected.connect(self._on_device_disconnected)
        self.device_worker.data_received.connect(self._on_device_data)

        # Cloud sync
        self.cloud_sync.connection_changed.connect(self._on_cloud_connection_changed)
        self.cloud_sync.sync_started.connect(self._on_sync_started)
        self.cloud_sync.sync_completed.connect(self._on_sync_completed)
        self.cloud_sync.error_occurred.connect(self._on_sync_error)

        # Monitor worker
        self.monitor_worker.event_detected.connect(self._on_monitor_event)
        self.monitor_worker.log_received.connect(self._on_log_received)

    def _init_ui(self):
        """Initialize user interface"""
        self.setWindowTitle("ZKTeco ADMS Manager")
        self.setGeometry(100, 100,
                         self.config.get_int('application', 'window_width', 1200),
                         self.config.get_int('application', 'window_height', 800))

        # Apply stylesheet
        self._apply_stylesheet()

        # Central widget
        central = QTabWidget()
        self.setCentralWidget(central)

        # Create tabs
        self.dashboard = DashboardWidget(self.db, self.device_worker)
        self.device_widget = DeviceWidget(self.db, self.device_worker)
        self.employee_widget = EmployeeWidget(self.db)
        self.attendance_widget = AttendanceWidget(self.db)
        self.monitoring_widget = MonitoringWidget()
        self.sync_widget = SyncWidget(self.cloud_sync)
        self.testing_widget = TestingWidget(self.device_worker, self.db)

        # Add tabs
        central.addTab(self.dashboard, "Dashboard")
        central.addTab(self.device_widget, "Devices")
        central.addTab(self.employee_widget, "Employees")
        central.addTab(self.attendance_widget, "Attendance")
        central.addTab(self.monitoring_widget, "Live Monitor")
        central.addTab(self.sync_widget, "Cloud Sync")
        central.addTab(self.testing_widget, "Testing")

        # Connect tab change to refresh data
        central.currentChanged.connect(self._on_tab_changed)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self.status_server = QLabel("ADMS Server: Stopped")
        self.status_devices = QLabel("Devices: 0")
        self.status_cloud = QLabel("Cloud: Disconnected")
        self.status_sync = QLabel("Sync: Idle")

        self.status_bar.addPermanentWidget(self.status_server)
        self.status_bar.addPermanentWidget(self.status_devices)
        self.status_bar.addPermanentWidget(self.status_cloud)
        self.status_bar.addPermanentWidget(self.status_sync)

        # Menu bar
        self._create_menus()

    def _create_menus(self):
        """Create menu bar"""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        backup_action = QAction("&Backup Database...", self)
        backup_action.triggered.connect(self._on_backup_clicked)
        file_menu.addAction(backup_action)

        restore_action = QAction("&Restore Backup...", self)
        restore_action.triggered.connect(self._on_restore_clicked)
        file_menu.addAction(restore_action)

        file_menu.addSeparator()

        settings_action = QAction("&Settings", self)
        settings_action.triggered.connect(self._on_settings_clicked)
        file_menu.addAction(settings_action)

        file_menu.addSeparator()

        exit_action = QAction("E&xit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # View menu
        view_menu = menubar.addMenu("&View")

        refresh_action = QAction("&Refresh", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self._refresh_current_tab)
        view_menu.addAction(refresh_action)

        # Tools menu
        tools_menu = menubar.addMenu("&Tools")

        start_server_action = QAction("Start &ADMS Server", self)
        start_server_action.triggered.connect(self._start_server)
        tools_menu.addAction(start_server_action)

        stop_server_action = QAction("Stop ADMS Server", self)
        stop_server_action.triggered.connect(self._stop_server)
        tools_menu.addAction(stop_server_action)

        tools_menu.addSeparator()

        connect_cloud_action = QAction("Connect &Cloud", self)
        connect_cloud_action.triggered.connect(self._connect_cloud_dialog)
        tools_menu.addAction(connect_cloud_action)

        sync_now_action = QAction("Sync &Now", self)
        sync_now_action.triggered.connect(self._sync_now)
        tools_menu.addAction(sync_now_action)

        tools_menu.addSeparator()

        vacuum_action = QAction("&Optimize Database", self)
        vacuum_action.triggered.connect(self._vacuum_database)
        tools_menu.addAction(vacuum_action)

        # Help menu
        help_menu = menubar.addMenu("&Help")

        about_action = QAction("&About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _setup_tray(self):
        """Setup system tray icon"""
        # This is optional - would need an icon file
        self.tray_icon = None  # Placeholder
        # Would create: self.tray_icon = QSystemTrayIcon(QIcon('icon.png'), self)

    def _apply_stylesheet(self):
        """Apply application stylesheet"""
        theme = self.config.get('application', 'theme', 'dark')

        if theme == 'dark':
            stylesheet = self._get_dark_stylesheet()
        else:
            stylesheet = self._get_light_stylesheet()

        self.setStyleSheet(stylesheet)

    def _get_dark_stylesheet(self) -> str:
        """Get dark theme stylesheet"""
        return """
        QMainWindow {
            background-color: #2b2b2b;
            color: #ffffff;
        }
        QTabWidget::pane {
            border: 1px solid #444;
            background: #2b2b2b;
        }
        QTabWidget::tab-bar {
            alignment: left;
        }
        QTabBar::tab {
            background: #3c3c3c;
            color: #aaa;
            padding: 8px 16px;
            margin: 2px;
        }
        QTabBar::tab:selected {
            background: #505050;
            color: #fff;
        }
        QTabBar::tab:hover {
            background: #454545;
        }
        QStatusBar {
            background: #333;
            color: #aaa;
        }
        QMenuBar {
            background: #333;
            color: #aaa;
        }
        QMenuBar::item:selected {
            background: #454545;
        }
        QMenu {
            background: #3c3c3c;
            color: #aaa;
        }
        QMenu::item:selected {
            background: #505050;
        }
        QTableWidget {
            gridline-color: #444;
            selection-background-color: #0057b8;
        }
        QTableWidget::item {
            padding: 4px;
        }
        QHeaderView::section {
            background: #333;
            color: #aaa;
            padding: 4px;
            border: 1px solid #444;
        }
        QPushButton {
            background: #444;
            color: #fff;
            border: 1px solid #555;
            padding: 6px 12px;
            border-radius: 4px;
        }
        QPushButton:hover {
            background: #555;
        }
        QPushButton:pressed {
            background: #333;
        }
        QLineEdit, QComboBox, QDateEdit {
            background: #3c3c3c;
            color: #fff;
            border: 1px solid #555;
            padding: 4px;
        }
        QGroupBox {
            border: 1px solid #444;
            border-radius: 4px;
            margin-top: 10px;
            padding-top: 10px;
            font-weight: bold;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px 0 5px;
        }
        """

    def _get_light_stylesheet(self) -> str:
        """Get light theme stylesheet"""
        return """
        QMainWindow {
            background-color: #f0f0f0;
            color: #000;
        }
        QTabWidget::pane {
            border: 1px solid #ccc;
            background: #fff;
        }
        QTabBar::tab {
            background: #e0e0e0;
            color: #333;
            padding: 8px 16px;
            margin: 2px;
        }
        QTabBar::tab:selected {
            background: #fff;
            color: #000;
            border-bottom: 2px solid #0078d7;
        }
        QStatusBar {
            background: #e0e0e0;
        }
        QPushButton {
            background: #0078d7;
            color: #fff;
            border: none;
            padding: 6px 12px;
            border-radius: 4px;
        }
        QPushButton:hover {
            background: #106ebe;
        }
        """

    def _load_settings(self):
        """Load window settings"""
        geometry = self.config.get('application', 'window_geometry', '1200,800')
        try:
            width, height = map(int, geometry.split(','))
            self.resize(width, height)
        except:
            self.resize(1200, 800)

    def _save_settings(self):
        """Save window settings"""
        geo = f"{self.width()},{self.height()}"
        self.config.set('application', 'window_geometry', geo)
        self.config.save()

    def _start_server(self):
        """Start ADMS server"""
        host = self.config.get('server', 'host', '0.0.0.0')
        port = self.config.get_int('server', 'port', 4370)

        self.device_worker.host = host
        self.device_worker.port = port
        self.device_worker.start()

        self.monitor_worker.set_server(self.device_worker.server)
        self.monitor_worker.start()

    def _stop_server(self):
        """Stop ADMS server"""
        self.monitor_worker.stop()
        self.device_worker.stop()
        self.device_worker.wait()
        self.monitor_worker.wait()

    def _auto_connect_cloud(self):
        """Auto-connect cloud if configured"""
        endpoint = self.config.get('cloud', 'api_endpoint', '')
        api_key = self.config.get('cloud', 'api_key', '')

        if endpoint and api_key:
            success, message = self.cloud_sync.connect(endpoint, api_key)
            if success:
                self.logger.info("Auto-connected to cloud")
            else:
                self.logger.warning(f"Auto-connect failed: {message}")

    def _connect_cloud_dialog(self):
        """Show cloud connection dialog"""
        dialog = CloudConnectDialog(self.cloud_sync, self)
        dialog.exec_()

    def _sync_now(self):
        """Start sync in background"""
        if not self.cloud_sync.is_connected():
            QMessageBox.warning(self, "Not Connected",
                               "Please connect to cloud server first.")
            return

        self.sync_worker = SyncWorker(self.db, self.cloud_sync)
        self.sync_worker.started.connect(lambda: self.status_sync.setText("Sync: Running..."))
        self.sync_worker.completed.connect(self._on_sync_completed)
        self.sync_worker.start()

    def _on_server_started(self):
        self.status_server.setText("ADMS Server: Running")
        self.status_server.setStyleSheet("color: #00ff00;")

    def _on_server_stopped(self):
        self.status_server.setText("ADMS Server: Stopped")
        self.status_server.setStyleSheet("color: #aaa;")

    def _on_server_error(self, error: str):
        self.status_server.setText("ADMS Server: Error")
        self.logger.error(f"Server error: {error}")

    def _on_device_connected(self, device_info: dict):
        count = len(self.device_worker.devices)
        self.status_devices.setText(f"Devices: {count} Connected")
        self.device_widget.refresh_devices()
        self.dashboard.refresh()
        self.logger.info(f"Device connected: {device_info.get('device_id')}")

    def _on_device_disconnected(self, device_id: str):
        count = len(self.device_worker.devices)
        self.status_devices.setText(f"Devices: {count} Connected")
        self.device_widget.refresh_devices()
        self.dashboard.refresh()
        self.logger.info(f"Device disconnected: {device_id}")

    def _on_device_data(self, device_id: str, command: int, data: dict):
        self.logger.debug(f"Data from {device_id}: command={command}")

        # Forward to monitor
        event_type = 'unknown'
        if command == 0x000b:
            event_type = 'attendance'
        elif command == 0x000c:
            event_type = 'employee'

        self.monitor_worker.add_event(device_id, event_type, data)

        # Refresh attendance if on that tab
        current = self.centralWidget().currentWidget()
        if hasattr(current, 'refresh'):
            if isinstance(current, AttendanceWidget):
                current.refresh()
            elif isinstance(current, EmployeeWidget):
                if event_type == 'employee':
                    current.refresh()

    def _on_cloud_connection_changed(self, connected: bool):
        if connected:
            self.status_cloud.setText("Cloud: Connected")
            self.status_cloud.setStyleSheet("color: #00ff00;")
        else:
            self.status_cloud.setText("Cloud: Disconnected")
            self.status_cloud.setStyleSheet("color: #aaa;")

    def _on_sync_started(self):
        self.status_sync.setText("Sync: Running...")
        self.sync_widget.set_sync_status('running')

    def _on_sync_completed(self, success: bool, message: str):
        self.status_sync.setText("Sync: Idle" if success else "Sync: Error")
        self.sync_widget.set_sync_status('completed' if success else 'error')
        if not success:
            QMessageBox.warning(self, "Sync Error", message)

    def _on_sync_error(self, error: str):
        self.logger.error(f"Sync error: {error}")

    def _on_monitor_event(self, event: dict):
        self.monitoring_widget.add_event(event)

    def _on_log_received(self, log: dict):
        pass  # Already handled via monitor event

    def _on_backup_clicked(self):
        """Create backup"""
        self.backup_manager.create_backup_async(backup_type='manual')

    def _on_restore_clicked(self):
        """Restore from backup"""
        from PyQt5.QtWidgets import QFileDialog
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Select Backup", self.config.get('backup', 'backup_dir', 'backups/'),
            "Database Backups (*.db *.db.gz)"
        )
        if filepath:
            success, message = self.backup_manager.restore_backup(filepath)
            if success:
                QMessageBox.information(self, "Restore", message)
            else:
                QMessageBox.critical(self, "Restore Error", message)

    def _on_settings_clicked(self):
        """Show settings dialog"""
        dialog = SettingsDialog(self.config, self)
        dialog.exec_()
        if dialog.result() == QDialog.Accepted:
            self._apply_stylesheet()
            self.logger.info("Settings updated")

    def _sync_now(self):
        """Start sync"""
        self.cloud_sync.sync()

    def _vacuum_database(self):
        """Optimize database"""
        import threading
        def vacuum():
            self.db.vacuum()
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.information(self, "Database", "Vacuum completed")

        thread = threading.Thread(target=vacuum, daemon=True)
        thread.start()

    def _refresh_current_tab(self):
        """Refresh current tab"""
        current = self.centralWidget().currentWidget()
        if hasattr(current, 'refresh'):
            current.refresh()
            self.logger.info(f"Refreshed {current.__class__.__name__}")

    def _on_tab_changed(self, index):
        """Refresh tab when selected"""
        widget = self.centralWidget().widget(index)
        if hasattr(widget, 'refresh'):
            widget.refresh()

    def _show_about(self):
        """Show about dialog"""
        QMessageBox.about(self, "About ZKTeco ADMS Manager",
                         "<h3>ZKTeco ADMS Manager</h3>"
                         "<p>Version 1.0.0</p>"
                         "<p>Desktop application for managing ZKTeco biometric devices "
                         "with ADMS push protocol.</p>"
                         "<p>Supports:</p>"
                         "<ul>"
                         "<li>Real-time device data collection</li>"
                         "<li>Employee management</li>"
                         "<li>Attendance logging</li>"
                         "<li>Cloud synchronization</li>"
                         "<li>Automatic backups</li>"
                         "</ul>")

    def closeEvent(self, event):
        """Handle application close"""
        # Stop workers
        self._stop_server()

        # Wait for workers
        if self.sync_worker and self.sync_worker.isRunning():
            self.sync_worker.quit()
            self.sync_worker.wait(2000)

        # Save settings
        self._save_settings()

        # Close database
        # (sqlite connections are closed automatically)

        self.logger.info("Application closing")
        event.accept()


class CloudConnectDialog(QDialog):
    """Dialog for cloud server connection"""

    def __init__(self, cloud_sync: CloudSync, parent=None):
        super().__init__(parent)
        self.cloud_sync = cloud_sync
        self.setWindowTitle("Cloud Connection")
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout(self)

        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("https://your-server.com/api")
        self.url_edit.setText(self.cloud_sync.api_endpoint or '')

        self.key_edit = QLineEdit()
        self.key_edit.setPlaceholderText("API Key")
        self.key_edit.setText(self.cloud_sync.api_key or '')
        self.key_edit.setEchoMode(QLineEdit.Password)

        self.timeout_spin = QLineEdit("30")

        layout.addRow("Server URL:", self.url_edit)
        layout.addRow("API Key:", self.key_edit)
        layout.addRow("Timeout (s):", self.timeout_spin)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def accept(self):
        url = self.url_edit.text().strip()
        key = self.key_edit.text().strip()

        if not url:
            QMessageBox.warning(self, "Error", "Please enter server URL")
            return

        success, message = self.cloud_sync.connect(url, key)
        if success:
            QMessageBox.information(self, "Success", "Connected to cloud server")
            super().accept()
        else:
            QMessageBox.critical(self, "Error", f"Failed to connect:\n{message}")


class SettingsDialog(QDialog):
    """Settings configuration dialog"""

    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("Settings")
        self.setup_ui()
        self.load_settings()

    def setup_ui(self):
        from PyQt5.QtWidgets import QTabWidget, QWidget, QVBoxLayout, QGroupBox, QCheckBox, QSpinBox, QLineEdit

        layout = QVBoxLayout(self)
        tabs = QTabWidget()
        layout.addWidget(tabs)

        # General settings
        general_tab = QWidget()
        general_layout = QFormLayout(general_tab)
        self.theme_combo = QLineEdit()  # Can be QComboBox with options
        general_layout.addRow("Theme:", self.theme_combo)
        tabs.addTab(general_tab, "General")

        # Server settings
        server_tab = QWidget()
        server_layout = QFormLayout(server_tab)
        self.server_host = QLineEdit()
        self.server_port = QLineEdit()
        self.server_autostart = QCheckBox()
        server_layout.addRow("Host:", self.server_host)
        server_layout.addRow("Port:", self.server_port)
        server_layout.addRow("Auto-start:", self.server_autostart)
        tabs.addTab(server_tab, "ADMS Server")

        # Cloud settings
        cloud_tab = QWidget()
        cloud_layout = QFormLayout(cloud_tab)
        tabs.addTab(cloud_tab, "Cloud")

        self.cloud_endpoint = QLineEdit()
        self.cloud_api_key = QLineEdit()
        self.cloud_api_key.setEchoMode(QLineEdit.Password)
        self.cloud_auto_connect = QCheckBox()
        cloud_layout.addRow("Endpoint:", self.cloud_endpoint)
        cloud_layout.addRow("API Key:", self.cloud_api_key)
        cloud_layout.addRow("Auto-connect:", self.cloud_auto_connect)

        # Backup settings
        backup_tab = QWidget()
        backup_layout = QFormLayout(backup_tab)
        tabs.addTab(backup_tab, "Backup")

        self.backup_enabled = QCheckBox()
        self.backup_dir = QLineEdit()
        self.backup_interval = QLineEdit()
        self.backup_retention = QLineEdit()
        self.backup_compress = QCheckBox()
        backup_layout.addRow("Enabled:", self.backup_enabled)
        backup_layout.addRow("Directory:", self.backup_dir)
        backup_layout.addRow("Interval (hours):", self.backup_interval)
        backup_layout.addRow("Retention (days):", self.backup_retention)
        backup_layout.addRow("Compress:", self.backup_compress)

        # Buttons
        from PyQt5.QtWidgets import QDialogButtonBox
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.save_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def load_settings(self):
        """Load current settings"""
        # General
        self.theme_combo.setText(self.config.get('application', 'theme', 'dark'))

        # Server
        self.server_host.setText(self.config.get('server', 'host', '0.0.0.0'))
        self.server_port.setText(self.config.get('server', 'port', '4370'))
        self.server_autostart.setChecked(
            self.config.get_boolean('server', 'autostart', True)
        )

        # Cloud
        self.cloud_endpoint.setText(self.config.get('cloud', 'api_endpoint', ''))
        self.cloud_api_key.setText(self.config.get('cloud', 'api_key', ''))
        self.cloud_auto_connect.setChecked(
            self.config.get_boolean('cloud', 'auto_connect', False)
        )

        # Backup
        self.backup_enabled.setChecked(
            self.config.get_boolean('backup', 'enabled', True)
        )
        self.backup_dir.setText(self.config.get('backup', 'backup_dir', 'backups/'))
        self.backup_interval.setText(
            self.config.get('backup', 'backup_interval_hours', '24')
        )
        self.backup_retention.setText(
            self.config.get('backup', 'retention_days', '30')
        )
        self.backup_compress.setChecked(
            self.config.get_boolean('backup', 'compress_backups', True)
        )

    def save_and_accept(self):
        """Save settings and close dialog"""
        # General
        self.config.set('application', 'theme', self.theme_combo.text())

        # Server
        self.config.set('server', 'host', self.server_host.text())
        self.config.set('server', 'port', self.server_port.text())
        self.config.set('server', 'autostart', str(self.server_autostart.isChecked()).lower())

        # Cloud
        self.config.set('cloud', 'api_endpoint', self.cloud_endpoint.text())
        self.config.set('cloud', 'api_key', self.cloud_api_key.text())
        self.config.set('cloud', 'auto_connect', str(self.cloud_auto_connect.isChecked()).lower())

        # Backup
        self.config.set('backup', 'enabled', str(self.backup_enabled.isChecked()).lower())
        self.config.set('backup', 'backup_dir', self.backup_dir.text())
        self.config.set('backup', 'backup_interval_hours', self.backup_interval.text())
        self.config.set('backup', 'retention_days', self.backup_retention.text())
        self.config.set('backup', 'compress_backups', str(self.backup_compress.isChecked()).lower())

        self.config.save()
        self.accept()
