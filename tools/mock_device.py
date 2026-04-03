#!/usr/bin/env python3
"""
Mock ZKTeco Device Simulator

Simulates a ZKTeco device for testing ADMS functionality.
Connects to the ADMS server and sends test data.

Usage:
    python mock_device.py --server 127.0.0.1 --port 4370
"""

import socket
import struct
import argparse
import time
import random
from datetime import datetime, timedelta
from typing import Dict, Any

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from zkteco.packet import ZKPacket, CMD_DEVICE_INFO, CMD_ATTENDANCE, CMD_EMPLOYEE


class MockZKDevice:
    """Mock ZKTeco device"""

    def __init__(self, device_id: str, server_host: str, server_port: int):
        self.device_id = device_id
        self.server_host = server_host
        self.server_port = server_port

        self.session_id = 0
        self.connected = False
        self.socket = None

        # Mock data
        self.mock_employees = [
            {'uid': 1001, 'name': 'John Doe', 'card': 12345678, 'privilege': 0},
            {'uid': 1002, 'name': 'Jane Smith', 'card': 87654321, 'privilege': 0},
            {'uid': 1003, 'name': 'Bob Johnson', 'card': 11112222, 'privilege': 1},
        ]

    def connect(self) -> bool:
        """Connect to ADMS server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.server_host, self.server_port))
            self.connected = True
            self.session_id = 0
            print(f"[{self.device_id}] Connected to {self.server_host}:{self.server_port}")
            return True
        except Exception as e:
            print(f"[{self.device_id}] Connection failed: {e}")
            return False

    def disconnect(self):
        """Disconnect from server"""
        if self.socket:
            self.socket.close()
            self.socket = None
        self.connected = False
        print(f"[{self.device_id}] Disconnected")

    def send_packet(self, packet: ZKPacket):
        """Send packet to server"""
        try:
            self.socket.sendall(packet.build())
            print(f"[{self.device_id}] Sent: {packet.command_name}")
        except Exception as e:
            print(f"[{self.device_id}] Send error: {e}")

    def send_device_info(self):
        """Send device info (simulates automatic push)"""
        payload = self._build_device_info_payload()
        packet = ZKPacket(self.session_id, CMD_DEVICE_INFO, payload)
        self.send_packet(packet)

    def send_attendance(self, employee_uid: int = None):
        """Send attendance record"""
        if employee_uid is None:
            emp = random.choice(self.mock_employees)
            employee_uid = emp['uid']

        payload = self._build_attendance_payload(employee_uid)
        packet = ZKPacket(self.session_id, CMD_ATTENDANCE, payload)
        self.send_packet(packet)
        print(f"[{self.device_id}] Attendance sent for UID {employee_uid}")

    def send_employee(self, employee: Dict[str, Any] = None):
        """Send employee record"""
        if employee is None:
            employee = random.choice(self.mock_employees)

        payload = self._build_employee_payload(employee)
        packet = ZKPacket(self.session_id, CMD_EMPLOYEE, payload)
        self.send_packet(packet)
        print(f"[{self.device_id}] Employee sent: {employee['name']}")

    def _build_device_info_payload(self) -> bytes:
        """Build device info payload (84 bytes)"""
        device_id = self.device_id.encode('utf-8').ljust(24, b'\x00')
        mac = b'\x00\x11\x22\x33\x44\x55\x66\x77\x88\x99\xAA\xBB'.ljust(12, b'\x00')
        serial = f"SN{random.randint(10000, 99999)}".encode('utf-8').ljust(24, b'\x00')
        version = b"4.5.1".ljust(24, b'\x00')

        payload = device_id + mac + serial + version
        return payload

    def _build_attendance_payload(self, uid: int) -> bytes:
        """Build attendance record payload"""
        now = datetime.now()
        year = now.year - 2000
        month = now.month
        day = now.day
        hour = now.hour
        minute = now.minute
        second = now.second

        payload = struct.pack('>I', uid)     # UID
        payload += struct.pack('>B', 0)      # Verification method (0=fp)
        payload += struct.pack('>B', 0)      # Status (0=normal)
        payload += struct.pack('>B', year)  # Year
        payload += struct.pack('>B', month) # Month
        payload += struct.pack('>B', day)   # Day
        payload += struct.pack('>B', hour)  # Hour
        payload += struct.pack('>B', minute) # Minute
        payload += struct.pack('>B', second) # Second
        payload += struct.pack('>B', 0)      # Work code
        payload += b'\x00' * 32               # Reserved

        return payload

    def _build_employee_payload(self, employee: Dict) -> bytes:
        """Build employee record payload (at least 40 bytes)"""
        uid = employee['uid']
        privilege = employee['privilege']
        password = b'000000'  # 6 bytes
        card_number = employee['card']
        group = 0
        user_time_fp = 0
        name = employee['name'].encode('utf-8').ljust(24, b'\x00')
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

    def run(self):
        """Main loop"""
        print(f"[{self.device_id}] Starting mock device...")

        if not self.connect():
            return

        try:
            # Send initial device info after connection
            time.sleep(1)
            self.send_device_info()

            # Main loop - send random data
            count = 0
            while self.connected:
                count += 1

                # Every 5-15 seconds send attendance
                if random.random() < 0.3:
                    self.send_attendance()
                    time.sleep(2)

                # Occasionally send employee update
                if count % 10 == 0 and random.random() < 0.5:
                    self.send_employee()
                    time.sleep(2)

                # Sleep random interval
                time.sleep(random.uniform(3, 8))

        except KeyboardInterrupt:
            print(f"[{self.device_id}] Shutting down...")
        except Exception as e:
            print(f"[{self.device_id}] Error: {e}")
        finally:
            self.disconnect()


def main():
    parser = argparse.ArgumentParser(description="Mock ZKTeco Device for testing")
    parser.add_argument('--server', default='127.0.0.1', help='ADMS server IP')
    parser.add_argument('--port', type=int, default=4370, help='ADMS server port')
    parser.add_argument('--device-id', default='MOCK001', help='Device ID')
    parser.add_argument('--seed', type=int, help='Random seed for reproducibility')

    args = parser.parse_args()

    if args.seed:
        random.seed(args.seed)

    device = MockZKDevice(args.device_id, args.server, args.port)
    device.run()


if __name__ == '__main__':
    main()
