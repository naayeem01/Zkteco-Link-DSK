# ZKTeco ADMS Manager - User Guide

## Quick Start

1. **Extract** the downloaded ZIP file to a folder on your computer
2. **Double-click** `ZKTecoManager.exe` to launch the application
3. The application will automatically create necessary folders:
   - `data/` - Database storage
   - `backups/` - Database backups
   - `logs/` - Application logs

## First Time Setup

### 1. Configure Server Settings (Optional)
- Go to **Tools → Settings → ADMS Server**
- Set the port (default: 4370)
- Check "Auto-start" if you want the server to start automatically

### 2. Add a ZKTeco Device
There are two ways to add devices:

#### Manual Entry:
- Click **Devices** tab
- Click **Add Device**
- Enter:
  - Device ID (any name you want)
  - Name (friendly name)
  - IP Address of the device
  - Port (default: 4370)
- Click OK

#### Network Scan:
- Click **Devices** tab
- Click **Scan Network**
- The scanner will find ZKTeco devices on your local network
- Check the devices you want to add
- Click **Add Selected to Database**

### 3. Start the ADMS Server
- Go to **Tools → Start ADMS Server**
- The status bar will show "ADMS Server: Running" in green

### 4. Connect Your Devices
- Devices will automatically connect when they're powered on and on the same network
- Connected devices appear in the Devices list with "Online" status

## Features

### 📊 Dashboard
- Overview of system status
- Device statistics
- Recent attendance activity

### 📱 Devices
- View all configured devices
- Add/Edit/Remove devices
- Scan network for new devices
- Ping devices to check connectivity
- View connection status and last seen

### 👥 Employees
- Manage employee records
- Import from CSV
- Pull employees from connected devices
- Push employees to devices
- View and edit employee details

### ⏰ Attendance
- View attendance logs
- Filter by date, employee, or device
- Export to CSV or Excel
- Print attendance reports

### 📺 Live Monitor
- Real-time monitoring of attendance events
- See check-ins as they happen
- View employee names and timestamps

### ☁️ Cloud Sync
- Sync data to cloud server (if configured)
- Automatic sync scheduling
- Conflict resolution

### 🔧 Testing
- Advanced testing tools
- Send test commands to devices
- Debug connectivity issues

## Tips

1. **Network Configuration**: Make sure your ZKTeco devices are on the same network as this computer. Port 4370 must be open (no firewall blocking).

2. **Device IDs**: Each device needs a unique Device ID. This can be any name you choose.

3. **Automatic Discovery**: The "Scan Network" feature can find ZKTeco devices automatically. Just make sure they're powered on and connected.

4. **Backups**: The application automatically backs up the database. You can also create manual backups from the File menu.

5. **Logs**: Check the `logs/` folder if you encounter issues. Log files contain detailed information.

## Troubleshooting

### Application won't start
- Make sure you have the **Microsoft Visual C++ Redistributable** installed
- Download from: https://aka.ms/vs/17/release/vc_redist.x64.exe
- Try running as Administrator

### Can't find devices during scan
- Ensure devices are powered on and connected to the same network
- Check that port 4370 is not blocked by firewall
- Try manually entering the IP address if you know it

### Server won't start
- Port 4370 might be in use by another application
- Change the port in Settings → ADMS Server
- Check if another instance of the app is already running

### Devices connect but no data
- Make sure the device is configured to use ADMS protocol
- Check device network settings (should point to this computer's IP)
- Verify the device firmware supports ADMS push protocol

### "DLL not found" error
- Install the **Microsoft Visual C++ Redistributable** (link above)
- This is required by PyQt5 and other dependencies

## Support

For issues, feature requests, or questions:
- GitHub Issues: https://github.com/naayeem01/Zkteco-Link-DSK/issues
- Documentation: See `README.md` and `QUICKSTART.md` in the source repository

## System Requirements

**Minimum:**
- Windows 10 or later (64-bit)
- 4 GB RAM
- 500 MB free disk space
- Network connection for device communication

**Recommended:**
- Windows 10/11 (64-bit)
- 8 GB RAM
- 1 GB free disk space (for logs and backups)

---

**Version**: 1.0.0
**Developed by**: TNXBD IT SOLUTION
**License**: Proprietary
