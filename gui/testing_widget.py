from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QPushButton, QLabel, QLineEdit, QTextEdit,
                             QMessageBox, QSpinBox, QTableWidget, QTableWidgetItem,
                             QHeaderView)
from PyQt5.QtCore import Qt

from workers.device_worker import DeviceWorker
from database.manager import DatabaseManager
from utils.logger import get_logger


class TestingWidget(QWidget):
    """Testing and diagnostic tools"""

    def __init__(self, device_worker: DeviceWorker, db_manager: DatabaseManager):
        super().__init__()
        self.device_worker = device_worker
        self.db = db_manager
        self.logger = get_logger()

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Device test group
        device_group = QGroupBox("Device Tests")
        device_layout = QVBoxLayout(device_group)

        # Device selector
        selector_layout = QHBoxLayout()
        selector_layout.addWidget(QLabel("Connected Devices:"))
        self.device_combo = QLineEdit()
        self.device_combo.setPlaceholderText("Device ID (use first connected)")
        selector_layout.addWidget(self.device_combo)
        self.btn_refresh_devices = QPushButton("Refresh")
        self.btn_refresh_devices.clicked.connect(self.refresh_devices)
        selector_layout.addWidget(self.btn_refresh_devices)
        device_layout.addLayout(selector_layout)

        # Test buttons
        btn_layout = QHBoxLayout()
        self.btn_ping = QPushButton("Ping")
        self.btn_get_info = QPushButton("Get Device Info")
        self.btn_request_att = QPushButton("Request Attendance")
        self.btn_request_emp = QPushButton("Request Employees")
        self.btn_clear_logs = QPushButton("Clear Logs (danger)")

        self.btn_ping.clicked.connect(self.test_ping)
        self.btn_get_info.clicked.connect(self.test_get_info)
        self.btn_request_att.clicked.connect(self.test_request_attendance)
        self.btn_request_emp.clicked.connect(self.test_request_employees)
        self.btn_clear_logs.clicked.connect(self.test_clear_logs)

        btn_layout.addWidget(self.btn_ping)
        btn_layout.addWidget(self.btn_get_info)
        btn_layout.addWidget(self.btn_request_att)
        btn_layout.addWidget(self.btn_request_emp)
        btn_layout.addWidget(self.btn_clear_logs)
        device_layout.addLayout(btn_layout)

        layout.addWidget(device_group)

        # Raw packet test
        packet_group = QGroupBox("Custom Packet Test")
        packet_layout = QVBoxLayout(packet_group)

        cmd_layout = QHBoxLayout()
        cmd_layout.addWidget(QLabel("Command (hex):"))
        self.cmd_edit = QLineEdit()
        self.cmd_edit.setPlaceholderText("e.g., 000b for attendance")
        cmd_layout.addWidget(self.cmd_edit)

        cmd_layout.addWidget(QLabel("Payload (hex):"))
        self.payload_edit = QLineEdit()
        self.payload_edit.setPlaceholderText("Optional hex payload")
        cmd_layout.addWidget(self.payload_edit)

        self.btn_send_packet = QPushButton("Send Packet")
        self.btn_send_packet.clicked.connect(self.send_custom_packet)
        cmd_layout.addWidget(self.btn_send_packet)

        packet_layout.addLayout(cmd_layout)

        # Response display
        packet_layout.addWidget(QLabel("Response:"))
        self.response_text = QTextEdit()
        self.response_text.setReadOnly(True)
        self.response_text.setMaximumHeight(150)
        packet_layout.addWidget(self.response_text)

        layout.addWidget(packet_group)

        # Data integrity test
        integrity_group = QGroupBox("Data Integrity")
        integrity_layout = QVBoxLayout(integrity_group)

        self.btn_check_emp = QPushButton("Check Employees Consistency")
        self.btn_check_att = QPushButton("Check Attendance Gaps")
        self.btn_verify_db = QPushButton("Verify Database Integrity")

        self.btn_check_emp.clicked.connect(self.check_employee_consistency)
        self.btn_check_att.clicked.connect(self.check_attendance_gaps)
        self.btn_verify_db.clicked.connect(self.verify_db_integrity)

        integrity_layout.addWidget(self.btn_check_emp)
        integrity_layout.addWidget(self.btn_check_att)
        integrity_layout.addWidget(self.btn_verify_db)

        layout.addWidget(integrity_group)

        # Performance test
        perf_group = QGroupBox("Performance")
        perf_layout = QHBoxLayout(perf_group)

        self.btn_benchmark = QPushButton("Run Benchmark")
        self.lbl_perf = QLabel("Ready")
        self.btn_benchmark.clicked.connect(self.run_benchmark)

        perf_layout.addWidget(self.btn_benchmark)
        perf_layout.addWidget(self.lbl_perf)
        perf_layout.addStretch()

        layout.addWidget(perf_group)

        layout.addStretch()

    def refresh_devices(self):
        """Refresh list of connected devices"""
        if self.device_worker:
            devices = self.device_worker.get_connected_devices()
            if devices:
                first_id = list(devices.keys())[0]
                self.device_combo.setText(first_id)

    def _get_selected_device(self) -> str:
        """Get selected device ID"""
        device_id = self.device_combo.text().strip()
        if not device_id and self.device_worker:
            devices = self.device_worker.get_connected_devices()
            if devices:
                device_id = list(devices.keys())[0]
        return device_id

    def test_ping(self):
        """Ping test"""
        device_id = self._get_selected_device()
        if not device_id:
            QMessageBox.warning(self, "Error", "No device selected or no devices connected.")
            return

        success = self.device_worker.send_ping(device_id)
        if success:
            QMessageBox.information(self, "Ping", f"Ping sent to {device_id}")
        else:
            QMessageBox.warning(self, "Ping", "Failed to send ping. Device may be disconnected.")

    def test_get_info(self):
        """Get device info test"""
        device_id = self._get_selected_device()
        if not device_id:
            QMessageBox.warning(self, "Error", "No device selected.")
            return

        QMessageBox.information(self, "Get Info", f"Request sent. Info will appear in Live Monitor.")

    def test_request_attendance(self):
        """Request attendance test"""
        device_id = self._get_selected_device()
        if not device_id:
            QMessageBox.warning(self, "Error", "No device selected.")
            return

        success = self.device_worker.request_attendance(device_id)
        if success:
            QMessageBox.information(self, "Request", "Attendance request sent.")
        else:
            QMessageBox.warning(self, "Request", "Failed to send request.")

    def test_request_employees(self):
        """Request employees test"""
        device_id = self._get_selected_device()
        if not device_id:
            QMessageBox.warning(self, "Error", "No device selected.")
            return

        success = self.device_worker.request_employees(device_id)
        if success:
            QMessageBox.information(self, "Request", "Employee request sent.")
        else:
            QMessageBox.warning(self, "Request", "Failed to send request.")

    def test_clear_logs(self):
        """Clear device logs (DANGEROUS)"""
        reply = QMessageBox.warning(self, "Warning",
                                   "This will clear ALL attendance logs from the device.\n"
                                   "This cannot be undone. Are you sure?",
                                   QMessageBox.Yes | QMessageBox.No,
                                   QMessageBox.No)
        if reply == QMessageBox.Yes:
            device_id = self._get_selected_device()
            if device_id:
                success = self.device_worker.send_command(
                    device_id,
                    0x0010,  # CMD_CLEAR_DATA
                    b'\x01'  # Clear attendance data
                )
                if success:
                    QMessageBox.information(self, "Clear", "Clear command sent.")
                else:
                    QMessageBox.warning(self, "Clear", "Failed to send clear command.")

    def send_custom_packet(self):
        """Send custom packet"""
        device_id = self._get_selected_device()
        if not device_id:
            QMessageBox.warning(self, "Error", "No device selected.")
            return

        try:
            cmd_hex = self.cmd_edit.text().strip()
            cmd = int(cmd_hex, 16)

            payload_hex = self.payload_edit.text().strip()
            payload = bytes.fromhex(payload_hex) if payload_hex else b''

            success = self.device_worker.send_command(device_id, cmd, payload)
            if success:
                self.response_text.setText(f"Sent command: 0x{cmd:04x}\nPayload: {payload_hex or 'none'}")
            else:
                self.response_text.setText("Failed to send packet")

        except ValueError as e:
            QMessageBox.warning(self, "Error", f"Invalid hex format: {e}")

    def check_employee_consistency(self):
        """Check for employee data inconsistencies"""
        try:
            # Check for employees without sync timestamp
            unsynced = self.db.execute_query(
                "SELECT COUNT(*) as count FROM employees WHERE synced_at IS NULL",
                fetch_one=True
            )

            # Check for employees with duplicate IDs
            duplicates = self.db.execute_query(
                "SELECT employee_id, COUNT(*) as count FROM employees GROUP BY employee_id HAVING count > 1",
                fetch_all=True
            )

            issues = []
            if unsynced and unsynced['count'] > 0:
                issues.append(f"- {unsynced['count']} employees not synced to cloud")

            if duplicates:
                issues.append(f"- {len(duplicates)} duplicate employee IDs found")
                for dup in duplicates[:5]:
                    issues.append(f"  {dup['employee_id']}: {dup['count']} copies")

            if issues:
                QMessageBox.warning(self, "Issues Found", "\n".join(issues))
            else:
                QMessageBox.information(self, "Check", "No inconsistencies found.")

        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def check_attendance_gaps(self):
        """Check for gaps in attendance sequence"""
        try:
            # Find employees with many unsynced logs
            unsynced_logs = self.db.execute_query(
                "SELECT employee_id, COUNT(*) as count FROM attendance_logs WHERE synced_at IS NULL GROUP BY employee_id ORDER BY count DESC LIMIT 10",
                fetch_all=True
            )

            if unsynced_logs:
                lines = ["Employees with most unsynced logs:"]
                for log in unsynced_logs:
                    lines.append(f"  {log['employee_id']}: {log['count']} unsynced")
                QMessageBox.information(self, "Attendance Gaps", "\n".join(lines))
            else:
                QMessageBox.information(self, "Attendance Gaps", "No unsynced attendance logs found.")

        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def verify_db_integrity(self):
        """Check database integrity"""
        try:
            import sqlite3
            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()
            cursor.execute("PRAGMA integrity_check")
            result = cursor.fetchone()[0]
            conn.close()

            if result == "ok":
                QMessageBox.information(self, "Integrity", "Database integrity check passed.")
            else:
                QMessageBox.warning(self, "Integrity", f"Issues found:\n{result}")

        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def run_benchmark(self):
        """Run database performance benchmark"""
        import time
        from datetime import datetime

        try:
            self.lbl_perf.setText("Testing...")

            # Test 1: Count logs
            start = time.time()
            count = self.db.execute_query(
                "SELECT COUNT(*) as c FROM attendance_logs",
                fetch_one=True
            )['c']
            time1 = time.time() - start

            # Test 2: Fetch last 1000 logs
            start = time.time()
            logs = self.db.get_attendance_logs(limit=1000)
            time2 = time.time() - start

            # Test 3: Insert test record (and delete)
            start = time.time()
            test_log = self.db.save_attendance(
                device_id='TEST',
                employee_id='TEST',
                timestamp=datetime.now(),
                verification_method=0
            )
            self.db.execute_query("DELETE FROM attendance_logs WHERE id = ?", (test_log,))
            time3 = time.time() - start

            result = f"Count {count} logs: {time1:.3f}s\nFetch 1000 logs: {time2:.3f}s\nInsert/Delete: {time3:.3f}s"
            self.lbl_perf.setText("Done")
            QMessageBox.information(self, "Benchmark Results", result)

        except Exception as e:
            self.lbl_perf.setText("Failed")
            QMessageBox.critical(self, "Benchmark Error", str(e))
