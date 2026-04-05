@echo off
setlocal enabledelayedexpansion
title Tengecha Biometric System - Auto Builder
color 0A
cls

echo.
echo  ╔══════════════════════════════════════════════════════════════════╗
echo  ║     TENGECHA HIGH SCHOOL - Biometric SMS Attendance System      ║
echo  ║                  Automatic EXE Builder v1.0                     ║
echo  ╚══════════════════════════════════════════════════════════════════╝
echo.
echo  This will automatically:
echo    1. Check / install Python
echo    2. Install required libraries
echo    3. Build TengechaAttendance.exe
echo    4. Place the EXE in OUTPUT folder ready to copy to any PC
echo.
echo  Estimated time: 3 - 8 minutes on first run
echo.
pause

:: ═══════════════════════════════════════════════════════════════════
:: STEP 1 - Check for Python
:: ═══════════════════════════════════════════════════════════════════
echo.
echo  [STEP 1/5]  Checking for Python...
echo  ─────────────────────────────────────────────────────────────────

set PYTHON=python
python --version >nul 2>&1
if %ERRORLEVEL% EQU 0 goto :python_ok

set PYTHON=py
py --version >nul 2>&1
if %ERRORLEVEL% EQU 0 goto :python_ok

echo.
echo  [!] Python is NOT installed or not on PATH.
echo.
echo  Attempting to download Python 3.11 installer...
powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile '%TEMP%\python_setup.exe'" 2>nul
if exist "%TEMP%\python_setup.exe" (
    echo  Running Python installer... please follow the on-screen steps.
    echo  IMPORTANT: Check the box "Add Python to PATH" before clicking Install.
    "%TEMP%\python_setup.exe"
    echo.
    echo  After Python is installed, close this window and re-run BUILD_EXE.bat
) else (
    echo  Could not download automatically. Please:
    echo    1. Visit https://www.python.org/downloads/
    echo    2. Download and install Python 3.9 or newer
    echo    3. CHECK "Add Python to PATH" during setup
    echo    4. Re-run this script
    start https://www.python.org/downloads/
)
pause
exit /b 1

:python_ok
for /f "tokens=*" %%v in ('!PYTHON! --version 2^>^&1') do set PYVER=%%v
echo  [OK] %PYVER% found.

:: ═══════════════════════════════════════════════════════════════════
:: STEP 2 - Upgrade pip
:: ═══════════════════════════════════════════════════════════════════
echo.
echo  [STEP 2/5]  Upgrading pip...
echo  ─────────────────────────────────────────────────────────────────
%PYTHON% -m pip install --upgrade pip --quiet --no-warn-script-location
echo  [OK] pip is ready.

:: ═══════════════════════════════════════════════════════════════════
:: STEP 3 - Install dependencies
:: ═══════════════════════════════════════════════════════════════════
echo.
echo  [STEP 3/5]  Installing dependencies (internet required)...
echo  ─────────────────────────────────────────────────────────────────
echo  Packages: africastalking  pyzk  pyinstaller
echo.
%PYTHON% -m pip install africastalking pyzk pyinstaller --quiet --no-warn-script-location
if %ERRORLEVEL% NEQ 0 (
    echo  Retrying with verbose output...
    %PYTHON% -m pip install africastalking pyzk pyinstaller --no-warn-script-location
    if %ERRORLEVEL% NEQ 0 (
        echo.
        echo  [ERROR] Package installation failed.
        echo  Check your internet connection and try again.
        pause
        exit /b 1
    )
)
echo  [OK] All packages installed.

:: ═══════════════════════════════════════════════════════════════════
:: STEP 4 - Build EXE with PyInstaller
:: ═══════════════════════════════════════════════════════════════════
echo.
echo  [STEP 4/5]  Building EXE (slowest step - ~3 min)...
echo  ─────────────────────────────────────────────────────────────────
cd /d "%~dp0"

if exist "build" rmdir /s /q "build" >nul 2>&1
if exist "dist"  rmdir /s /q "dist"  >nul 2>&1

%PYTHON% -m PyInstaller ^
    --onefile ^
    --windowed ^
    --name "TengechaAttendance" ^
    --hidden-import africastalking ^
    --hidden-import zk ^
    --hidden-import tkinter ^
    --hidden-import tkinter.ttk ^
    --hidden-import tkinter.messagebox ^
    --hidden-import tkinter.filedialog ^
    --hidden-import requests ^
    --collect-all africastalking ^
    --collect-all zk ^
    tengecha_biometric.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo  ╔══════════════════════════════════════════════════════════════╗
    echo  ║  BUILD FAILED - Common fixes:                               ║
    echo  ║  • Right-click BUILD_EXE.bat → "Run as Administrator"      ║
    echo  ║  • Temporarily disable antivirus                            ║
    echo  ║  • Make sure internet is connected for package download     ║
    echo  ╚══════════════════════════════════════════════════════════════╝
    pause
    exit /b 1
)

:: ═══════════════════════════════════════════════════════════════════
:: STEP 5 - Package into OUTPUT folder
:: ═══════════════════════════════════════════════════════════════════
echo.
echo  [STEP 5/5]  Packaging OUTPUT folder...
echo  ─────────────────────────────────────────────────────────────────

set "OUTDIR=%~dp0OUTPUT"
if not exist "%OUTDIR%"       mkdir "%OUTDIR%"
if not exist "%OUTDIR%\logs"  mkdir "%OUTDIR%\logs"

copy /Y "dist\TengechaAttendance.exe" "%OUTDIR%\TengechaAttendance.exe" >nul
echo  Copied TengechaAttendance.exe

if exist "students.csv" (
    copy /Y "students.csv" "%OUTDIR%\students.csv" >nul
) else (
    (
        echo id,name,parent_phone
        echo 1001,Jane Wanjiku,+254712345678
        echo 1002,John Kamau,+254723456789
        echo 1003,Mary Akinyi,+254734567890
    ) > "%OUTDIR%\students.csv"
)
echo  Copied students.csv

if exist "README.md" copy /Y "README.md" "%OUTDIR%\HOW_TO_USE.md" >nul

echo.
echo  ╔══════════════════════════════════════════════════════════════════╗
echo  ║                                                                  ║
echo  ║   ✔  BUILD COMPLETE!                                            ║
echo  ║                                                                  ║
echo  ║   Your program is ready in the OUTPUT\ folder:                  ║
echo  ║                                                                  ║
echo  ║     OUTPUT\TengechaAttendance.exe  ← double-click to run       ║
echo  ║     OUTPUT\students.csv            ← edit with real data        ║
echo  ║     OUTPUT\logs\                   ← daily attendance logs      ║
echo  ║                                                                  ║
echo  ║   DEPLOYING TO OTHER PCs:                                       ║
echo  ║   Copy the entire OUTPUT\ folder. No Python needed on those PCs!║
echo  ║                                                                  ║
echo  ║   FIRST-TIME APP SETUP:                                         ║
echo  ║   1. Edit students.csv with real student IDs + parent phones    ║
echo  ║   2. Launch EXE → enter AfricasTalking username + API key       ║
echo  ║   3. Click "Apply and Re-init SMS"                              ║
echo  ║   4. Add ZK device IPs under Biometric Devices                  ║
echo  ║   5. Click START MONITORING                                      ║
echo  ║                                                                  ║
echo  ╚══════════════════════════════════════════════════════════════════╝
echo.
set /p OPEN="  Open OUTPUT folder now? (Y/N): "
if /i "!OPEN!"=="Y" explorer "%OUTDIR%"
echo.
pause
exit /b 0
