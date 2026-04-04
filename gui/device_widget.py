from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
                             QTableWidgetItem, QHeaderView, QPushButton,
                             QDialog, QFormLayout, QLineEdit, QSpinBox,
                             QMessageBox, QGroupBox, QLabel, QDialogButtonBox)
from PyQt5.QtCore import Qt, QTimer
from .network_scanner_dialog import NetworkScannerDialog

from database.manager import DatabaseManager
from workers.device_worker import DeviceWorker
from utils.validators import validate_ip, validate_port
from utils.logger import get_logger


class DeviceWidget(QWidget):
    """Device management widget"""

    def __init__(self, db_manager: DatabaseManager, device_worker: DeviceWorker = None):
        super().__init__()
        self.db = db_manager
        self.device_worker = device_worker
        self.logger = get_logger()

        self.setup_ui()
        self.refresh_devices()

        # Auto refresh
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_devices)
        self.timer.start(3000)

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Toolbar
        toolbar = QHBoxLayout()
        self.btn_add = QPushButton("Add Device")
        self.btn_scan = QPushButton("Scan Network")
        self.btn_edit = QPushButton("Edit")
        self.btn_remove = QPushButton("Remove")
        self.btn_refresh = QPushButton("Refresh")
        self.btn_ping = QPushButton("Ping")

        toolbar.addWidget(self.btn_add)
        toolbar.addWidget(self.btn_scan)
        toolbar.addWidget(self.btn_edit)
        toolbar.addWidget(self.btn_remove)
        toolbar.addWidget(self.btn_refresh)
        toolbar.addWidget(self.btn_ping)
        toolbar.addStretch()

        layout.addLayout(toolbar)

        # Devices table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Device ID", "Name", "IP Address", "Port", "Status",
            "Connected", "Serial Number"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)

        layout.addWidget(self.table)

        # Connect signals
        self.btn_add.clicked.connect(self.add_device)
        self.btn_scan.clicked.connect(self.scan_network)
        self.btn_edit.clicked.connect(self.edit_device)
        self.btn_remove.clicked.connect(self.remove_device)
        self.btn_refresh.clicked.connect(self.refresh_devices)
        self.btn_ping.clicked.connect(self.ping_selected)

    def refresh_devices(self):
        """Refresh devices list from database"""
        try:
            devices = self.db.get_all_devices()
            connected = self.device_worker.get_connected_devices() if self.device_worker else {}

            self.table.setRowCount(len(devices))

            for row, device in enumerate(devices):
                device_id = device['device_id']
                is_online = device_id in connected

                # Device ID
                self.table.setItem(row, 0, QTableWidgetItem(device_id))

                # Name
                name_item = QTableWidgetItem(device['name'])
                self.table.setItem(row, 1, name_item)

                # IP Address
                self.table.setItem(row, 2, QTableWidgetItem(device['ip_address']))

                # Port
                port_item = QTableWidgetItem(str(device['port']))
                self.table.setItem(row, 3, port_item)

                # Status
                status_text = "Online" if is_online else device['status']
                status_item = QTableWidgetItem(status_text)
                if is_online:
                    status_item.setForeground(Qt.green)
                else:
                    status_item.setForeground(Qt.gray)
                self.table.setItem(row, 4, status_item)

                # Connected
                connected_text = device.get('connected_at', 'Never')
                self.table.setItem(row, 5, QTableWidgetItem(connected_text))

                # Serial Number
                self.table.setItem(row, 6, QTableWidgetItem(device.get('serial_number', '')))

            self.table.resizeRowsToContents()

        except Exception as e:
            self.logger.error(f"Refresh devices failed: {e}")

    def add_device(self):
        """Add new device dialog"""
        dialog = DeviceDialog(self)
        if dialog.exec_():
            device_data = dialog.get_data()
            self.db.add_device(device_data)
            self.refresh_devices()
            self.logger.info(f"Added device: {device_data['device_id']}")

    def edit_device(self):
        """Edit selected device"""
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Select Device", "Please select a device to edit.")
            return

        device_id = self.table.item(row, 0).text()
        device = self.db.get_device(device_id)
        if not device:
            return

        dialog = DeviceDialog(self, device)
        if dialog.exec_():
            device_data = dialog.get_data()
            self.db.add_device(device_data)  # add_device does INSERT OR REPLACE
            self.refresh_devices()
            self.logger.info(f"Updated device: {device_data['device_id']}")

    def remove_device(self):
        """Remove selected device"""
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Select Device", "Please select a device to remove.")
            return

        device_id = self.table.item(row, 0).text()
        reply = QMessageBox.question(self, "Confirm Delete",
                                     f"Delete device '{device_id}'? This will also delete related data.",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            success = self.db.delete_device(device_id)
            if success:
                self.refresh_devices()
                self.logger.info(f"Removed device: {device_id}")
            else:
                QMessageBox.critical(self, "Error", "Failed to remove device.")

    def ping_selected(self):
        """Ping selected device"""
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Select Device", "Please select a device to ping.")
            return

        device_id = self.table.item(row, 0).text()
        if self.device_worker:
            success = self.device_worker.send_ping(device_id)
            if success:
                self.logger.info(f"Ping sent to {device_id}")
            else:
                QMessageBox.warning(self, "Ping Failed", f"Could not ping device {device_id}. Is the server running and device connected?")

    def scan_network(self):
        """Open network scanner dialog"""
        dialog = NetworkScannerDialog(self)
        dialog.exec_()

    def add_device_from_scan(self, device_data: dict):
        """Add a device discovered from network scan"""
        # Check if device already exists by IP
        existing = self.db.get_device_by_ip(device_data['ip_address'])
        if existing:
            self.logger.info(f"Device {device_data['ip_address']} already exists in database")
            QMessageBox.information(self, "Device Exists",
                                  f"Device at {device_data['ip_address']} is already in the database.")
            return False

        # Add to database
        self.db.add_device(device_data)
        self.refresh_devices()
        self.logger.info(f"Added device from scan: {device_data['device_id']}")
        return True


class DeviceDialog(QDialog):
    """Dialog for adding/editing a device"""

    def __init__(self, parent=None, device_data: dict = None):
        super().__init__(parent)
        self.device_data = device_data
        self.setWindowTitle("Add Device" if not device_data else "Edit Device")
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout(self)

        self.device_id_edit = QLineEdit()
        self.name_edit = QLineEdit()
        self.ip_edit = QLineEdit()
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(4370)

        layout.addRow("Device ID:", self.device_id_edit)
        layout.addRow("Name:", self.name_edit)
        layout.addRow("IP Address:", self.ip_edit)
        layout.addRow("Port:", self.port_spin)

        if self.device_data:
            self.device_id_edit.setText(self.device_data['device_id'])
            self.name_edit.setText(self.device_data['name'])
            self.ip_edit.setText(self.device_data['ip_address'])
            self.port_spin.setValue(self.device_data['port'])
            # Make device_id read-only if editing
            self.device_id_edit.setReadOnly(True)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def validate_and_accept(self):
        device_id = self.device_id_edit.text().strip()
        name = self.name_edit.text().strip()
        ip = self.ip_edit.text().strip()
        port = self.port_spin.value()

        # Validation
        if not device_id:
            QMessageBox.warning(self, "Error", "Device ID is required.")
            return

        if not name:
            QMessageBox.warning(self, "Error", "Name is required.")
            return

        if not validate_ip(ip):
            QMessageBox.warning(self, "Error", "Invalid IP address.")
            return

        if not validate_port(port):
            QMessageBox.warning(self, "Error", "Port must be 1-65535.")
            return

        self.accept()

    def get_data(self) -> dict:
        return {
            'device_id': self.device_id_edit.text().strip(),
            'name': self.name_edit.text().strip(),
            'ip_address': self.ip_edit.text().strip(),
            'port': self.port_spin.value()
        }
