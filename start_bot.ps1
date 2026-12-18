# Windows 11 PowerShell Launcher
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot

Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "   Telegram Bot & Web Dashboard Server - Windows 11" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""

if (-not (Test-Path "venv\Scripts\python.exe")) {
    Write-Host "[1/3] Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv venv
    & ".\venv\Scripts\Activate.ps1"
    Write-Host "[2/3] Installing packages from requirements.txt..." -ForegroundColor Yellow
    pip install -r requirements.txt
} else {
    & ".\venv\Scripts\Activate.ps1"
}

if (-not (Test-Path ".env")) {
    Write-Host "[!] .env file not found. Creating from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "Please check .env to make sure your MySQL password and Bot Token are set." -ForegroundColor Yellow
}

Write-Host "[3/3] Starting Telegram Bot & Web Dashboard..." -ForegroundColor Green
python run.py

