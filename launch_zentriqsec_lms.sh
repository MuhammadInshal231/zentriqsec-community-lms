#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 1. Kill any stale running instance
pkill -f "client.main" 2>/dev/null || true

# 2. Bootstrap environment only if not already bootstrapped
if [ ! -f "$SCRIPT_DIR/.venv/.bootstrapped" ] || [ ! -x "$SCRIPT_DIR/.venv/bin/python" ]; then
    if command -v apt-get >/dev/null 2>&1; then
        MISSING_PKGS=()
        dpkg -s python3-venv >/dev/null 2>&1 || MISSING_PKGS+=(python3-venv)
        dpkg -s python3-pip >/dev/null 2>&1 || MISSING_PKGS+=(python3-pip)
        dpkg -s libxcb-cursor0 >/dev/null 2>&1 || MISSING_PKGS+=(libxcb-cursor0)
        dpkg -s libxkbcommon-x11-0 >/dev/null 2>&1 || MISSING_PKGS+=(libxkbcommon-x11-0)
        dpkg -s libegl1 >/dev/null 2>&1 || MISSING_PKGS+=(libegl1)
        dpkg -s libgl1 >/dev/null 2>&1 || MISSING_PKGS+=(libgl1)

        if [ ${#MISSING_PKGS[@]} -gt 0 ]; then
            if command -v pkexec >/dev/null 2>&1; then
                pkexec bash -c "apt-get update && apt-get install -y ${MISSING_PKGS[*]}"
            else
                sudo apt-get update && sudo apt-get install -y "${MISSING_PKGS[@]}"
            fi
        fi
    fi

    python3 -m venv "$SCRIPT_DIR/.venv"
    "$SCRIPT_DIR/.venv/bin/python" -m pip install --upgrade pip --quiet
    "$SCRIPT_DIR/.venv/bin/pip" install -r "$SCRIPT_DIR/requirements.txt" --quiet
    "$SCRIPT_DIR/.venv/bin/python" "$SCRIPT_DIR/scripts/normalize_logos.py" || true
    touch "$SCRIPT_DIR/.venv/.bootstrapped"
fi

# 3. Force-refresh desktop & menu shortcuts (<0.1s)
"$SCRIPT_DIR/scripts/install_linux_desktop.sh" >/dev/null 2>&1 || true

# 4. Launch fresh instance
nohup "$SCRIPT_DIR/.venv/bin/python" -m client.main >/dev/null 2>&1 &
