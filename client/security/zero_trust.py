"""
Zero-Trust Runtime Security, Constant Pinning, Anti-Debug & Self-Invalidation Watchdog.
"""

import ctypes
import hashlib
import os
import shutil
import ssl
import subprocess
import sys
from pathlib import Path

import requests

from client import config
from client.security.integrity import CORE_MANIFEST, verify_runtime_integrity

PINNED_CONSTANTS = {
    "APPS_SCRIPT_WEB_APP_URL": "0de3f9854b7b43cb50ebf647ff6e3d23d08130aaf8e3742c1e4962c8eaf8cce2",
    "PRIMARY_ADMIN_EMAIL": "1fada116a25e79a9c9f67e99dbb9b74079481693630744d21eda4fca31d8c58c",
    "RECOVERY_ADMIN_EMAIL": "f107222c8571a82c7fc0fe6f791117af4143914afb6e1a54f19ebd7c8704e031",
}

_BLOCKED_ENV_VARS = (
    "PYTHONINSPECT",
    "PYTHONSTARTUP",
    "LD_PRELOAD",
    "DYLD_INSERT_LIBRARIES",
    "SSLKEYLOGFILE",
)

_WATCHDOG_TIMER = None


def get_manifest_digest() -> str:
    """Return a deterministic SHA-256 digest of the CORE_MANIFEST."""
    joined = "|".join(f"{k}:{v}" for k, v in sorted(CORE_MANIFEST.items()))
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def verify_anti_debug() -> None:
    """Detect debuggers, inspection hooks, env injection, and monkey-patching."""
    if sys.gettrace() is not None:
        raise RuntimeError("Debugger trace hook detected.")
    for var in _BLOCKED_ENV_VARS:
        if os.environ.get(var):
            raise RuntimeError(f"Blocked inspection environment variable detected: {var}")
    if sys.platform == "win32":
        try:
            if ctypes.windll.kernel32.IsDebuggerPresent():
                raise RuntimeError("Windows native debugger detected.")
        except Exception:
            pass
    if getattr(requests.post, "__module__", "") != "requests.api":
        raise RuntimeError("requests.post monkey-patch detected.")
    if getattr(ssl.create_default_context, "__module__", "") != "ssl":
        raise RuntimeError("ssl.create_default_context monkey-patch detected.")


def verify_pinned_constants() -> None:
    """Verify locked production constants against pinned SHA-256 digests."""
    for name, expected in PINNED_CONSTANTS.items():
        val = str(getattr(config, name, "")).encode("utf-8")
        actual = hashlib.sha256(val).hexdigest()
        if actual != expected:
            raise RuntimeError(f"Pinned constant mismatch: {name}")


def verify_zero_trust() -> None:
    """Run all zero-trust integrity, constant-pinning, and anti-debug checks."""
    verify_anti_debug()
    verify_pinned_constants()
    verify_runtime_integrity()


def handle_tamper_violation(reason: str = "") -> None:
    """Freeze UI, wipe local tokens, notify user, and self-invalidate if frozen."""
    try:
        from PyQt6.QtWidgets import QApplication, QMessageBox

        app = QApplication.instance()
        if app is not None:
            for win in app.topLevelWidgets():
                win.setEnabled(False)
            QMessageBox.critical(
                None,
                "ZERO-TRUST SECURITY VIOLATION",
                "ZERO-TRUST SECURITY VIOLATION: Unauthorized tampering detected. "
                "Client invalidated — download a fresh release.",
            )
    except Exception:
        pass

    token_dir = Path.home() / ".zentriqsec_lms"
    if token_dir.exists():
        shutil.rmtree(token_dir, ignore_errors=True)

    if getattr(sys, "frozen", False):
        exe = sys.executable
        if sys.platform == "win32":
            subprocess.Popen(
                ["cmd", "/c", f'ping 127.0.0.1 -n 2 > nul & del /f /q "{exe}"'],
                creationflags=0x00000008,  # DETACHED_PROCESS
            )
        else:
            subprocess.Popen(
                ["sh", "-c", f'sleep 1 && rm -f "{exe}"'],
                start_new_session=True,
            )

    os._exit(1)


def start_watchdog(parent=None):
    """Start a 15-second background QTimer watchdog for continuous verification."""
    global _WATCHDOG_TIMER
    from PyQt6.QtCore import QTimer

    if _WATCHDOG_TIMER is not None:
        return _WATCHDOG_TIMER

    timer = QTimer(parent)
    timer.setInterval(15_000)

    def _tick():
        try:
            verify_zero_trust()
        except Exception as exc:
            handle_tamper_violation(str(exc))

    timer.timeout.connect(_tick)
    timer.start()
    _WATCHDOG_TIMER = timer
    return timer
