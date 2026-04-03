#!/usr/bin/env python3
"""
Quick test to verify all imports work correctly
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def test_imports():
    """Test that all major modules can be imported"""
    print("Testing imports...")

    try:
        print("  - ConfigManager...", end=" ")
        from utils.config import ConfigManager
        config = ConfigManager()
        print("OK")
    except Exception as e:
        print(f"FAIL: {e}")
        return False

    try:
        print("  - DatabaseManager...", end=" ")
        from database.manager import DatabaseManager
        db = DatabaseManager(':memory:')  # In-memory for testing
        print("OK")
        db.connection.close()
    except Exception as e:
        print(f"FAIL: {e}")
        return False

    try:
        print("  - ZKPacket...", end=" ")
        from zkteco.packet import ZKPacket, parse_attendance_payload
        packet = ZKPacket(1, 0x0000)
        packet.build()
        print("OK")
    except Exception as e:
        print(f"FAIL: {e}")
        return False

    try:
        print("  - APIClient...", end=" ")
        from sync.api_client import APIClient
        print("OK")
    except Exception as e:
        print(f"FAIL: {e}")
        return False

    try:
        print("  - CloudSync...", end=" ")
        from sync.cloud_sync import CloudSync
        print("OK")
    except Exception as e:
        print(f"FAIL: {e}")
        return False

    try:
        print("  - BackupManager...", end=" ")
        from utils.backup_manager import BackupManager
        print("OK")
    except Exception as e:
        print(f"FAIL: {e}")
        return False

    try:
        print("  - ADMSServer...", end=" ")
        from server.adms_server import ADMSServer
        print("OK")
    except Exception as e:
        print(f"FAIL: {e}")
        return False

    try:
        print("  - ZKDevice...", end=" ")
        from zkteco.device import ZKDevice
        print("OK")
    except Exception as e:
        print(f"FAIL: {e}")
        return False

    try:
        print("  - PyQt5 components...", end=" ")
        from PyQt5.QtWidgets import QApplication, QMainWindow
        print("OK")
    except Exception as e:
        print(f"FAIL: {e}")
        return False

    print("\nAll imports successful!")
    return True


if __name__ == '__main__':
    success = test_imports()
    sys.exit(0 if success else 1)
