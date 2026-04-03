# ZKTeco ADMS Manager - Installation Checklist

**Print this page and check off each step as you complete it.**

---

## Pre-Installation Checklist

- [ ] I have Windows 10 or 11 (or Windows 7/8)
- [ ] I have at least 500 MB free disk space
- [ ] I have internet connection (for downloading)
- [ ] My computer is connected to the same network as my ZKTeco device (if I have a device)
- [ ] I know my ZKTeco device's IP address (optional - can find later)

---

## Part 1: Install Python

- [ ] Go to https://www.python.org/downloads/
- [ ] Click big yellow "Download Python" button
- [ ] Wait for download to complete
- [ ] Double-click the downloaded file
- [ ] **CRITICAL:** Check box that says "Add Python to PATH"
- [ ] Click "Install Now"
- [ ] Wait for installation (2 minutes)
- [ ] Click "Close" when done

**Test Python:**
- [ ] Press Windows Key + R
- [ ] Type `cmd` and press Enter
- [ ] Type `python --version` and press Enter
- [ ] I see a version number like "Python 3.10.5"
- [ ] If yes, Python installed successfully ✓

---

## Part 2: Get the Software

- [ ] I have the ZKTeco ADMS Manager files (either ZIP or extracted folder)
- [ ] I have extracted/unzipped the files to: `_____________`
  *(Write your folder path here)*
- [ ] The folder contains: `main.py`, `requirements.txt`, `config.ini`
- [ ] I moved the folder to a convenient location (like Documents or Desktop)

---

## Part 3: Install Components

- [ ] Open Command Prompt (press Windows+R, type `cmd`, Enter)
- [ ] Navigate to software folder:
  ```
  cd [path to your folder]
  ```
  Example: `cd Documents\zkteco_desktop`
- [ ] Type `dir` to confirm I'm in the right folder (should see main.py)
- [ ] Run: `pip install -r requirements.txt`
- [ ] Wait 2-3 minutes (lots of text scrolling is normal)
- [ ] I see "Successfully installed ..." at the end
- [ ] If I see errors, I try again or get help

**Test installation:**
- [ ] Type: `python -c "import PyQt5; print('OK')"`
- [ ] I see `OK` printed

---

## Part 4: Run the Application

