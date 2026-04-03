# ZKTeco ADMS Manager - Complete Installation & Usage Guide

**For Non-Technical Users - Step by Step Instructions**

---

## Table of Contents
1. [What You Need](#what-you-need)
2. [Before You Begin](#before-you-begin)
3. [Step 1: Install Python](#step-1-install-python)
4. [Step 2: Get the Software](#step-2-get-the-software)
5. [Step 3: Install Required Components](#step-3-install-required-components)
6. [Step 4: Run the Application](#step-4-run-the-application)
7. [First Time Setup](#first-time-setup)
8. [Connecting Your ZKTeco Device](#connecting-your-zkteco-device)
9. [Using the Software](#using-the-software)
10. [Troubleshooting](#troubleshooting)
11. [Common Questions](#common-questions)

---

## What You Need

### Minimum Requirements:
- **Windows 10 or 11** (or Windows 7/8)
- **At least 500 MB free disk space**
- **Internet connection** (for initial setup only)
- **ZKTeco biometric device** (optional - for testing you can use mock device)

### Your ZKTeco Device (if you have one):
- Model: Any ADMS-supported device (ZK400, K16, etc.)
- Connected to same network as your computer
- Know the device IP address (check device network settings)

---

## Before You Begin

### Things to Know:
1. This software runs on your computer and receives data from ZKTeco devices
2. Your ZKTeco device must be on the **same local network** as your computer
3. The software will open a window - don't close it while you want to collect attendance
4. All data is stored locally on your computer in the `data/` folder
5. You can optionally sync to a cloud server (requires server setup)

### Time Required:
- **First installation**: 15-20 minutes
- **After installed**: Just click to run (2 seconds)

---

## Step 1: Install Python

Python is free and needed to run the software.

### 1.1 Download Python
1. Open your web browser (Chrome, Firefox, Edge)
2. Go to: **https://www.python.org/downloads/**
3. You should see a big yellow button that says **"Download Python 3.x.x"**
4. Click it and wait for download

### 1.2 Install Python
1. Find the downloaded file (usually in `Downloads` folder)
2. **Double-click** it to start installation
3. **IMPORTANT**: At the bottom of the installer window, check the box that says:
   ```
   ☑ Add Python to PATH
   ```
   **This is very important - MUST be checked!**

4. Click **"Install Now"** (green button at bottom)
5. Wait for installation to complete (1-2 minutes)
6. Click **"Close"** when done

### 1.3 Verify Python Installed
1. Press **Windows Key + R** (this opens "Run" dialog)
2. Type: `cmd` and press **Enter**
3. A black window (Command Prompt) will open
4. Type: `python --version` and press **Enter**
5. You should see something like: `Python 3.10.5`
6. If you see a version number → Success! Close the window.
7. If you see an error → Python didn't install correctly. Repeat step 1.2 and make sure you checked "Add to PATH"

---

## Step 2: Get the Software

The software files need to be on your computer.

### Option A: Download ZIP File (Recommended for most users)

1. If you received this as a ZIP file:
   - Right-click the ZIP file
   - Select **"Extract All..."**
   - Click **"Extract"**
   - Wait for extraction
   - You'll get a folder named `zkteco_desktop`

2. Move this folder to a convenient location:
   - Example: `C:\Users\YourName\Documents\`
   - Or: `D:\ZktecoLink\`
   - Remember where you put it!

### Option B: Already Extracted
If you already have a folder with files like `main.py`, `requirements.txt`, etc., you're ready.

---

## Step 3: Install Required Components

Now we need to install some additional pieces (called "packages" or "libraries").

### 3.1 Open Command Prompt
1. Press **Windows Key + R**
2. Type: `cmd`
3. Press **Enter**

### 3.2 Navigate to the Software Folder
In the black command window, type:
```
cd Documents\zkteco_desktop
```
**But adjust based on where you put the folder:**

| If you put folder here: | Type this: |
|------------------------|------------|
| `C:\Users\John\Documents\zkteco_desktop` | `cd Documents\zkteco_desktop` |
| `D:\ZktecoLink\zkteco_desktop` | `D:` then `cd ZktecoLink\zkteco_desktop` |
| Desktop | `cd Desktop\zkteco_desktop` |

**Example:**
```
C:\Users\John>cd Documents\zkteco_desktop
C:\Users\John\Documents\zkteco_desktop>
```

### 3.3 Install the Packages
In the same window, type this command and press **Enter**:

```
pip install -r requirements.txt
```

**What happens:**
- Download and install 5-6 packages
- Takes 1-3 minutes depending on internet speed
- You'll see lots of text scrolling - that's normal!

**Success looks like:**
```
Successfully installed PyQt5-5.15.9 requests-2.31.0 ...
```

**If you get errors:**
- Make sure you're connected to internet
- Try: `python -m pip install --upgrade pip` first, then try again
- Or right-click Command Prompt → "Run as administrator" and try again

### 3.4 Verify Installation
Type:
```
python -c "import PyQt5; print('OK')"
```
If you see `OK`, you're good. If error, packages didn't install correctly.

---

## Step 4: Run the Application

### 4.1 Start the Software
In the same command window (still in the `zkteco_desktop` folder), type:

```
python main.py
```

Or if that doesn't work:
```
python3 main.py
```

### 4.2 What You Should See

**A window should open** that looks like this (conceptually):

```
┌─────────────────────────────────────────────────────────────┐
│  ZKTeco ADMS Manager                       [Minimize][Close]│
├─────────────┬───────────────────────────────────────────────┤
│ Dashboard   │                                               │
│ Devices     │          MAIN CONTENT AREA                   │
│ Employees   │                                               │
│ Attendance  │                                               │
│ Live Monitor│                                               │
│ Cloud Sync  │                                               │
│ Testing     │                                               │
├─────────────┴───────────────────────────────────────────────┤
│ ADMS Server: Running | Devices: 0 | Cloud: Disconnected   │
└─────────────────────────────────────────────────────────────┘
```

**The window has tabs** at the top: Dashboard, Devices, Employees, etc.

### 4.3 First Run - What Happens Automatically

1. Creates folder structure:
   - `data/` (database)
   - `logs/` (log files)
   - `backups/` (backups)

2. Creates database file: `data/zkteco.db`

3. Creates configuration: `config.ini`

4. Starts ADMS server (listening on port 4370)

5. You should see status bar at bottom:
   ```
   ADMS Server: Running (green text)
   Devices: 0
   Cloud: Disconnected
   ```

**Congratulations! Software is now running.** ✓

---

## First Time Setup

### Configure Settings (Optional but Recommended)

1. In the software window, click **Tools** menu (top)
2. Select **Settings**
3. You can change:
   - Theme (Dark is default)
   - ADMS Server port (default 4370 is fine)
   - Auto-start server (checked by default)
   - Backup settings
   - Cloud server (we'll do this later if needed)

4. Click **OK** to save

### Take a Backup Now (Optional)
1. Click **File** menu (top left)
2. Select **Backup Database**
3. Wait a few seconds
4. Backup saved to `backups/` folder

---

## Connecting Your ZKTeco Device

Now let's connect your actual ZKTeco attendance machine.

### Step 1: Find Your Computer's IP Address

**Windows 10/11:**
1. Press **Windows Key + R**
2. Type: `cmd` and press Enter
3. Type: `ipconfig` and press Enter
4. Look for **IPv4 Address** (usually starts with 192.168.x.x or 10.0.x.x)
5. Write it down: `___________`

**Example:** `192.168.1.100`

### Step 2: Add Device in Software

1. In the software, click the **Devices** tab
2. Click **Add Device** button (top left)
3. Fill in:
   ```
   Device ID:        ZK400 (or any name you like)
   Name:            Main Office Device
   IP Address:      192.168.1.105 (your device's IP)
   Port:            4370 (usually this)
   ```
4. Click **OK**

### Step 3: Configure Your ZKTeco Device

**On your physical ZKTeco device:**

1. Press the **Menu** button on device
2. Enter admin password (default often 1234 or 0)
3. Go to: **Communication** or **Network Settings**
4. Find: **ADMS Settings** or **Push Mode**
5. Enable ADMS/Push mode: **Yes**
6. Set **Server IP**: Enter your computer's IP (from Step 1)
7. Set **Server Port**: `4370`
8. Save settings
9. Reboot the device if prompted

### Step 4: Verify Connection

1. In software, watch the **Live Monitor** tab
2. You should see messages appear like:
   ```
   [timestamp] Device: ZK400 | HEARTBEAT | Device info received
   ```
3. Switch to **Devices** tab - your device should show:
   - Status: **Online** (in green text)
   - Connected column: shows date/time

**If you see "Online" → Success! ✓ Device is connected.**

---

## Using the Software

### Pull Employees from Device

1. Go to **Employees** tab
2. Click **Pull from Device** button
3. Wait a few seconds
4. Employee table fills with data from device
5. You'll see employee numbers, names, card numbers, etc.

### View Attendance

1. Click **Attendance** tab
2. You'll see attendance logs automatically as devices send them
3. Use date filter at top to select date range
4. Click **Apply** to refresh
5. Exports buttons:
   - **Export CSV**: Save as spreadsheet (Excel/Google Sheets compatible)
   - **Export Excel**: Save as .xlsx file

### Live Monitoring

- Go to **Live Monitor** tab
- See real-time events as they happen:
  - When someone checks in/out
  - When devices connect/disconnect
  - When employee data is received

### Cloud Sync (Optional)

If you have a cloud server:

1. Go to **Cloud Sync** tab
2. Enter:
   ```
   Endpoint: https://your-server.com/api
   API Key:  (your API key)
   ```
3. Click **Connect**
   - Status changes to "Connected" (green)
4. Check **Auto-sync** and set interval (e.g., 30 minutes)
5. Click **Sync Now** for immediate upload

---

## Testing Without a Real Device

You can test software using a **Mock Device** included.

### Start Mock Device:

1. Open another Command Prompt (start → type `cmd` → Enter)
2. Navigate to same folder:
   ```
   cd Documents\zkteco_desktop
   ```
3. Run:
   ```
   python tools\mock_device.py --server 127.0.0.1 --port 4370 --device-id TEST001
   ```
4. You'll see:
   ```
   [TEST001] Connected to 127.0.0.1:4370
   [TEST001] Sent: DEVICE_INFO
   [TEST001] Attendance sent for UID 1001
   ```

### Watch in Software:
- **Live Monitor** tab shows activity
- **Dashboard** updates counts
- **Attendance** tab gets log entries
- **Employees** gets employee records

**This is a great way to test everything works before connecting real devices!**

---

## Troubleshooting

### "python is not recognized" Error

**Problem:** Command Prompt says `python is not recognized...`

**Solution:**
1. Make sure you checked **"Add Python to PATH"** during install
2. If checked, restart your computer
3. If still fails, uninstall Python and reinstall - **MUST CHECK THAT BOX**

---

### "No module named 'PyQt5'" Error

**Problem:** Can't find PyQt5 module

**Solution:**
1. Open Command Prompt
2. Navigate to software folder: `cd Documents\zkteco_desktop`
3. Run: `pip install PyQt5`
4. Wait for installation
5. Try running again: `python main.py`

---

### Window Opens Then Closes Immediately

**Problem:** Software window flashes and disappears.

**Solution:**
Often means there's an error. Need to see the error:

**Method 1: Run from Command Prompt**
1. Open Command Prompt
2. Navigate to folder
3. Type: `python main.py`
4. Don't close the window - any error messages will stay visible

**Method 2: Check Log File**
Look in `logs/` folder for file `zkteco_adms.log`
Open with Notepad and see what error is at the bottom.

---

### Port 4370 Already in Use

**Problem:** "Address already in use" error.

**Solution:**
Another program is using port 4370.

**Option A:** Change port in config.ini
1. Open `config.ini` in Notepad
2. Find the `[server]` section
3. Change `port=4370` to `port=5000` (or 8080, 9999)
4. Save and close Notepad
5. Run software again

**Option B:** Stop the other program
- Skype, Zoom, or other software sometimes uses port 4370
- Close those programs and try again

---

### Device Won't Connect

**Problem:** Device shows as "Offline" or doesn't appear.

**Checklist:**
- [ ] Device and computer on **same network** (same WiFi/switch)
- [ ] Computer firewall allows port 4370
- [ ] Device IP is correct (check device network settings)
- [ ] ADMS/Push mode enabled on device
- [ ] Device server IP = your computer's IP
- [ ] Device server port = 4370 (or whatever you configured)
- [ ] Restart device after changing settings

**Test with ping:**
1. Open Command Prompt
2. Type: `ping 192.168.1.105` (use your device's IP)
3. If replies show → devices can see each other
4. If "Request timed out" → network issue, not software issue

---

### "Database is locked" Error

**Problem:** Database error about being locked.

**Cause:** Another program has the database open.

**Solution:**
1. Close the software completely (right-click taskbar icon → Close window)
2. Make no other program is using the database
3. Restart the software
4. If persistent, copy `data/zkteco.db` somewhere as backup, delete original, restart software (will create fresh database)

---

### Nothing Happens When Clicking Buttons

**Problem:** Click buttons but no response.

**Solution:**
1. Wait 2-3 seconds - some operations take time
2. Check status bar at bottom for messages
3. Look at **Live Monitor** tab for errors
4. Check the logs folder for error details
5. Try restarting the software

---

### "Access Denied" or Permission Errors

**Problem:** Can't write to folders.

**Solution:**
1. Don't put software in `Program Files` - move to `Documents` or Desktop
2. Right-click the `zkteco_desktop` folder → Properties
3. Check if "Read-only" is checked → uncheck it
4. Apply to all subfolders

---

## Common Questions

### Q: Do I need internet connection?
**A:** Only for first time installing packages. After that, software works offline. Cloud sync needs internet, but that's optional.

---

### Q: Can I run this on multiple computers?
**A:** Yes, but each computer needs its own installation. Data is stored locally on each computer. Cloud sync can share data between them if configured.

---

### Q: Where is my data stored?
**A:** In the `data/` folder:
- `data/zkteco.db` - main database
- `backups/` - backup copies
- Keep these folders safe - they contain all your attendance data!

---

### Q: How do I backup my data?
**A:** Software does it automatically to `backups/` folder. Also:
- Manual: File menu → Backup Database
- Copy the entire `data/` folder to external drive or cloud storage

---

### Q: Can I delete old attendance logs?
**A:** Yes, but do carefully:
1. In software: Go to Attendance tab
2. Set date filter to show only old records
3. Select all in table → Delete (if you add delete button)
4. Or directly in database using SQLite browser (advanced)

**Better:** Use vacuum in Tools → Optimize Database (compacts database)

---

### Q: What if I forget device IP?
**A:** Find it on the device:
- Menu → Communication → Network → IP Address
- Or check device screen (often shows IP on startup)
- Or check your router's connected devices list

---

### Q: Can I use this with multiple devices?
**A:** Yes! Add each device in Devices tab. Software can handle many devices simultaneously.

---

### Q: Does it work with all ZKTeco models?
**A:** Works with any model supporting ADMS/Push protocol, including:
- ZK400, ZK450
- K16, K18
- MA300, MA500
- And many others

Check your device manual for "ADMS" or "Push" mode.

---

### Q: How do I update the software?
**A:** Replace all files with new version. Your `data/` folder and `config.ini` can be kept (they contain your settings and data).

---

### Q: Is my data safe?
**A:** Yes, all data stays on your computer. Nothing is sent anywhere unless you configure cloud sync. Keep backups of `data/` folder.

---

### Q: Someone stole my computer - is data secure?
**A:** No built-in encryption. For sensitive data:
- Use Windows BitLocker or VeraCrypt to encrypt entire disk
- Or encrypt the `data/` folder
- Keep computer in secure location

---

### Q: How do I completely uninstall?
**A:** Simply delete the `zkteco_desktop` folder. This removes software only. Your `data/` folder contains your database - copy it elsewhere if you want to keep records.

---

## Visual Step-by-Step Summary

```
┌─────────────────────────────────────────────────────────────┐
│                    INSTALLATION FLOW                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. Install Python                                          │
│     ↓ Download from python.org                             │
│     ↓ Run installer                                         │
│     ✓ Check "Add to PATH"                                  │
│                                                             │
│  2. Get Software Files                                     │
│     ↓ Extract ZIP to folder                                │
│     ✓ Folder contains main.py, requirements.txt            │
│                                                             │
│  3. Open Command Prompt                                    │
│     ↓ cd Documents\zkteco_desktop                          │
│     ↓ pip install -r requirements.txt                      │
│     ✓ Wait for packages to install                         │
│                                                             │
│  4. Run!                                                    │
│     ↓ python main.py                                       │
│     ✓ Application window opens                            │
│                                                             │
│  5. First Run                                              │
│     ✓ Creates data/, logs/, backups/ folders              │
│     ✓ Creates database                                     │
│     ✓ ADMS server starts                                  │
│                                                             │
│  6. Add Your Device                                        │
│     ↓ Devices tab → Add Device                             │
│     ✓ Enter device info                                    │
│     ↓ Configure physical device                           │
│     ✓ Device shows Online                                 │
│                                                             │
│  7. Start Using                                            │
│     ✓ Pull employees                                      │
│     ✓ View attendance                                     │
│     ✓ Monitor live events                                 │
│     ✓ Sync to cloud (optional)                            │
└─────────────────────────────────────────────────────────────┘
```

---

## Need Help?

### Check These Resources:

1. **Software Logs**: `logs/zkteco_adms.log` - error details
2. **README.md** - Full technical documentation
3. **QUICKSTART.md** - Quick reference
4. **PROJECT_SUMMARY.md** - Feature overview

### Still Stuck?

Common fixes:
- **Restart software** - fixes 50% of issues
- **Check config.ini** - make sure settings are correct
- **Run as Administrator** - right-click → Run as administrator
- **Disable antivirus temporarily** - some AV blocks network ports
- **Reinstall packages**: Delete `requirements.txt` and try `pip install PyQt5`

### Contact:
- Show error messages exactly as they appear
- Include log file contents if possible
- Describe what you were doing when problem occurred
- Specify Windows version and Python version

---

## You Can Do This!

This software is designed to be **user-friendly**. Most users with basic computer skills can install and run it in under 30 minutes.

**Key things to remember:**
1. Must install Python first (with "Add to PATH" checked)
2. Run `pip install -r requirements.txt` once
3. Use `python main.py` to start
4. Device must be on same network
5. All data saved in `data/` folder - don't delete it!

**Good luck!** The software will help you manage your ZKTeco devices efficiently.

---

*Document Version: 1.0*
*Last Updated: April 2025*
