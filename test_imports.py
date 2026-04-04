#!/usr/bin/env python
"""
Test script to verify all imports before building with PyInstaller.
This helps catch missing modules that PyInstaller might not detect.
"""

import sys
import importlib

# List of all modules that should be importable
MODULES_TO_TEST = [
    'PyQt5',
    'PyQt5.QtCore',
    'PyQt5.QtGui',
    'PyQt5.QtWidgets',
    'requests',
    'pandas',
    'openpyxl',
    'pytz',
    'sqlite3',
    'socket',
    'struct',
    'datetime',
    'threading',
    'json',
    'csv',
    'os',
    'sys',
    'logging',
    'traceback',
]

# Project modules
PROJECT_MODULES = [
    'database.manager',
    'gui.main_window',
    'gui.device_widget',
    'gui.employee_widget',
    'gui.attendance_widget',
    'gui.dashboard',
    'server.adms_server',
    'workers.device_worker',
    'zkteco.packet',
    'zkteco.device',
    'zkteco.network_scanner',
    'utils.logger',
    'utils.config',
    'utils.validators',
]

print("=" * 60)
print("Testing Import Compatibility for PyInstaller Build")
print("=" * 60)

all_ok = True

print("\n1. Testing standard library and third-party modules:")
for module in MODULES_TO_TEST:
    try:
        importlib.import_module(module)
        print(f"  [OK] {module}")
    except ImportError as e:
        print(f"  [FAIL] {module} - {e}")
        all_ok = False

print("\n2. Testing project modules:")
for module in PROJECT_MODULES:
    try:
        importlib.import_module(module)
        print(f"  [OK] {module}")
    except ImportError as e:
        print(f"  [FAIL] {module} - {e}")
        all_ok = False

print("\n" + "=" * 60)
if all_ok:
    print("SUCCESS: All modules can be imported!")
    print("You can proceed with PyInstaller build.")
    sys.exit(0)
else:
    print("FAILURE: Some modules failed to import.")
    print("Fix the issues before building.")
    sys.exit(1)
