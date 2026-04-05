@echo off
title Tengecha Biometric System

python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Python not found. Please install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

:: Install packages if missing
python -c "import africastalking" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Installing africastalking...
    python -m pip install africastalking --quiet
)

python -c "import zk" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Installing pyzk...
    python -m pip install pyzk --quiet
)

:: Launch
python tengecha_biometric.py
