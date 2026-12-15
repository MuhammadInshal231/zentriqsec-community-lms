#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EXEC_PATH="$PROJECT_ROOT/launch_zentriqsec_lms.sh"
ICON_PATH="$PROJECT_ROOT/logos/app_icon.png"

chmod +x "$EXEC_PATH"

DESKTOP_ENTRY="[Desktop Entry]
Version=1.0
Type=Application
Name=ZentriqSec.Community LMS
Comment=Zero-Trust Operations & Learning Portal
Exec=$EXEC_PATH
Icon=$ICON_PATH
Terminal=false
Categories=Education;Security;
"

APP_DIR="$HOME/.local/share/applications"
mkdir -p "$APP_DIR"
printf "%s" "$DESKTOP_ENTRY" > "$APP_DIR/zentriqsec-lms.desktop"
chmod +x "$APP_DIR/zentriqsec-lms.desktop"

if [ -d "$HOME/Desktop" ]; then
    cp "$APP_DIR/zentriqsec-lms.desktop" "$HOME/Desktop/ZentriqSec_LMS.desktop"
    chmod +x "$HOME/Desktop/ZentriqSec_LMS.desktop"
    if command -v gio >/dev/null 2>&1; then
        gio set "$HOME/Desktop/ZentriqSec_LMS.desktop" metadata::trusted true || true
    fi
fi

echo "Installed ZentriqSec.Community LMS desktop launcher."
