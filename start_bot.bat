@echo off
title Telegram Bot & Web Dashboard (Windows 11)
echo ================================================================
echo    Telegram Bot & Web Management Dashboard - Windows 11
echo ================================================================
echo.

cd /d "%~dp0"

:: 1. Check if virtual environment exists
IF NOT EXIST "venv\Scripts\python.exe" (
    echo [1/3] Creating Python virtual environment...
    python -m venv venv
    IF ERRORLEVEL 1 (
        echo [ERROR] Python is not installed or not added to PATH.
        echo Please install Python 3.10+ from https://python.org and check 'Add python.exe to PATH'.
        pause
        exit /b 1
    )
    echo [2/3] Activating virtual environment and installing packages...
    call venv\Scripts\activate.bat
    python -m pip install --upgrade pip
    pip install -r requirements.txt
) ELSE (
    call venv\Scripts\activate.bat
)

:: 2. Check if .env file exists
IF NOT EXIST ".env" (
    echo [WARNING] .env file not found! Copying from .env.example...
    copy .env.example .env
    echo Please edit .env with your MySQL password and Telegram Bot Token!
    pause
)

:: 3. Run the Bot and Dashboard in ONE command
echo [3/3] Starting Telegram Bot Engine and Web Dashboard...
echo.
python run.py

pause

