#!/usr/bin/env python3
"""
Test ADMS packet parsing and building
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from zkteco.packet import ZKPacket, parse_attendance_payload, parse_employee_payload


def test_packet_build_parse():
    """Test packet build and parse cycle"""
    print("Testing packet build/parse...")

    # Create packet
    original = ZKPacket(12345, 0x000b, b'\x01\x02\x03\x04')
    built = original.build()

    # Parse it
    parsed = ZKPacket.parse(built)

    assert parsed.session_id == original.session_id, "Session ID mismatch"
    assert parsed.command == original.command, "Command mismatch"
    assert parsed.payload == original.payload, "Payload mismatch"

    print("  Packet build/parse: OK")

    # Check checksum is generated
    assert original.checksum > 0, "Checksum not generated"

    print("  Checksum generation: OK")


def test_attendance_parsing():
    """Test attendance record parsing"""
    print("Testing attendance parsing...")

    # Build mock attendance payload
    payload = b'\x00\x00\x04\xd2'  # UID = 1234
    payload += b'\x00'              # Verification = 0
    payload += b'\x00'              # Status = 0
    payload += b'\x12'              # Year = 18 (2018)
    payload += b'\x05'              # Month = 5
    payload += b'\x15'              # Day = 21
    payload += b'\x0a'              # Hour = 10
    payload += b'\x30'              # Minute = 48
    payload += b'\x00'              # Second = 0
    payload += b'\x00'              # Work code
    payload += b'\x00' * 32         # Reserved

    result = parse_attendance_payload(payload)

    assert result['uid'] == 1234, f"UID incorrect: {result['uid']}"
    assert result['verification_method'] == 0, f"Verification incorrect: {result['verification_method']}"
    assert result['year'] == 2018, f"Year incorrect: {result['year']}"
    assert result['month'] == 5, f"Month incorrect: {result['month']}"
    assert result['day'] == 21, f"Day incorrect: {result['day']}"
    assert result['hour'] == 10, f"Hour incorrect: {result['hour']}"

    print("  Attendance parsing: OK")


def test_employee_parsing():
    """Test employee record parsing"""
    print("Testing employee parsing...")

    # Build mock employee payload
    payload = b'\x00\x00\x04\xd2'  # UID = 1234
    payload += b'\x00'              # Privilege
    payload += b'123456'            # Password (6 bytes)
    payload += b'\x00\x00\xbc\x71'  # Card number = 48193
    payload += b'\x00'              # Group
    payload += b'\x00'              # UserTimeFp
    name = "Test User"
    payload += name.encode('utf-8').ljust(24, b'\x00')
    payload += b'\x00' * 6           # Reserved

    result = parse_employee_payload(payload)

    assert result['uid'] == 1234, f"UID incorrect: {result['uid']}"
    assert result['name'] == name, f"Name incorrect: {result['name']}"
    assert result['card_number'] == 48193, f"Card number incorrect: {result['card_number']}"
    assert result['privilege'] == 0, f"Privilege incorrect: {result['privilege']}"

    print("  Employee parsing: OK")


def test_ack_packet():
    """Test ACK packet creation"""
    print("Testing ACK packet...")

    from zkteco.packet import create_ack_packet
    ack = create_ack_packet(5678)

    assert ack.command == 0x0040, "ACK command incorrect"
    assert ack.session_id == 5678, "Session ID incorrect"

    built = ack.build()
    assert len(built) >= 28, "ACK packet too short"

    print("  ACK packet: OK")


def main():
    print("=" * 50)
    print("ZKTeco ADMS Packet Tests")
    print("=" * 50)

    try:
        test_packet_build_parse()
        test_attendance_parsing()
        test_employee_parsing()
        test_ack_packet()

        print("\n" + "=" * 50)
        print("All tests passed!")
        print("=" * 50)
        return 0

    except AssertionError as e:
        print(f"\nTest failed: {e}")
        return 1
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
