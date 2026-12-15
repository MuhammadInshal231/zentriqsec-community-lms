@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

REM 1. Kill any stale running instance
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*client.main*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }" >nul 2>&1

REM 2. Bootstrap environment only if not already bootstrapped
if not exist ".venv\.bootstrapped" goto :bootstrap
if not exist ".venv\Scripts\pythonw.exe" goto :bootstrap
goto :refresh_shortcut

:bootstrap
echo ==================================================
echo   ZentriqSec.Community LMS - First-Time Setup
echo ==================================================
echo [1/3] Checking Python 3 installation...

set "PY_CMD="
where py >nul 2>&1 && (py -3 --version >nul 2>&1 && set "PY_CMD=py -3")
if "%PY_CMD%"=="" (
    where python >nul 2>&1 && (python --version >nul 2>&1 && set "PY_CMD=python")
)

if "%PY_CMD%"=="" (
    echo Python 3 not found. Attempting silent install via winget...
    where winget >nul 2>&1
    if %errorlevel% equ 0 (
        winget install -e --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements
        set "PY_CMD=py -3"
    ) else (
        echo Please install Python 3.12+ from https://www.python.org/downloads/
        start "" "https://www.python.org/downloads/"
        pause
        exit /b 1
    )
)

echo [2/3] Creating virtual environment and installing dependencies...
%PY_CMD% -m venv .venv
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
".venv\Scripts\pip.exe" install -r requirements.txt --quiet
".venv\Scripts\python.exe" scripts\normalize_logos.py
type nul > ".venv\.bootstrapped"

:refresh_shortcut
REM 3. Force-refresh Desktop shortcut (<0.1s)
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\ZentriqSec LMS.lnk'); $s.TargetPath = '%~dp0ZentriqSec_LMS.bat'; $s.WorkingDirectory = '%~dp0'; $s.IconLocation = '%~dp0logos\app_icon.ico'; $s.Save()" >nul 2>&1

REM 4. Launch fresh instance
start "" ".venv\Scripts\pythonw.exe" -m client.main
exit /b 0
