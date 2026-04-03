# ZKTeco ADMS Manager

A desktop application for managing ZKTeco biometric devices with ADMS (Automatic Data Management System) push protocol support.

## Features

- **ADMS Server**: Listens for device connections on port 4370 (configurable)
- **Device Management**: Add, edit, remove, and monitor device status
- **Employee Management**: CRUD operations, photo support, CSV export
- **Attendance Logs**: View, filter, and export attendance records
- **Live Monitoring**: Real-time event viewing with filtering
- **Cloud Sync**: REST API integration with backup before sync
- **Auto Backup**: Scheduled database backups with compression and retention
- **Testing Tools**: Ping, device info, data integrity checks, packet testing

## Requirements

- Python 3.8 or higher
- PyQt5
- SQLite3 (built-in)
- Optional: pandas, openpyxl (for Excel export)

## Installation

1. Clone or download this repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   python main.py
   ```

## Configuration

Configuration is stored in `config.ini`. Key settings:

- **[server]**: ADMS server host, port, autostart
- **[cloud]**: Cloud server endpoint, API key, auto-connect
- **[database]**: Database path, backup settings
- **[backup]**: Backup directory, interval, retention, compression
- **[sync]**: Auto-sync interval, what to sync, conflict resolution
- **[logging]**: Log level, file rotation settings

## Usage

### Starting the Application

1. Run `python main.py`
2. The ADMS server starts automatically (can be disabled in settings)
3. Configure cloud server if needed (Cloud Sync tab)
4. Add devices via Devices tab

### Device Setup

1. Go to **Devices** tab
2. Click **Add Device**
3. Enter:
   - Device ID: Any unique identifier
   - Name: Friendly name
   - IP Address: Device IP (must be reachable)
   - Port: Default 4370
4. Click OK

### Connecting Devices

The ADMS server listens on port 4370. On your ZKTeco device:

1. Configure device to use "push" or "ADMS" mode
2. Set server IP to this computer's IP
3. Set server port to 4370
4. Enable ADMS push
5. The device should connect automatically

### Employee Management

1. Go to **Employees** tab
2. Add employees manually or pull from device
3. Photos can be added (stored in database)
4. Export to CSV if needed

### Attendance

1. Go to **Attendance** tab
2. Set date range filter
3. View records with employee names
4. Export to CSV or Excel

### Cloud Sync

1. Go to **Cloud Sync** tab
2. Enter server URL and API key
3. Click **Connect**
4. Configure auto-sync interval
5. Click **Sync Now** for immediate sync

#### Server API Requirements

Your server must implement:

- `POST /api/attendance/bulk` - Receive attendance logs
- `POST /api/employees/bulk` - Receive employee data
- `POST /api/devices/sync` - Receive device info
- `GET /api/updates?since=<timestamp>` - Fetch updates
- `GET /api/health` - Health check endpoint

### Live Monitor

**Live Monitor** tab shows real-time events:
- Attendance records
- Employee data
- Device heartbeats

Useful for debugging and tracking device activity.

### Testing Tools

**Testing** tab provides diagnostic tools:

- **Ping**: Test connection to device
- **Get Device Info**: Request device information
- **Request Attendance**: Pull attendance logs
- **Request Employees**: Pull employee data
- **Custom Packet**: Send raw command
- **Data Integrity**: Check for inconsistencies
- **Database Integrity**: Verify SQLite database
- **Benchmark**: Performance testing

### Backup and Restore

**Automatic Backups:**
- Daily (configurable) to `backups/` directory
- Compressed with gzip
- Retention policy (default 30 days)
- Optional: backup before each sync

**Manual Backup:**
File → Backup Database

**Restore:**
File → Restore Backup → Select backup file

## File Structure

```
zkteco_desktop/
├── main.py                 # Application entry point
├── config.ini              # Configuration (auto-generated)
├── requirements.txt        # Python dependencies
├── database/
│   ├── schema.sql          # SQLite schema
│   └── manager.py          # Database operations
├── zkteco/
│   ├── packet.py           # ADMS protocol implementation
│   └── device.py           # Device communication class
├── server/
│   └── adms_server.py      # TCP server for device connections
├── sync/
│   ├── api_client.py       # REST API client
│   └── cloud_sync.py       # Sync manager
├── workers/
│   ├── device_worker.py    # Background device handler
│   ├── sync_worker.py      # Background sync handler
│   └── monitor_worker.py   # Monitoring thread
├── gui/
│   ├── main_window.py      # Main window
│   ├── dashboard.py        # Dashboard widget
│   ├── device_widget.py    # Device management
│   ├── employee_widget.py  # Employee management
│   ├── attendance_widget.py # Attendance logs
│   ├── monitoring_widget.py # Live monitoring
│   ├── sync_widget.py      # Cloud sync UI
│   └── testing_widget.py   # Testing tools
├── utils/
│   ├── config.py           # Config loader
│   ├── logger.py           # Logging system
│   ├── validators.py       # Input validation
│   ├── helpers.py          # Helper functions
│   └── backup_manager.py   # Backup operations
├── data/
│   └── zkteco.db          # SQLite database (auto-created)
├── backups/               # Database backups
└── logs/                  # Application logs
```

## Troubleshooting

### Device won't connect

1. Check device IP is reachable (ping)
2. Check firewall allows port 4370 inbound
3. Verify device is configured for ADMS push mode
4. Check application logs in Logs tab or log files

### Cloud sync failing

1. Verify server URL is correct (include https:// if secure)
2. Check API key is valid
3. Test connectivity (button in Cloud Sync tab)
4. Check internet connection

### Database locked errors

1. Ensure no other process is accessing the database
2. Check permissions on data directory
3. Try restarting the application

### Performance issues

1. Enable database vacuuming periodically
2. Limit attendance log queries with date filters
3. Adjust log retention in settings
4. Consider pruning old logs

## Advanced Configuration

### Changing ADMS Port

Edit `config.ini`:

```ini
[server]
port=4370
```

### Changing Backup Location

```ini
[backup]
backup_dir=/path/to/backups/
```

### Custom Log Levels

```ini
[logging]
level=DEBUG  # or INFO, WARNING, ERROR, CRITICAL
```

## Building Executable

You can create a standalone executable using PyInstaller:

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name="ZKTecoADMS" main.py
```

Or use the provided build script:

```bash
./build.sh  # On Linux/Mac
build.bat   # On Windows
```

## Security Notes

- API keys are stored in the SQLite database (config table)
- Consider using environment variables for production
- backups may contain sensitive employee data - secure appropriately
- ADMS protocol has no encryption - use on trusted network only

## License

This software is provided as-is for use with ZKTeco devices.
ZKTeco is a trademark of ZKTeco Inc.

## Support

For issues, feature requests, or contributions:
- Create an issue on GitHub
- Check logs in `logs/` directory for errors
