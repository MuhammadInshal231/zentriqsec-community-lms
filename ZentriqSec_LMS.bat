@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================
echo   ZentriqSec.Community LMS - Windows Launcher
echo ============================================================

REM 1. System Check for Python
where python >nul 2>nul
if errorlevel 1 (
    echo [1/4] Python not found. Attempting installation via winget...
    where winget >nul 2>nul
    if not errorlevel 1 (
        winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
    ) else (
        echo [ERROR] Python 3.11+ is required. Please install it from https://www.python.org/downloads/
        pause
        exit /b 1
    )
)

REM 2. First-Run Virtual Environment & Dependency Installation
if not exist ".venv\Scripts\python.exe" (
    echo [2/4] Creating Python virtual environment (.venv)...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"

python -c "import PyQt6, requests" >nul 2>nul
if errorlevel 1 (
    echo [2/4] Installing required Python packages...
    python -m pip install --upgrade pip -q
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies.
        pause
        exit /b 1
    )
)

REM 3. Verify Zero-Trust Integrity & Preload Core Modules
echo [3/4] Verifying file integrity and preloading modules...
python -c "from client.security.zero_trust import verify_zero_trust; verify_zero_trust(); import client.config, client.network.api_client, client.ui.login_window, client.ui.member_dashboard, client.ui.admin_portal; print('Integrity and preload verified.')"
if errorlevel 1 (
    echo [ERROR] Zero-Trust integrity verification failed.
    pause
    exit /b 1
)

REM 4. Launch Application
echo [4/4] Starting ZentriqSec.Community LMS...
python -m client.main
if errorlevel 1 (
    echo [ERROR] Application exited with an error.
    pause
)
endlocal
