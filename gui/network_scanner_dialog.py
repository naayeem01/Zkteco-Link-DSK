from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
                             QProgressBar, QLabel, QTableWidget,
                             QTableWidgetItem, QHeaderView, QMessageBox,
                             QSpinBox, QFormLayout, QGroupBox, QDialogButtonBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from zkteco.network_scanner import NetworkScanner, get_local_network_interface
from utils.logger import get_logger


class ScanWorker(QThread):
    """Background worker for network scanning"""

    progress = pyqtSignal(int, int)  # current, total
    device_found = pyqtSignal(dict)
    scan_complete = pyqtSignal(list)  # list of all devices
    error = pyqtSignal(str)

    def __init__(self, network_range: str, port: int = 4370):
        super().__init__()
        self.network_range = network_range
        self.port = port
        self.scanner = NetworkScanner(port=self.port)
        self.discovered_devices = []

    def run(self):
        try:
            def progress_callback(current, total):
                self.progress.emit(current, total)

            def device_callback(device_info):
                self.device_found.emit(device_info)

            devices = self.scanner.scan_network(self.network_range, progress_callback, device_callback)

            # Emit all devices found
            self.scan_complete.emit(devices)

        except Exception as e:
            self.error.emit(str(e))

    def stop(self):
        self.scanner.stop()
        self.terminate()
        self.wait()


