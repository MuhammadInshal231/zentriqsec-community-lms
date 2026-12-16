@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
set "PYTHONPATH=%CD%"

echo ============================================================
echo   ZentriqSec.Community LMS - Windows Launcher
echo ============================================================

set "PY_CMD="

:FIND_PYTHON
py -3.13 -c "import sys" >nul 2>nul
if not errorlevel 1 (
    set "PY_CMD=py -3.13"
    goto :HAS_PYTHON
)
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 (
    set "PY_CMD=py -3"
    goto :HAS_PYTHON
)
where python >nul 2>nul
if not errorlevel 1 (
    python -c "import sys" >nul 2>nul
    if not errorlevel 1 (
        set "PY_CMD=python"
        goto :HAS_PYTHON
    )
)

:NO_PYTHON
echo [ERROR] Python 3.11+ was not found on this system.
echo Please install Python from: https://www.python.org/downloads/
echo Make sure to check "Add python.exe to PATH" during installation.
goto :FAIL

:HAS_PYTHON
if exist "%CD%\venv\Scripts\python.exe" goto :VENV_READY

echo [1/4] Creating Python virtual environment...
%PY_CMD% -m venv "%CD%\venv"
if errorlevel 1 (
    echo [ERROR] Failed to create virtual environment.
    goto :FAIL
)

:VENV_READY
set "VENV_PY=%CD%\venv\Scripts\python.exe"

"%VENV_PY%" -c "import PyQt6, requests" >nul 2>nul
if not errorlevel 1 goto :PRELOAD

echo [2/4] Upgrading pip and installing dependencies...
"%VENV_PY%" -m pip install --upgrade pip -q
if errorlevel 1 (
    echo [ERROR] Failed to upgrade pip.
    goto :FAIL
)
"%VENV_PY%" -m pip install -r "%CD%\requirements.txt"
if errorlevel 1 (
    echo [ERROR] Failed to install requirements.txt.
    goto :FAIL
)

:PRELOAD
if not exist "%USERPROFILE%\Desktop\ZentriqSec Community LMS.lnk" (
    echo [3/4] Creating Desktop and Start Menu shortcuts...
    "%VENV_PY%" -m client.install_shortcut
)
echo [3/4] Verifying Zero-Trust integrity and preloading modules...
"%VENV_PY%" -c "from client.security.zero_trust import verify_zero_trust; verify_zero_trust(); print('ZERO_TRUST_OK')"
if errorlevel 1 (
    echo [ERROR] Zero-Trust integrity verification failed.
    goto :FAIL
)

:LAUNCH_APP
echo [4/4] Starting ZentriqSec.Community LMS...
"%VENV_PY%" -m client.main
if errorlevel 1 (
    echo [ERROR] Application exited with an error.
    goto :FAIL
)
exit /b 0

:FAIL
echo.
pause
exit /b 1
