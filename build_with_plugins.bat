@echo off
echo ============================================
echo Building ZKTeco Manager with PyQt5 Plugins
echo ============================================

REM Get Python executable
set PYTHON=python

REM Check Python version
%PYTHON% --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Install PyInstaller if not already installed
echo Installing PyInstaller...
pip install pyinstaller --quiet

REM Find PyQt5 plugins path
echo Locating PyQt5 plugins...
for /f "delims=" %%i in ('%PYTHON% -c "import PyQt5; import os; print(os.path.join(os.path.dirname(PyQt5.__file__), 'Qt', 'plugins'))"') do set PLUGIN_PATH=%%i

if not exist "%PLUGIN_PATH%" (
    echo WARNING: Could not auto-detect PyQt5 plugins path
    echo You may need to manually specify the plugin path
    set PLUGIN_PATH=C:\Users\SAYEM\AppData\Local\Programs\Python\Python311\Lib\site-packages\PyQt5\Qt\plugins
)

echo Found plugin path: %PLUGIN_PATH%

REM Build command
echo Building executable...
pyinstaller ^
    --onefile ^
    --windowed ^
    --name="ZKTecoManager" ^
    --add-data="config.ini;." ^
    --add-data="database/schema.sql;database" ^
    --add-data="resources;resources" ^
    --add-data="%PLUGIN_PATH%\platforms;PyQt5\Qt\plugins\platforms" ^
    --add-data="%PLUGIN_PATH%\styles;PyQt5\Qt\plugins\styles" ^
    --add-data="%PLUGIN_PATH%\imageformats;PyQt5\Qt\plugins\imageformats" ^
    --paths=. ^
    main.py

if errorlevel 1 (
    echo.
    echo BUILD FAILED!
    pause
    exit /b 1
)

echo.
echo ============================================
echo Build Successful!
echo ============================================
echo Executable: dist\ZKTecoManager.exe
echo.
echo Creating release package...
mkdir releases\ZKTecoManager 2>nul
copy dist\ZKTecoManager.exe releases\ZKTecoManager\
copy config.ini releases\ZKTecoManager\ 2>nul
echo.
echo Release package created in: releases\ZKTecoManager\
echo.
echo IMPORTANT: On first run, the application will create:
echo   - data\ (for database)
echo   - backups\ (for database backups)
echo   - logs\ (for log files)
echo ============================================
pause
