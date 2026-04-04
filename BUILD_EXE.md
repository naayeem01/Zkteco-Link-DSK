# Building Standalone Executable for Windows

This guide explains how to build the ZKTeco ADMS Manager as a standalone Windows executable (.exe) that runs on any Windows PC without requiring Python installation.

## Prerequisites

1. **Python 3.8 or higher** must be installed on the build machine
   - Download from: https://www.python.org/downloads/
   - Make sure to check "Add Python to PATH" during installation

2. **Git** (optional, if cloning the repository)
   - Download from: https://git-scm.com/downloads/

## Quick Build

### Option 1: Using the Build Script (Recommended)

1. Open Command Prompt in the project directory (`zkteco_desktop`)

2. Run the build script:
   ```cmd
   build.bat
   ```

   Or for a complete build with all plugins:
   ```cmd
   build_with_plugins.bat
   ```

3. Wait for the build to complete (may take 2-5 minutes)

4. The executable will be created at: `dist\ZKTecoManager.exe`

### Option 2: Manual Build

If you prefer to run PyInstaller manually:

```cmd
pip install pyinstaller
pyinstaller --onefile --windowed ^
    --name="ZKTecoManager" ^
    --add-data="config.ini;." ^
    --add-data="database/schema.sql;database" ^
    --add-data="resources;resources" ^
    main.py
```

## What Gets Included

The built executable includes:
- All Python dependencies (PyQt5, pandas, openpyxl, etc.)
- Application code and resources
- Database schema
- Configuration template

**Not included**: The `data/`, `backups/`, and `logs/` directories are created on first run.

## Distribution

To distribute the application:

1. Copy the file `dist\ZKTecoManager.exe` to a USB drive or cloud storage
2. Optionally, also include:
   - `config.ini` (if you want pre-configured settings)
   - `README_USER.md` (user documentation)

3. On the target computer:
   - Simply double-click `ZKTecoManager.exe`
   - The app will create necessary folders automatically

## Troubleshooting Build Issues

### Issue: "PyQt5 plugins not found" or application crashes on startup
**Solution**: Use `build_with_plugins.bat` instead of `build.bat`, or manually add the plugins:

```cmd
pyinstaller --onefile --windowed ^
    --add-data="C:\Path\To\Python\Lib\site-packages\PyQt5\Qt\plugins\platforms;PyQt5\Qt\plugins\platforms" ^
    ...
```

### Issue: "ModuleNotFoundError: No module named 'pandas'"
**Solution**: Make sure pandas and other dependencies are installed:
```cmd
pip install -r requirements.txt
```

### Issue: Build fails with "file not found" errors
**Solution**: Ensure you're running the build command from the `zkteco_desktop` directory (where main.py is located).

### Issue: Antivirus flags the .exe as a virus
**Solution**: This is a false positive common with PyInstaller-packed apps. You can:
- Add an exception in your antivirus
- Submit the file to your antivirus vendor for whitelisting
- Sign the executable with a code signing certificate (requires purchase)

### Issue: Executable is too large (50-100 MB)
**Solution**: This is normal for PyInstaller with PyQt5. You can:
- Use UPX compression (already enabled in the build script)
- Consider using a different packaging tool like Nuitka (produces smaller but builds slower)

## Advanced: Creating a Portable ZIP Package

After building, you can create a portable ZIP:

1. Create a folder structure:
   ```
   ZKTecoManager/
   ├── ZKTecoManager.exe
   ├── config.ini (optional)
   └── README.txt
   ```

2. Zip the folder and distribute

## Advanced: Adding an Icon

To add a custom icon to your executable:

1. Create or obtain a `.ico` file (e.g., `app.ico`)
2. Place it in the project directory
3. Modify the build command:
   ```cmd
   pyinstaller ... --icon="app.ico" main.py
   ```

## Testing the Executable

Before distributing, test the .exe on a clean Windows machine (or VM) without Python:

1. Copy `ZKTecoManager.exe` to the test machine
2. Double-click to run
3. Verify all features work:
   - [ ] Application starts without errors
   - [ ] Can add/edit/remove devices
   - [ ] Can scan network (if you kept network scanner)
   - [ ] Database is created in `data\` folder
   - [ ] Logs are written to `logs\` folder

## Notes

- **Console Window**: The build uses `--windowed` to hide the console. Change to `--console` if you need to see debug output.
- **UPX Compression**: The script uses UPX to compress the executable. Disable with `--noupx` if you encounter issues.
- **Single File**: `--onefile` bundles everything into one .exe. Use `--onedir` for a folder with separate files (easier to debug).

## Need Help?

If you encounter issues:
1. Check the `build\` folder for detailed logs
2. Ensure all dependencies are installed: `pip install -r requirements.txt`
3. Test the application in Python first: `python main.py`
4. Search for similar PyInstaller issues online

Good luck!
