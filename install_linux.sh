#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR"

echo "============================================================"
echo "  ZentriqSec.Community LMS — Linux One-Click Installer"
echo "============================================================"

if command -v apt-get >/dev/null 2>&1; then
    if ! dpkg -s libxcb-cursor0 >/dev/null 2>&1; then
        echo "[1/4] Installing required system & Qt XCB libraries..."
        sudo apt-get update -qq
        sudo apt-get install -y python3 python3-venv python3-pip \
            libxcb-cursor0 libxcb-xinerama0 libxkbcommon-x11-0 \
            libegl1 libgl1 libdbus-1-3
    fi
fi

if [ ! -d ".venv" ]; then
    echo "[2/4] Creating Python virtual environment (.venv)..."
    python3 -m venv .venv
fi

source .venv/bin/activate

echo "[2/4] Installing dependencies..."
python3 -m pip install --upgrade pip -q
pip install -r requirements.txt

echo "[3/4] Installing Desktop & Applications Menu shortcut..."
python3 -m client.install_shortcut

echo "[4/4] Verifying Zero-Trust integrity & launching..."
python3 -c "from client.security.zero_trust import verify_zero_trust; verify_zero_trust(); print('ZERO_TRUST_OK')"
exec python3 -m client.main