- [ ] In Command Prompt (still in software folder), type: `python main.py`
- [ ] A window opens with tabs: Dashboard, Devices, Employees, etc.
- [ ] I see status bar at bottom saying "ADMS Server: Running"
- [ ] The window stays open (doesn't immediately close)

**First run creates these folders:**
- [ ] `data/` folder exists (has `zkteco.db` file)
- [ ] `logs/` folder exists
- [ ] `backups/` folder exists
- [ ] `config.ini` file exists

✓ Software is running!

---

## Part 5: Basic Configuration (Optional)

- [ ] Click **Tools** → **Settings** in the software
- [ ] [Optional] Change theme to Dark (already default)
- [ ] [Optional] Confirm port is 4370
- [ ] Click **OK** to save
- [ ] Close and restart software (optional)

---

## Part 6: Connect Your ZKTeco Device (If You Have One)

### Step A: Find Computer IP Address
- [ ] Open Command Prompt (cmd)
- [ ] Type `ipconfig` and press Enter
- [ ] Find "IPv4 Address" (looks like 192.168.x.x or 10.0.x.x)
- [ ] Write it down: `__________`
- [ ] Close Command Prompt when done

### Step B: Add Device in Software
- [ ] Go to **Devices** tab (click on it)
- [ ] Click **Add Device** button (top left)
- [ ] Fill in:
  - Device ID: `MyZKDevice` (or any name)
  - Name: `Main Device` (or any description)
  - IP Address: `192.168.1.100` (or your device's IP)
  - Port: `4370`
- [ ] Click **OK**
- [ ] Device appears in the list

### Step C: Configure Physical Device
- [ ] On your ZKTeco device, press **Menu**
- [ ] Enter admin password (try 1234, 0, or your actual password)
- [ ] Go to **Communication** or **Network** settings
- [ ] Find **ADMS** or **Push Mode**
- [ ] Enable ADMS/Push: **Yes**
- [ ] Set Server IP to: `192.168.1.100` (Your computer's IP from Step A)
- [ ] Set Server Port to: `4370`
- [ ] Save settings
- [ ] Reboot the device if it asks

### Step D: Verify Connection
- [ ] In software, click **Live Monitor** tab
- [ ] Watch for messages like "HEARTBEAT" or "Device info received"
- [ ] Go to **Devices** tab
- [ ] My device shows status: **Online** (green text)
- [ ] Connected column shows date/time

**Connection Successful! ✓**

---

## Part 7: Test with Mock Device (If You Don't Have Real Device)

**Optional - use to test software without hardware:**

- [ ] Open **another** Command Prompt (don't close the first one)
- [ ] Navigate to same software folder: `cd Documents\zkteco_desktop`
- [ ] Type:
  ```
  python tools\mock_device.py --server 127.0.0.1 --port 4370 --device-id TEST001
  ```
- [ ] Mock device window shows messages
- [ ] In software, **Live Monitor** tab shows attendance and employee events
- [ ] **Attendance** tab fills with logs
- [ ] **Employees** tab fills with employee records

✓ Mock device working!

---

## Part 8: Start Using Real Features

### Pull Employees from Device
- [ ] Go to **Employees** tab
- [ ] Click **Pull from Device**
- [ ] Wait 5-10 seconds
- [ ] Employee list fills with data
- [ ] I see employee IDs, names, card numbers ✓

### View Attendance
- [ ] Go to **Attendance** tab
- [ ] logs appear automatically from device or mock
- [ ] Check date filter shows today's records
- [ ] Click **Apply** to refresh

### Export Data
- [ ] In **Attendance** tab, click **Export CSV**
- [ ] Save file as `attendance.csv`
- [ ] Open in Excel - data is there ✓

### Live Monitoring
- [ ] Click **Live Monitor** tab
- [ ] See real-time scrolling events
- [ ] Events are color-coded (green=attendance, blue=employee, etc.)

---

## Part 9: Configure Cloud Sync (Optional)

- [ ] Go to **Cloud Sync** tab
- [ ] Enter Server URL: `https://your-server.com/api`
- [ ] Enter API Key: `your-api-key-here`
- [ ] Click **Connect**
- [ ] Status changes to "Connected" (green)
- [ ] Check **Auto-sync** every 30 minutes
- [ ] Click **Sync Now** to test
- [ ] See progress and completion message

---

## Part 10: Test Backup System

- [ ] Click **File** menu (top left)
- [ ] Click **Backup Database**
- [ ] Wait 5 seconds
- [ ] Check `backups/` folder - new .db file appears
- [ ] Note the filename: `zkteco_backup_YYYY-MM-DD_HH-MM-SS.db.gz` (if compressed)

---

## Final Checks

**Software is installed and working:**
- [ ] Application opens without errors
- [ ] Tabs switch properly
- [ ] I can add a device (even if no real device yet)
- [ ] Mock device simulation works (if tested)
- [ ] No errors in status bar
- [ ] Log files are being created in `logs/` folder

**Data is being stored:**
- [ ] `data/zkteco.db` file exists and grows as I use
- [ ] `logs/` folder contains log files
- [ ] `backups/` contains backup files

---

## Common Issues & Quick Fixes

### If Python command fails:
- Try `py` instead of `python`
- Or `python3` instead of `python`

### If import errors appear:
- Run: `pip install --upgrade pip`
- Then: `pip install -r requirements.txt` again
- Or run Command Prompt as Administrator (right-click → Run as administrator)

### If port already in use:
- Edit `config.ini` with Notepad
- Change line `port=4370` to `port=5000`
- Save and restart software

### If window closes immediately:
- Open Command Prompt
- Run: `python main.py`
- Error message will stay visible - read it carefully
- Copy error and search online or ask for help

---

## Success!

You have completed installation if:

✓ Software opens and stays open
✓ You see 7 tabs (Dashboard through Testing)
✓ Status bar shows "ADMS Server: Running"
✓ You were able to add a device (in Devices tab)
✓ Mock device test generated events in Live Monitor

**You're ready to use the software!**

---

## Keep This Information Safe:

**Software Location:** `D:\ZktecoLink\zkteco_desktop\`
**Database Location:** `D:\ZktecoLink\zkteco_desktop\data\zkteco.db`
**Config File:** `D:\ZktecoLink\zkteco_desktop\config.ini`

**To start software anytime:**
1. Go to the folder
2. Double-click `main.py`
   OR
   Open Command Prompt there and type `python main.py`

**To backup your data:**
- Copy the entire `data/` folder to another location
- Or use File → Backup Database in the software

**To restore from backup:**
- File → Restore Backup
- Select backup file from `backups/` folder

---

**Need Help?** Check:
- `INSTALLATION_GUIDE.md` - detailed guide
- `README.md` - full documentation
- `QUICKSTART.md` - quick reference
- Log files in `logs/` folder