class NetworkScannerDialog(QDialog):
    """Dialog for scanning and discovering ZKTeco devices"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = get_logger()
        self.scan_worker = None
        self.discovered_devices = []
        self.setup_ui()
        self.setWindowTitle("Scan Network for ZKTeco Devices")
        self.resize(800, 600)

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Network configuration
        config_group = QGroupBox("Network Configuration")
        config_layout = QFormLayout(config_group)

        self.network_edit = QLabel()  # Will show detected network
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(4370)

        # Auto-detect network on startup
        detected_network = get_local_network_interface()
        if detected_network:
            self.network_edit.setText(detected_network)
        else:
            self.network_edit.setText("192.168.1.0/24")  # Default fallback

        config_layout.addRow("Network Range (CIDR):", self.network_edit)
        config_layout.addRow("Port:", self.port_spin)

        layout.addWidget(config_group)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.status_label = QLabel("Ready to scan")
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar)

        # Control buttons
        btn_layout = QHBoxLayout()
        self.btn_scan = QPushButton("Start Scan")
        self.btn_scan.clicked.connect(self.start_scan)
        self.btn_stop = QPushButton("Stop Scan")
        self.btn_stop.clicked.connect(self.stop_scan)
        self.btn_stop.setEnabled(False)
        self.btn_add_selected = QPushButton("Add Selected to Database")
        self.btn_add_selected.clicked.connect(self.add_selected_devices)
        self.btn_add_selected.setEnabled(False)

        btn_layout.addWidget(self.btn_scan)
        btn_layout.addWidget(self.btn_stop)
        btn_layout.addWidget(self.btn_add_selected)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # Results table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "Select", "IP Address", "Port", "Device ID",
            "Serial Number", "Status"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)

        layout.addWidget(self.table)

        # Dialog buttons
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def start_scan(self):
        """Start network scan"""
        network = self.network_edit.text().strip()
        port = self.port_spin.value()

        if not network:
            QMessageBox.warning(self, "Input Error", "Please enter a network range")
            return

        # Validate network format
        try:
            import ipaddress
            ipaddress.ip_network(network, strict=False)
        except ValueError:
            QMessageBox.warning(self, "Input Error",
                              "Invalid network range. Use CIDR format (e.g., 192.168.1.0/24)")
            return

        # Clear previous results
        self.discovered_devices = []
        self.table.setRowCount(0)

        # Update UI
        self.btn_scan.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.btn_add_selected.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("Scanning...")

        # Start scan worker
        self.scan_worker = ScanWorker(network, port)
        self.scan_worker.progress.connect(self.update_progress)
        self.scan_worker.device_found.connect(self.add_device_to_table)
        self.scan_worker.scan_complete.connect(self.scan_finished)
        self.scan_worker.error.connect(self.scan_error)
        self.scan_worker.start()

        self.logger.info(f"Started network scan on {network} port {port}")

    def stop_scan(self):
        """Stop the ongoing scan"""
        if self.scan_worker and self.scan_worker.isRunning():
            self.scan_worker.stop()
            self.status_label.setText("Scan stopped")
            self.btn_scan.setEnabled(True)
            self.btn_stop.setEnabled(False)
            self.logger.info("Network scan stopped by user")

    def update_progress(self, current: int, total: int):
        """Update progress bar"""
        if total > 0:
            self.progress_bar.setValue(int((current / total) * 100))
            self.status_label.setText(f"Scanning... {current}/{total} hosts checked")

    def add_device_to_table(self, device_info: dict):
        """Add a discovered device to the table"""
        # Store device
        self.discovered_devices.append(device_info)

        # Add row to table
        row = self.table.rowCount()
        self.table.insertRow(row)

        # Checkbox for selection
        checkbox_item = QTableWidgetItem()
        checkbox_item.setCheckState(Qt.Unchecked)
        checkbox_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
        self.table.setItem(row, 0, checkbox_item)

        # IP Address
        ip = device_info.get('ip_address', '')
        self.table.setItem(row, 1, QTableWidgetItem(ip))

        # Port
        port = device_info.get('port', 4370)
        self.table.setItem(row, 2, QTableWidgetItem(str(port)))

        # Device ID
        device_id = device_info.get('device_id', f"ZK-{ip.replace('.', '-')}")
        self.table.setItem(row, 3, QTableWidgetItem(device_id))

        # Serial Number
        serial = device_info.get('serial_number', '')
        self.table.setItem(row, 4, QTableWidgetItem(serial))

        # Status
        status = device_info.get('status', 'discovered')
        status_item = QTableWidgetItem(status)
        if status == 'discovered':
            status_item.setForeground(Qt.blue)
        self.table.setItem(row, 5, status_item)

    def scan_finished(self, devices: list):
        """Handle scan completion"""
        self.status_label.setText(f"Scan complete. Found {len(devices)} ZKTeco devices.")
        self.progress_bar.setVisible(False)
        self.btn_scan.setEnabled(True)
        self.btn_stop.setEnabled(False)

        if devices:
            self.btn_add_selected.setEnabled(True)
            # Select the first device by default
            self.table.selectRow(0)
        else:
            QMessageBox.information(self, "Scan Complete",
                                  "No ZKTeco devices found on the network.")

        self.logger.info(f"Network scan completed, found {len(devices)} devices")

    def scan_error(self, error_msg: str):
        """Handle scan error"""
        QMessageBox.critical(self, "Scan Error", f"Scan failed: {error_msg}")
        self.status_label.setText("Scan failed")
        self.progress_bar.setVisible(False)
        self.btn_scan.setEnabled(True)
        self.btn_stop.setEnabled(False)

    def add_selected_devices(self):
        """Add selected devices to database"""
        selected_count = 0
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.Checked:
                device_info = self.discovered_devices[row]

                # Prepare device data for database
                device_data = {
                    'device_id': device_info.get('device_id', f"ZK-{device_info['ip_address'].replace('.', '-')}"),
                    'name': device_info.get('name', f"ZKTeco Device ({device_info['ip_address']})"),
                    'ip_address': device_info['ip_address'],
                    'port': device_info.get('port', 4370)
                }

                # Emit signal to parent to add device
                self.parent().add_device_from_scan(device_data)
                selected_count += 1

        QMessageBox.information(self, "Devices Added",
                              f"Added {selected_count} device(s) to database.")
        self.accept()

    def reject(self):
        """Handle dialog close"""
        if self.scan_worker and self.scan_worker.isRunning():
            reply = QMessageBox.question(
                self, "Scan in Progress",
                "A scan is still running. Do you want to stop it and exit?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.stop_scan()
            else:
                return

        super().reject()
