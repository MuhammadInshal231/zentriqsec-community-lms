#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR"

echo "============================================================"
echo "  ZentriqSec.Community LMS — Linux / Kali Linux Launcher"
echo "============================================================"

# 1. System & Qt XCB Dependency Check (Kali / Debian / Ubuntu)
if command -v apt-get >/dev/null 2>&1; then
    if ! dpkg -s libxcb-cursor0 >/dev/null 2>&1; then
        echo "[1/4] Installing required system & Qt XCB libraries..."
        sudo apt-get update -qq
        sudo apt-get install -y python3 python3-venv python3-pip \
            libxcb-cursor0 libxcb-xinerama0 libxkbcommon-x11-0 \
            libegl1 libgl1 libdbus-1-3
    fi
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "[ERROR] python3 is not installed. Please install Python 3.11+."
    exit 1
fi

# 2. First-Run Virtual Environment & Dependency Installation
if [ ! -d ".venv" ]; then
    echo "[2/4] Creating Python virtual environment (.venv)..."
    python3 -m venv .venv
fi

source .venv/bin/activate

if ! python3 -c "import PyQt6, requests" >/dev/null 2>&1; then
    echo "[2/4] Installing required Python packages..."
    python3 -m pip install --upgrade pip -q
    pip install -r requirements.txt
fi

# 3. Verify Zero-Trust Integrity & Preload Core Modules
echo "[3/4] Verifying file integrity & preloading modules..."
python3 -c "
from client.security.zero_trust import verify_zero_trust
verify_zero_trust()
import client.config
import client.network.api_client
import client.ui.login_window
import client.ui.member_dashboard
import client.ui.admin_portal
print('Integrity & preload verified.')
"

# 4. Launch Application
echo "[4/4] Starting ZentriqSec.Community LMS..."
exec python3 -m client.main
