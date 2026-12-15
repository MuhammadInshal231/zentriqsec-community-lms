"""
File packaging, SHA-256 integrity verification, and PyInstaller asset resolution.
"""

import base64
import hashlib
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Dict

from client.config import MAX_UPLOAD_MB, WARN_EXTENSIONS


def get_asset_path(relative_path: str) -> Path:
    """
    Resolve an asset path both from source (project root) and inside a PyInstaller bundle.
    """
    if hasattr(sys, "_MEIPASS"):
        base_path = Path(getattr(sys, "_MEIPASS"))
    else:
        base_path = Path(__file__).resolve().parents[2]
    return base_path / relative_path


def prepare_upload_package(target_path: str | Path) -> Dict[str, object]:
    """
    Package a file or directory (auto-zipped) for upload, enforce MAX_UPLOAD_MB,
    and compute SHA-256 hex digest + Base64 payload.
    """
    src = Path(target_path)
    if not src.exists():
        raise FileNotFoundError(f"Path not found: {src}")

    temp_zip_path: Path | None = None
    try:
        if src.is_dir():
            tmp_dir = Path(tempfile.gettempdir())
            archive_base = tmp_dir / f"zentriqsec_{src.name}"
            zip_file = shutil.make_archive(str(archive_base), "zip", root_dir=str(src))
            temp_zip_path = Path(zip_file)
            package_path = temp_zip_path
            file_name = f"{src.name}.zip"
        else:
            if src.suffix.lower() in WARN_EXTENSIONS:
                raise ValueError(
                    f"Raw VM disk images ({src.suffix}) are not permitted. "
                    "Please submit reports, scripts, or compressed artifacts under 35 MB."
                )
            package_path = src
            file_name = src.name

        size_bytes = package_path.stat().st_size
        size_mb = size_bytes / (1024 * 1024)
        if size_mb > MAX_UPLOAD_MB:
            raise ValueError(
                f"Package size ({size_mb:.2f} MB) exceeds the {MAX_UPLOAD_MB} MB limit."
            )

        raw_bytes = package_path.read_bytes()
        sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
        b64_data = base64.b64encode(raw_bytes).decode("ascii")

        return {
            "file_name": file_name,
            "size_mb": round(size_mb, 2),
            "sha256_hash": sha256_hex,
            "file_base64": b64_data,
        }
    finally:
        if temp_zip_path and temp_zip_path.exists():
            try:
                temp_zip_path.unlink()
            except OSError:
                pass


def verify_and_save_download(
    file_base64: str,
    expected_sha256: str,
    save_path: str | Path,
) -> Path:
    """
    Decode Base64 bytes, verify SHA-256 checksum BEFORE writing to disk.
    """
    raw_bytes = base64.b64decode(file_base64)
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    if expected_sha256 and actual_sha.lower() != expected_sha256.lower().strip():
        raise ValueError(
            f"SHA-256 integrity mismatch!\nExpected: {expected_sha256}\nActual:   {actual_sha}"
        )

    dest = Path(save_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw_bytes)
    return dest
