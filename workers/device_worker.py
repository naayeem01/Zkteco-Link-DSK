from PyQt5.QtCore import QThread, pyqtSignal
from typing import Dict, Any
import time

from server.adms_server import ADMSServer
from zkteco.device import ZKDevice
from database.manager import DatabaseManager
from utils.logger import get_logger


class DeviceWorker(QThread):
    """
    Background worker for managing device connections and operations.
    Manages the ADMS server and tracks connected devices.
    """
    server_started = pyqtSignal()
    server_stopped = pyqtSignal()
    server_error = pyqtSignal(str)

    device_connected = pyqtSignal(dict)  # device_info
    device_disconnected = pyqtSignal(str)  # device_id
    data_received = pyqtSignal(str, int, dict)  # device_id, command, data

    log_message = pyqtSignal(str, str, str)  # level, component, message

    def __init__(self, host: str = '0.0.0.0', port: int = 4370, db_manager: DatabaseManager = None):
        super().__init__()
        self.host = host
        self.port = port
        self.db = db_manager
        self.logger = get_logger()

        self.server = None
        self.running = False
        self.devices = {}  # device_id -> ZKDevice

    def run(self):
        """Start the server and handle events"""
        try:
            self.server = ADMSServer(self.host, self.port)

            # Connect signals
            self.server.started.connect(self.server_started)
            self.server.stopped.connect(self.server_stopped)
            self.server.error_occurred.connect(self.server_error)
            self.server.device_connected.connect(self._on_device_connected)
            self.server.device_disconnected.connect(self._on_device_disconnected)
            self.server.data_received.connect(self._on_data_received)

            # Start server
            self.server.start()
            self.running = True

            # Keep thread alive while server runs
            while self.running and self.server.isRunning():
                time.sleep(0.1)

        except Exception as e:
            self.server_error.emit(f"Device worker error: {str(e)}")
            self.logger.error(f"Device worker failed: {e}")

    def stop(self):
        """Stop server and cleanup"""
        self.running = False
        if self.server:
            self.server.stop()
            self.server.wait()

        # Disconnect all devices
        for device in self.devices.values():
            if device.is_connected():
                device.disconnect()
        self.devices.clear()

    def _on_device_connected(self, device_id: str, ip: str, session_id: str):
        """Handle device connection"""
        self.logger.info(f"Device connected: {device_id} from {ip}")

        # Store in database
        if self.db:
            self.db.add_device({
                'device_id': device_id,
                'name': f"Device {device_id}",
                'ip_address': ip,
                'port': self.port,
                'status': 'connected',
                'connected_at': datetime.now()
            })

        device_info = {
            'device_id': device_id,
            'ip_address': ip,
            'session_id': session_id,
            'connected_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        self.device_connected.emit(device_info)

    def _on_device_disconnected(self, device_id: str):
        """Handle device disconnection"""
        self.logger.info(f"Device disconnected: {device_id}")

        if self.db:
            self.db.update_device_status(device_id, 'disconnected')

        if device_id in self.devices:
            del self.devices[device_id]

        self.device_disconnected.emit(device_id)

    def _on_data_received(self, device_id: str, command: int, payload: bytes):
        """Handle data received from device"""
        try:
            # Parse payload based on command
            data = {}

            if command == 0x0001:  # Device info
                from zkteco.packet import parse_device_info_payload
                data = parse_device_info_payload(payload)
                if data and self.db:
                    self.db.add_device({
                        'device_id': data.get('device_id', device_id),
                        'mac_address': data.get('mac_address'),
                        'serial_number': data.get('serial_number'),
                        'firmware_version': data.get('firmware_version')
                    })

            elif command == 0x000b:  # Attendance
                from zkteco.packet import parse_attendance_payload
                attendance = parse_attendance_payload(payload)
                if attendance and attendance.get('timestamp'):
                    data = attendance
                    if self.db:
                        self.db.save_attendance(
                            device_id=device_id,
                            employee_id=str(attendance.get('uid', '')),
                            timestamp=attendance['timestamp'],
                            verification_method=attendance.get('verification_method'),
                            status=attendance.get('status'),
                            work_code=str(attendance.get('work_code', 0)),
                            reserved=attendance.get('reserved', ''),
                            raw_data=payload.hex()
                        )
                        # Update device last seen
                        self.db.update_device_status(device_id, 'connected', datetime.now())

            elif command == 0x000c:  # Employee
                from zkteco.packet import parse_employee_payload
                employee = parse_employee_payload(payload)
                if employee:
                    data = employee
                    if self.db:
                        self.db.add_employee({
                            'employee_id': str(employee.get('uid', '')),
                            'name': employee.get('name', ''),
                            'card_number': str(employee.get('card_number', '')),
                            'privilege': employee.get('privilege', 0)
                        })
                        # Map to device
                        self.db.map_employee_to_device(device_id, str(employee.get('uid', '')))

            # Emit signal with parsed data
            self.data_received.emit(device_id, command, data)

        except Exception as e:
            self.logger.error(f"Data processing error: {e}")

    def get_connected_devices(self) -> Dict[str, Dict]:
        """Get all connected devices"""
        if self.server:
            return self.server.get_connected_devices()
        return {}

    def send_command(self, device_id: str, command: int, payload: bytes = b'') -> bool:
        """Send command to device"""
        if self.server:
            return self.server.send_to_device(device_id, command, payload)
        return False

    def send_ping(self, device_id: str) -> bool:
        """Send ping to device"""
        return self.send_command(device_id, 0x0000)  # CMD_PING

    def request_attendance(self, device_id: str) -> bool:
        """Request attendance logs from device"""
        return self.send_command(device_id, 0x000b)  # CMD_ATTENDANCE

    def request_employees(self, device_id: str) -> bool:
        """Request employees from device"""
        return self.send_command(device_id, 0x000d)  # CMD_REQUEST_EMP

from datetime import datetime
