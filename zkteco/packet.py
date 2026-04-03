import struct
import hashlib
from typing import Tuple, Optional, Dict, Any
from datetime import datetime


# ZKTeco ADMS Protocol Constants
ZK_HEADER = b'ZKAccess'
HEADER_SIZE = 8
SESSION_ID_SIZE = 4
COMMAND_SIZE = 2
CHECKSUM_SIZE = 2
PAYLOAD_LENGTH_SIZE = 2

# Command Codes
CMD_PING = 0x0000
CMD_DEVICE_INFO = 0x0001
CMD_REG_EVENT = 0x0002  # Not used in ADMS
CMD_ATTENDANCE = 0x000b
CMD_EMPLOYEE = 0x000c
CMD_REQUEST_EMP = 0x000d  # Request employee data
CMD_SEND_EMP = 0x000e    # Send employee data to device
CMD_DELETE_EMP = 0x000f  # Delete employee from device
CMD_CLEAR_DATA = 0x0010  # Clear all data from device
CMD_RESTART = 0x0011     # Restart device
CMD_ACK = 0x0040         # Acknowledgment
CMD_ERROR = 0x0041       # Error response

# Verification methods
VERIFY_FP = 0
VERIFY_CARD = 1
VERIFY_PASSWORD = 2
VERIFY_FACE = 3

# Status codes
STATUS_SUCCESS = 0
STATUS_FAILED = 1
STATUS_TIMEOUT = 2

# Attendance status
ATTENDANCE_NORMAL = 0
ATTENDANCE_CHECKIN = 1
ATTENDANCE_CHECKOUT = 2
ATTENDANCE_BREAKOUT = 3
ATTENDANCE_BREAKIN = 4


