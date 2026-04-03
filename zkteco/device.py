import socket
import threading
import time
from datetime import datetime
from typing import Dict, Any, Optional, Callable
from .packet import ZKPacket, parse_attendance_payload, parse_employee_payload, parse_device_info_payload


class ZKDevice:
    """Represents a ZKTeco device connection"""

    def __init__(self, device_info: Dict[str, Any]):
        self.device_id = device_info.get('device_id')
        self.name = device_info.get('name')
        self.ip_address = device_info.get('ip_address')
        self.port = device_info.get('port', 4370)
        self.mac_address = device_info.get('mac_address')
        self.serial_number = device_info.get('serial_number')
        self.model = device_info.get('model')
        self.firmware_version = device_info.get('firmware_version')

        self.socket = None
        self.session_id = 0
        self.connected = False
        self.last_seen = None
        self.callbacks = {
            'attendance': [],
            'employee': [],
            'heartbeat': [],
            'disconnected': []
        }

        self._receive_thread = None
        self._stop_receive = False
        self._lock = threading.Lock()

    def connect(self, timeout: int = 5) -> bool:
        """Connect to the device"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(timeout)
            self.socket.connect((self.ip_address, self.port))
            self.connected = True
            self.last_seen = datetime.now()

            # Start receive thread
            self._stop_receive = False
            self._receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
            self._receive_thread.start()

            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            return False

    def disconnect(self):
        """Disconnect from the device"""
        self._stop_receive = True
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None
        self.connected = False
        self._trigger_callback('disconnected', self.device_id)

    def is_connected(self) -> bool:
        """Check if connected"""
        return self.connected and self.socket is not None

    def send_packet(self, packet: ZKPacket) -> bool:
        """Send packet to device"""
        if not self.is_connected():
            return False

        try:
            data = packet.build()
            with self._lock:
                self.socket.sendall(data)
            return True
        except Exception as e:
            print(f"Send failed: {e}")
            self.disconnect()
            return False

    def send_command(self, command: int, payload: bytes = b'') -> bool:
        """Send command with auto-incrementing session ID"""
        with self._lock:
            self.session_id += 1
        packet = ZKPacket(self.session_id, command, payload)
        return self.send_packet(packet)

    def request_device_info(self) -> Optional[Dict[str, Any]]:
        """Request device information"""
        if not self.send_command(0x0001):  # CMD_DEVICE_INFO
            return None

        # For ADMS devices, device info is typically pushed automatically on connection
        # We need to wait for it
        return None  # The info will arrive via callback

    def request_attendance_logs(self) -> bool:
        """Request all attendance logs from device"""
        # Usually devices push logs automatically, but some support explicit request
        return self.send_command(0x000b)  # CMD_ATTENDANCE

    def request_all_employees(self) -> bool:
        """Request all employee data from device"""
        return self.send_command(0x000d)  # CMD_REQUEST_EMP

    def send_employee(self, employee_data: Dict[str, Any]) -> bool:
        """Send employee data to device"""
        # Build employee record (40 bytes minimum)
        payload = self._build_employee_payload(employee_data)
        return self.send_command(0x000e, payload)  # CMD_SEND_EMP

    def delete_employee(self, employee_id: str) -> bool:
        """Delete employee from device"""
        from .packet import create_delete_employee_packet
        packet = create_delete_employee_packet(self.session_id, employee_id)
        return self.send_packet(packet)

    def clear_all_data(self) -> bool:
        """Clear all data from device (use with caution)"""
        return self.send_command(0x0010)  # CMD_CLEAR_DATA

    def restart_device(self) -> bool:
        """Restart the device"""
        return self.send_command(0x0011)  # CMD_RESTART

    def ping(self) -> bool:
        """Send ping to keep connection alive"""
        return self.send_command(0x0000)  # CMD_PING

    def _build_employee_payload(self, employee_data: Dict[str, Any]) -> bytes:
        """Build employee record payload (40 bytes minimum)"""
        # ZK employee record format
        # UID (4) | Privilege (1) | Password (6) | CardNumber (4)
        # Group (1) | UserTimeFp (1) | Name (24) | Reserved (6)

        uid = employee_data.get('uid', 0)
        privilege = employee_data.get('privilege', 0)
        password = employee_data.get('password', '').encode('utf-8').ljust(6, b'\x00')[:6]
        card_number = employee_data.get('card_number', 0)
        group = employee_data.get('group', 0)
        user_time_fp = employee_data.get('user_time_fp', 0)
        name = employee_data.get('name', '').encode('utf-8').ljust(24, b'\x00')[:24]
        reserved = b'\x00' * 6

        payload = struct.pack('>I', uid)
        payload += struct.pack('>B', privilege)
        payload += password
        payload += struct.pack('>I', card_number)
        payload += struct.pack('>B', group)
        payload += struct.pack('>B', user_time_fp)
        payload += name
        payload += reserved

        return payload

    def _receive_loop(self):
        """Receive and process incoming packets"""
        buffer = b''

        while not self._stop_receive and self.socket:
            try:
                data = self.socket.recv(1024)
                if not data:
                    break

                buffer += data
                self.last_seen = datetime.now()

                # Try to parse packets from buffer
                while len(buffer) >= 8:  # At least header
                    if buffer[:8] != b'ZKAccess':
                        # Invalid header, clear buffer
                        buffer = b''
                        break

                    if len(buffer) < 28:  # Minimum full packet
                        break

                    # Extract payload length
                    try:
                        payload_length = struct.unpack('>H', buffer[26:28])[0]
                        total_length = 28 + payload_length

                        if len(buffer) < total_length:
                            break

                        # Extract packet
                        packet_data = buffer[:total_length]
                        buffer = buffer[total_length:]

                        # Parse packet
                        packet = ZKPacket.parse(packet_data)
                        if packet:
                            self._handle_packet(packet)
                    except Exception as e:
                        print(f"Packet processing error: {e}")
                        buffer = b''

            except socket.timeout:
                continue
            except Exception as e:
                print(f"Receive error: {e}")
                break

        self.disconnect()

    def _handle_packet(self, packet: ZKPacket):
        """Handle received packet"""
        if packet.command == 0x000b:  # CMD_ATTENDANCE
            attendance = parse_attendance_payload(packet.payload)
            if attendance:
                attendance['received_at'] = datetime.now()
                self._trigger_callback('attendance', attendance)

        elif packet.command == 0x000c:  # CMD_EMPLOYEE
            employee = parse_employee_payload(packet.payload)
            if employee:
                employee['received_at'] = datetime.now()
                self._trigger_callback('employee', employee)

        elif packet.command == 0x0001:  # CMD_DEVICE_INFO
            device_info = parse_device_info_payload(packet.payload)
            if device_info:
                device_info['received_at'] = datetime.now()
                self._trigger_callback('heartbeat', device_info)

        elif packet.command == 0x0040:  # CMD_ACK
            pass  # Acknowledgment received

        elif packet.command == 0x0041:  # CMD_ERROR
            print(f"Device error received: {packet.payload.hex()}")

    def on(self, event: str, callback: Callable):
        """Register event callback"""
        if event in self.callbacks:
            self.callbacks[event].append(callback)

    def off(self, event: str, callback: Callable):
        """Remove event callback"""
        if event in self.callbacks:
            if callback in self.callbacks[event]:
                self.callbacks[event].remove(callback)

    def _trigger_callback(self, event: str, data: Any):
        """Trigger event callback"""
        for callback in self.callbacks[event]:
            try:
                callback(self.device_id, data)
            except Exception as e:
                print(f"Callback error for {event}: {e}")
