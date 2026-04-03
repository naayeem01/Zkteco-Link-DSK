# Quick Start Guide

## Prerequisites

- **Python 3.8+** must be installed on your system
- Verify by running: `python --version` or `python3 --version`

## Installation Steps

### 1. Install Dependencies

Open terminal/command prompt in the project folder:

```bash
pip install -r requirements.txt
```

Or manually:
```bash
pip install PyQt5 requests pandas openpyxl pytz
```

### 2. Run the Application

```bash
python main.py
```

If `python` doesn't work, try:
```bash
python3 main.py
```

or

```bash
python -m gui.main_window
```

### 3. Configure Application

On first launch:
- Configuration file `config.ini` is auto-generated
- Default ADMS server starts automatically on port 4370
- No cloud server configured yet (optional)

### 4. Add Your Device

1. Go to **Devices** tab
2. Click **Add Device**
3. Enter:
   - **Device ID**: Any unique name (e.g., "ZK400")
   - **Name**: Friendly name (e.g., "Main Entrance")
   - **IP Address**: The device IP address
   - **Port**: Usually 4370 (default)
4. Click OK

### 5. Configure Device

On your physical ZKTeco device:

1. Enter device menu (usually requires admin password)
2. Go to **Communication** or **Network** settings
3. Enable **ADMS** or **Push** mode
4. Set **Server IP** to this computer's IP address
5. Set **Server Port** to 4370
6. Save and reboot device (if needed)

The device should connect automatically. Check **Live Monitor** tab to see connection.

### 6. Optional: Configure Cloud Sync

If you have a cloud server:

1. Go to **Cloud Sync** tab
2. Enter **Server URL**: `https://your-server.com/api`
3. Enter **API Key**
4. Click **Connect**
5. Enable **Auto-sync** and set interval

## Testing Without Device

You can use the mock device simulator to test:

```bash
# Terminal 1: Start the application (ADMS server on port 4370)
python main.py

# Terminal 2: Start mock device
python tools/mock_device.py --server 127.0.0.1 --port 4370 --device-id TEST001
```

The mock device will:
- Connect to the ADMS server
- Send device info immediately
- Periodically send attendance and employee data

## Troubleshooting

### Python not found
- Install Python from python.org
- Check "Add Python to PATH" during installation
- Restart terminal after installation

### Missing dependencies
- Run: `pip install --upgrade pip`
- Then: `pip install -r requirements.txt`

### Port already in use
- Port 4370 may be used by another application
- Change in `config.ini` under `[server]` section:
  ```
  [server]
  port=5000
  ```

### Device not connecting
1. Check firewall allows port 4370 inbound
2. Verify device IP is correct
3. Ping the computer from the device (if possible)
4. Check computer's IP address (`ipconfig` on Windows)
5. Make sure device is in ADMS push mode, not TCP client mode

### Import errors
Ensure you're in the project directory:
```bash
cd D:\ZktecoLink\zkteco_desktop
python main.py
```

### Cannot see employee names
- Employee data must be received from device first
- Check **Live Monitor** for incoming employee data
- Or manually add employees in **Employees** tab

### Database locked
- Close any other program accessing the database
- Check permissions in `data/` folder
- Restart the application

## Project Structure

```
zkteco_desktop/
├── main.py              ← Start here
├── config.ini           ← Auto-generated configuration
├── requirements.txt     ← Python dependencies
├── README.md           ← Full documentation
├── QUICKSTART.md       ← This file
├── database/           ← SQLite operations
├── zkteco/             ← Protocol implementation
├── server/             ← ADMS TCP server
├── sync/               ← Cloud sync
├── workers/            ← Background threads
├── gui/                ← All UI components
├── utils/              ← Helpers
├── tools/              ← Utilities like mock_device.py
├── tests/              ← Test files
├── data/               ← Database (auto-created)
├── backups/            ← Backups (auto-created)
└── logs/               ← Log files (auto-created)
```

## Next Steps

1. Add all your devices
2. Pull employee data from devices
3. Start monitoring attendance
4. Configure regular backups
5. Set up cloud sync if needed
6. Customize settings for your workflow

## Getting Help

- Check `logs/` directory for error logs
- Use **Testing** tab for diagnostics
- Review README.md for detailed documentation
- Test with `mock_device.py` if no physical device available

## For Developers

### Code Structure

- **Main Window** (`gui/main_window.py`) - App entry, orchestrates components
- **Database Manager** (`database/manager.py`) - All DB operations
- **ADMS Server** (`server/adms_server.py`) - TCP listener
- **Cloud Sync** (`sync/cloud_sync.py`) - REST API client
- **Workers** - Threads for background tasks

### Adding Features

1. All database changes: update `database/schema.sql`
2. Protocol commands: add to `zkteco/packet.py`
3. New GUI tabs: create in `gui/` directory
4. Background workers: add in `workers/`

### Debugging

Enable debug logging in `config.ini`:
```ini
[logging]
level=DEBUG
```

Log files are in `logs/zkteco_adms.log`.
