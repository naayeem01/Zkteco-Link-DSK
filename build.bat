@echo off
echo ============================================
echo Building ZKTeco Manager as Standalone EXE
echo ============================================

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Check if requirements are installed
echo Checking dependencies...
pip install -r requirements.txt --quiet

REM Create necessary directories
echo Creating output directories...
mkdir dist 2>nul
mkdir build 2>nul
mkdir releases 2>nul

REM Build the executable
echo Building...
pyinstaller ^
    --onefile ^
    --windowed ^
    --name="ZKTecoManager" ^
    --add-data="config.ini;." ^
    --add-data="database/schema.sql;database" ^
    --add-data="resources;resources" ^
    --paths=. ^
    main.py

if errorlevel 1 (
    echo.
    echo BUILD FAILED!
    echo Check the error messages above.
    pause
    exit /b 1
)

echo.
echo ============================================
echo Build Successful!
echo ============================================
echo Executable location: dist\ZKTecoManager.exe
echo.
echo To distribute: Copy the entire 'dist' folder contents
echo or just 'dist\ZKTecoManager.exe' to another computer.
echo.
echo Note: The first run will create data\, backups\, and logs\ folders.
echo ============================================
pause
