import socket
import threading
import select
from typing import Dict, Optional
from PyQt5.QtCore import QThread, pyqtSignal
from . import handlers
from zkteco.packet import ZKPacket, CMD_PING, CMD_DEVICE_INFO, CMD_ACK, CMD_ERROR


class ADMSServer(QThread):
    """
    ADMS TCP Server that listens for ZKTeco device connections.
    Runs in a separate thread and emits signals for events.
    """
    started = pyqtSignal()
    stopped = pyqtSignal()
    device_connected = pyqtSignal(str, str, str)  # device_id, ip, session_id
    device_disconnected = pyqtSignal(str)  # device_id
    data_received = pyqtSignal(str, int, bytes)  # device_id, command, data
    error_occurred = pyqtSignal(str)  # error message

    def __init__(self, host: str = '0.0.0.0', port: int = 4370):
        super().__init__()
        self.host = host
        self.port = port
        self.server_socket = None
        self.running = False
        self.clients = {}  # {socket: device_info}
        self._lock = threading.Lock()

    def run(self):
        """Main server loop"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(50)
            self.server_socket.settimeout(1)

            self.running = True
            self.started.emit()
            self.error_occurred.emit(f"ADMS Server started on {self.host}:{self.port}")

            while self.running:
                try:
                    client_socket, address = self.server_socket.accept()
                    client_socket.settimeout(5)

                    # Handle new connection in separate thread
                    client_thread = threading.Thread(
                        target=self._handle_client,
                        args=(client_socket, address),
                        daemon=True
                    )
                    client_thread.start()
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.running:
                        self.error_occurred.emit(f"Accept error: {str(e)}")

        except Exception as e:
            self.error_occurred.emit(f"Server failed to start: {str(e)}")
        finally:
            self._cleanup()
            self.stopped.emit()

    def stop(self):
        """Stop the server"""
        self.running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass

        # Disconnect all clients
        with self._lock:
            for client_socket in list(self.clients.keys()):
                try:
                    client_socket.close()
                except:
                    pass
            self.clients.clear()

    def _handle_client(self, client_socket: socket.socket, address):
        """Handle individual client connection"""
        device_id = None
        session_id = 0
        buffer = b''

        try:
            ip_address = address[0]
            device_info = {
                'ip': ip_address,
                'socket': client_socket,
                'connected_at': self._current_time_str()
            }

            with self._lock:
                self.clients[client_socket] = device_info

            # First packet should be device info or ping
            while self.running:
                try:
                    data = client_socket.recv(1024)
                    if not data:
                        break

                    buffer += data

                    # Process packets
                    while len(buffer) >= 28:  # Minimum packet size
                        if buffer[:8] != b'ZKAccess':
                            # Invalid header, try to find it
                            pos = buffer.find(b'ZKAccess')
                            if pos == -1:
                                buffer = b''
                                break
                            buffer = buffer[pos:]

                        if len(buffer) < 28:
                            break

                        # Extract payload length
                        payload_len = int.from_bytes(buffer[26:28], 'big')
                        total_len = 28 + payload_len

                        if len(buffer) < total_len:
                            break

                        packet_data = buffer[:total_len]
                        buffer = buffer[total_len:]

                        # Parse packet
                        packet = ZKPacket.parse(packet_data)
                        if not packet:
                            continue

                        session_id = packet.session_id

                        # Handle first packet - usually device info
                        if not device_id and packet.command == CMD_DEVICE_INFO:
                            device_id = self._extract_device_id_from_info(packet.payload)
                            if device_id:
                                device_info['device_id'] = device_id
                                device_info['session_id'] = session_id
                                with self._lock:
                                    self.clients[client_socket]['device_id'] = device_id
                                self.device_connected.emit(device_id, ip_address, str(session_id))

                        # Process packet
                        if packet.command == CMD_PING:
                            self._send_ack(client_socket, session_id)
                        elif packet.command == CMD_DEVICE_INFO:
                            self._handle_device_info(client_socket, session_id, packet.payload)
                        elif packet.command == CMD_ATTENDANCE:
                            self._handle_attendance(client_socket, session_id, packet.payload, device_id or 'unknown')
                        elif packet.command == CMD_EMPLOYEE:
                            self._handle_employee(client_socket, session_id, packet.payload, device_id or 'unknown')
                        else:
                            self.data_received.emit(device_id or 'unknown', packet.command, packet.payload)

                except socket.timeout:
                    continue
                except Exception as e:
                    print(f"Client handling error: {e}")
                    break

        except Exception as e:
            self.error_occurred.emit(f"Client error ({address[0]}): {str(e)}")
        finally:
            # Cleanup
            with self._lock:
                if client_socket in self.clients:
                    del self.clients[client_socket]

            if device_id:
                self.device_disconnected.emit(device_id)

            try:
                client_socket.close()
            except:
                pass

    def _send_ack(self, client_socket: socket.socket, session_id: int):
        """Send acknowledgment packet"""
        ack = ZKPacket(session_id, CMD_ACK)
        ack.build()
        try:
            client_socket.sendall(ack.raw)
        except:
            pass

    def _send_error(self, client_socket: socket.socket, session_id: int, error_code: int):
        """Send error packet"""
        error = ZKPacket(session_id, CMD_ERROR)
        error.payload = struct.pack('>H', error_code)
        error.build()
        try:
            client_socket.sendall(error.raw)
        except:
            pass

    def _handle_device_info(self, client_socket: socket.socket, session_id: int, payload: bytes):
        """Handle device info packet"""
        from zkteco.packet import parse_device_info_payload
        device_info = parse_device_info_payload(payload)
        if device_info:
            self.data_received.emit(device_info.get('device_id', 'unknown'), CMD_DEVICE_INFO, payload)
        self._send_ack(client_socket, session_id)

    def _handle_attendance(self, client_socket: socket.socket, session_id: int, payload: bytes, device_id: str):
        """Handle attendance data packet"""
        from zkteco.packet import parse_attendance_payload
        attendance = parse_attendance_payload(payload)
        if attendance:
            attendance['device_id'] = device_id
            self.data_received.emit(device_id, CMD_ATTENDANCE, payload)
        self._send_ack(client_socket, session_id)

    def _handle_employee(self, client_socket: socket.socket, session_id: int, payload: bytes, device_id: str):
        """Handle employee data packet"""
        from zkteco.packet import parse_employee_payload
        employee = parse_employee_payload(payload)
        if employee:
            employee['device_id'] = device_id
            self.data_received.emit(device_id, CMD_EMPLOYEE, payload)
        self._send_ack(client_socket, session_id)

    def _extract_device_id_from_info(self, payload: bytes) -> str:
        """Extract device ID from device info payload"""
        try:
            device_id = payload[0:24].rstrip(b'\x00').decode('utf-8', errors='ignore')
            return device_id if device_id else None
        except:
            return None

    def _current_time_str(self) -> str:
        """Get current time as string"""
        from datetime import datetime
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    def get_connected_devices(self) -> Dict[str, Dict]:
        """Get all currently connected devices"""
        result = {}
        with self._lock:
            for sock, info in self.clients.items():
                if 'device_id' in info:
                    result[info['device_id']] = info.copy()
        return result

    def send_to_device(self, device_id: str, command: int, payload: bytes = b'') -> bool:
        """Send command to specific device"""
        with self._lock:
            for sock, info in self.clients.items():
                if info.get('device_id') == device_id:
                    try:
                        session_id = info.get('session_id', 0)
                        packet = ZKPacket(session_id, command, payload)
                        packet.build()
                        sock.sendall(packet.raw)
                        return True
                    except Exception as e:
                        print(f"Send to device {device_id} failed: {e}")
                        return False
        return False

    def broadcast(self, command: int, payload: bytes = b'') -> Dict[str, bool]:
        """Broadcast command to all connected devices"""
        results = {}
        with self._lock:
            for sock, info in self.clients.items():
                if 'device_id' in info:
                    device_id = info['device_id']
                    try:
                        session_id = info.get('session_id', 0)
                        packet = ZKPacket(session_id, command, payload)
                        packet.build()
                        sock.sendall(packet.raw)
                        results[device_id] = True
                    except Exception as e:
                        print(f"Broadcast to {device_id} failed: {e}")
                        results[device_id] = False
        return results


import struct  # For checksum calculation
