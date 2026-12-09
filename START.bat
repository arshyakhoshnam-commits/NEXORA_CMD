@echo off
chcp 65001 >nul 2>&1
title NEXORA CMD
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"

python --version >nul 2>&1
if errorlevel 1 (
    echo Python 3.10 or newer is required. Install it from python.org
    pause
    exit /b 1
)

python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if errorlevel 1 (
    echo Python 3.10 or newer is required.
    pause
    exit /b 1
)

python -c "import requests, dns, psutil" >nul 2>&1
if errorlevel 1 (
    echo Installing NEXORA CMD dependencies...
    python -m pip install -r "%~dp0requirements.txt"
    if errorlevel 1 (
        echo Dependency installation failed. Check your internet connection and try again.
        pause
        exit /b 1
    )
)

python "%~dp0nexora_cmd.py"

echo.
echo Press any key to close...
pause >nul