class ZKPacket:
    """Represents a ZKTeco ADMS protocol packet"""

    def __init__(self, session_id: int = 0, command: int = 0,
                 payload: bytes = b'', raw: bytes = None):
        self.session_id = session_id
        self.command = command
        self.payload = payload or b''
        self.raw = raw
        self.checksum = 0

    @classmethod
    def parse(cls, data: bytes) -> Optional['ZKPacket']:
        """Parse raw bytes into a ZKPacket"""
        try:
            if len(data) < HEADER_SIZE + SESSION_ID_SIZE + COMMAND_SIZE + CHECKSUM_SIZE + PAYLOAD_LENGTH_SIZE:
                return None

            # Check header
            header = data[:HEADER_SIZE]
            if header != ZK_HEADER:
                return None

            # Extract fields
            offset = HEADER_SIZE
            session_id = struct.unpack('>I', data[offset:offset+SESSION_ID_SIZE])[0]
            offset += SESSION_ID_SIZE

            command = struct.unpack('>H', data[offset:offset+COMMAND_SIZE])[0]
            offset += COMMAND_SIZE

            # Checksum (we'll recalculate anyway)
            checksum = struct.unpack('>H', data[offset:offset+CHECKSUM_SIZE])[0]
            offset += CHECKSUM_SIZE

            payload_length = struct.unpack('>H', data[offset:offset+PAYLOAD_LENGTH_SIZE])[0]
            offset += PAYLOAD_LENGTH_SIZE

            payload = data[offset:offset+payload_length]

            packet = cls(session_id, command, payload, data)
            packet.checksum = checksum

            return packet
        except Exception as e:
            print(f"Packet parsing error: {e}")
            return None

    def build(self, recalc_checksum: bool = True) -> bytes:
        """Build packet bytes"""
        payload_length = len(self.payload)

        if recalc_checksum:
            self._calculate_checksum()

        # Build packet
        packet = ZK_HEADER
        packet += struct.pack('>I', self.session_id)
        packet += struct.pack('>H', self.command)
        packet += struct.pack('>H', self.checksum)
        packet += struct.pack('>H', payload_length)
        packet += self.payload

        self.raw = packet
        return packet

    def _calculate_checksum(self):
        """Calculate checksum as sum of all bytes before checksum field"""
        # Build without checksum
        temp = ZK_HEADER
        temp += struct.pack('>I', self.session_id)
        temp += struct.pack('>H', self.command)

        # Sum all bytes
        total = sum(temp)
        self.checksum = total & 0xFFFF

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for debugging"""
        return {
            'session_id': self.session_id,
            'command': self.command,
            'command_name': get_command_name(self.command),
            'payload_length': len(self.payload),
            'payload_hex': self.payload.hex() if self.payload else '',
            'checksum': self.checksum
        }


def create_ping_packet(session_id: int) -> ZKPacket:
    """Create a ping/keepalive packet"""
    return ZKPacket(session_id, CMD_PING)

def create_device_info_request(session_id: int) -> ZKPacket:
    """Create device info request packet"""
    return ZKPacket(session_id, CMD_DEVICE_INFO)

def create_ack_packet(session_id: int, command: int = CMD_ACK) -> ZKPacket:
    """Create acknowledgment packet"""
    return ZKPacket(session_id, command)

def create_error_packet(session_id: int, error_code: int) -> ZKPacket:
    """Create error response packet"""
    payload = struct.pack('>H', error_code)
    return ZKPacket(session_id, CMD_ERROR, payload)

def create_request_employees_packet(session_id: int) -> ZKPacket:
    """Request all employees from device"""
    return ZKPacket(session_id, CMD_REQUEST_EMP)

def create_delete_employee_packet(session_id: int, employee_id: str) -> ZKPacket:
    """Create packet to delete employee from device"""
    # Employee ID should be encoded as bytes (typically 24 bytes for name or 9 bytes for ID)
    emp_bytes = employee_id.encode('utf-8').ljust(24, b'\x00')
    payload = emp_bytes
    return ZKPacket(session_id, CMD_DELETE_EMP, payload)


def parse_attendance_payload(payload: bytes) -> Dict[str, Any]:
    """Parse attendance record from payload"""
    if len(payload) < 40:  # Minimum attendance record size
        return {}

    try:
        # Attendance record structure (from ZKAccess manual)
        # UID (4 bytes) | Verification (1) | Status (1) | Year (1) | Month (1) | Day (1)
        # Hour (1) | Minute (1) | Second (1) | WorkCode (1) | Reserved (32 bytes)

        uid = struct.unpack('>I', payload[0:4])[0]
        verification = struct.unpack('>B', payload[4:5])[0]
        status = struct.unpack('>B', payload[5:6])[0]
        year = struct.unpack('>B', payload[6:7])[0] + 2000
        month = struct.unpack('>B', payload[7:8])[0]
        day = struct.unpack('>B', payload[8:9])[0]
        hour = struct.unpack('>B', payload[9:10])[0]
        minute = struct.unpack('>B', payload[10:11])[0]
        second = struct.unpack('>B', payload[11:12])[0]
        workcode = struct.unpack('>B', payload[12:13])[0]
        reserved = payload[13:45]  # 32 bytes

        # Build datetime
        try:
            timestamp = datetime(year, month, day, hour, minute, second)
        except ValueError:
            timestamp = None

        return {
            'uid': uid,
            'verification_method': verification,
            'status': status,
            'timestamp': timestamp,
            'work_code': workcode,
            'reserved': reserved.hex() if reserved else ''
        }
    except Exception as e:
        print(f"Attendance parse error: {e}")
        return {}


def parse_employee_payload(payload: bytes) -> Dict[str, Any]:
    """Parse employee record from payload"""
    if len(payload) < 40:  # Minimum employee record size
        return {}

    try:
        # Employee record structure
        # UID (4) | Privilege (1) | Password (6) | CardNumber (4)
        # Group (1) | UserTimeFp (1) | Name (24) | Reserved (6)

        uid = struct.unpack('>I', payload[0:4])[0]
        privilege = struct.unpack('>B', payload[4:5])[0]
        password = payload[5:11].rstrip(b'\x00').decode('utf-8', errors='ignore')
        card_number = struct.unpack('>I', payload[11:15])[0]
        group = struct.unpack('>B', payload[15:16])[0]
        user_time_fp = struct.unpack('>B', payload[16:17])[0]
        name = payload[17:41].rstrip(b'\x00').decode('utf-8', errors='ignore')
        reserved = payload[41:47]  # 6 bytes

        return {
            'uid': uid,
            'privilege': privilege,
            'password': password,
            'card_number': card_number,
            'group': group,
            'user_time_fp': user_time_fp,
            'name': name,
            'reserved': reserved.hex() if reserved else ''
        }
    except Exception as e:
        print(f"Employee parse error: {e}")
        return {}


def parse_device_info_payload(payload: bytes) -> Dict[str, Any]:
    """Parse device info from payload"""
    try:
        # Device info structure
        # Device ID (24 bytes) | MAC (12 bytes) | SN (24 bytes) | Version (24 bytes)

        device_id = payload[0:24].rstrip(b'\x00').decode('utf-8', errors='ignore')
        mac = payload[24:36].rstrip(b'\x00').decode('utf-8', errors='ignore')
        serial = payload[36:60].rstrip(b'\x00').decode('utf-8', errors='ignore')
        version = payload[60:84].rstrip(b'\x00').decode('utf-8', errors='ignore')

        return {
            'device_id': device_id,
            'mac_address': mac,
            'serial_number': serial,
            'firmware_version': version
        }
    except Exception as e:
        print(f"Device info parse error: {e}")
        return {}


def get_command_name(command: int) -> str:
    """Get human-readable command name"""
    command_map = {
        CMD_PING: 'PING',
        CMD_DEVICE_INFO: 'DEVICE_INFO',
        CMD_ATTENDANCE: 'ATTENDANCE',
        CMD_EMPLOYEE: 'EMPLOYEE',
        CMD_REQUEST_EMP: 'REQUEST_EMP',
        CMD_SEND_EMP: 'SEND_EMP',
        CMD_DELETE_EMP: 'DELETE_EMP',
        CMD_CLEAR_DATA: 'CLEAR_DATA',
        CMD_RESTART: 'RESTART',
        CMD_ACK: 'ACK',
        CMD_ERROR: 'ERROR',
    }
    return command_map.get(command, f'UNKNOWN_0x{command:04x}')
