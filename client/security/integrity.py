"""
Runtime Anti-Tamper & Integrity Verification for ZentriqSec.Community LMS.
"""

import hashlib
import os
import sys
from pathlib import Path

CORE_MANIFEST = {
    "client/config.py": "9ede7fadb4de53fb48dde0b7c3324bd05a4ddb640d4e4616f61cb27923426ec3",
    "client/auth/oauth_loopback.py": "89bc3babb9249aa7d0ecb7030f1e736d09be4ca6273223525776618c46d38f93",
    "client/network/api_client.py": "5c18cdabc7a6342306f6b59b95826782ce8a4ff9867696df83e55be0fd0c2988",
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
