"""
Runtime Anti-Tamper & Integrity Verification for ZentriqSec.Community LMS.
"""

import hashlib
import os
import sys
from pathlib import Path

CORE_MANIFEST = {
    "client/config.py": "d8400719d96a8ee3f167ed8dc74253d069f047605ce335a6f0a8627dcb5f36f2",
    "client/auth/oauth_loopback.py": "89bc3babb9249aa7d0ecb7030f1e736d09be4ca6273223525776618c46d38f93",
    "client/network/api_client.py": "fde382d30e3778076416d6ec844b9e5a451f3491c230a32c18865400fbb6610e",
    "client/utils/file_security.py": "defc44a68bc2004a0a6ca25d09b4120cbac37b1cfda4787acf5231b2deba98de",
    "client/ui/login_window.py": "931da0738072626845dd489853f89a0baf76c3aa9f35300d513c99522dfb7f81",
}


def verify_runtime_integrity() -> None:
    """Verify anti-debug environment and SHA-256 digests of core modules."""
    if os.environ.get("PYTHONINSPECT") or os.environ.get("PYTHONSTARTUP") or sys.gettrace() is not None:
        raise RuntimeError("Security Integrity Violation: Debugger or inspection hook detected.")

    if hasattr(sys, "_MEIPASS"):
        return  # Compiled PyInstaller binary

    root = Path(__file__).resolve().parents[2]
    for rel_path, expected_sha in CORE_MANIFEST.items():
        target = root / rel_path
        if not target.exists():
            raise RuntimeError(f"Security Integrity Violation: Missing core file {rel_path}.")
        actual_sha = hashlib.sha256(target.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        if actual_sha != expected_sha:
            raise RuntimeError("Security Integrity Violation: Application files have been modified.")
