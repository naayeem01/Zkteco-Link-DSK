@echo off
echo ============================================
echo Creating Release Package
echo ============================================

REM Create release directory
if exist releases rmdir /s /q releases
mkdir releases
mkdir releases\ZKTecoManager

REM Copy executable
echo Copying executable...
copy dist\ZKTecoManager.exe releases\ZKTecoManager\

REM Copy configuration template
echo Copying configuration...
if exist config.ini copy config.ini releases\ZKTecoManager\

REM Copy user documentation
echo Copying documentation...
copy README_USER.md releases\ZKTecoManager\README.txt

REM Create a simple launcher batch file
echo Creating launcher...
echo @echo off > releases\ZKTecoManager\Start ZKTeco Manager.bat
echo echo Starting ZKTeco Manager... >> releases\ZKTecoManager\Start ZKTeco Manager.bat
echo start "" "%~dp0ZKTecoManager.exe" >> releases\ZKTecoManager\Start ZKTeco Manager.bat

REM Create a desktop shortcut (requires PowerShell)
echo Creating desktop shortcut...
powershell -Command "& {$s=(New-Object -COM WScript.Shell).CreateShortcut('%USERPROFILE%\Desktop\ZKTeco Manager.lnk');$s.TargetPath='%~dp0..\releases\ZKTecoManager\ZKTecoManager.exe';$s.WorkingDirectory='%~dp0..\releases\ZKTecoManager';$s.IconLocation='%~dp0..\releases\ZKTecoManager\ZKTecoManager.exe';$s.Save()}" 2>nul || echo (Desktop shortcut creation skipped - run as admin if needed)

REM Zip the package
echo.
echo Creating ZIP archive...
powershell -Command "Compress-Archive -Path 'releases\ZKTecoManager\*' -DestinationPath 'releases\ZKTecoManager_Portable.zip' -Force"

echo.
echo ============================================
echo Release Package Created!
echo ============================================
echo Location: releases\ZKTecoManager\
echo ZIP File: releases\ZKTecoManager_Portable.zip
echo.
echo Contents:
echo   - ZKTecoManager.exe (61 MB standalone executable)
echo   - config.ini (configuration template)
echo   - README.txt (user documentation)
echo   - Start ZKTeco Manager.bat (launcher)
echo.
echo To distribute: Send the ZIP file or copy the entire ZKTecoManager folder.
echo ============================================
pause
