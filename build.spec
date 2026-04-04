# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('config.ini', '.'),
        ('database/schema.sql', 'database'),
        ('resources', 'resources'),
    ],
    hiddenimports=[
        'PyQt5',
        'PyQt5.QtCore',
        'PyQt5.QtGui',
        'PyQt5.QtWidgets',
        'PyQt5.QtNetwork',
        'PyQt5.QtSvg',
        'pandas',
        'openpyxl',
        'pytz',
        'requests',
        'socket',
        'struct',
        'datetime',
        'threading',
        'sqlite3',
        'json',
        'csv',
        'os',
        'sys',
        'logging',
        'traceback',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

# PyQt5 plugins - important for the application to work
for plugin in ['platforms', 'styles', 'imageformats']:
    a.datas += Tree(
        f'C:\\Users\\SAYEM\\AppData\\Local\\Programs\\Python\\Python311\\Lib\\site-packages\\PyQt5\\Qt\\plugins\\{plugin}',
        prefix=f'PyQt5\\Qt\\plugins\\{plugin}',
    )

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='ZKTecoManager',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Set to True if you want console window for debugging
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # You can add an .ico file here: icon='app.ico'
)
