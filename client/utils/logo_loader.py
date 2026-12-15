"""
Dynamic logo discovery from the root logos/ directory.
"""

import sys
from pathlib import Path
from typing import Dict, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap

from client.utils.file_security import get_asset_path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


class LogoLoader:
    """Scans logos/ and resolves domain-specific logos with graceful fallbacks."""

    def __init__(self) -> None:
        self._logos_dir = get_asset_path("logos")
        self._cache: Dict[str, Path] = {}
        if not hasattr(sys, "_MEIPASS"):
            try:
                from scripts.normalize_logos import normalize_logos
                normalize_logos(self._logos_dir)
            except Exception:
                pass
        self._discover()

    def _discover(self) -> None:
        if not self._logos_dir.exists() or not self._logos_dir.is_dir():
            return

        files = [
            p for p in sorted(self._logos_dir.iterdir())
            if p.is_file()
            and p.suffix.lower() in IMAGE_EXTS
            and p.name not in ("app_icon.png", "app_icon.ico")
        ]
        if not files:
            return

        for p in files:
            name = p.stem.lower()
            if any(k in name for k in ("red", "offensive")):
                self._cache.setdefault("Red Team", p)
            elif any(k in name for k in ("blue", "defensive")):
                self._cache.setdefault("Blue Team", p)
            elif any(k in name for k in ("teal", "cloud")):
                self._cache.setdefault("Cloud Security", p)
            elif any(k in name for k in ("gray", "grey", "grc")):
                self._cache.setdefault("Gray Team", p)
            elif any(k in name for k in ("primary", "main", "whatsapp", "zentriqsec")):
                self._cache.setdefault("primary", p)

        # Fallback for primary if not matched by keyword
        if "primary" not in self._cache:
            self._cache["primary"] = files[0]

    def get_logo_path(self, domain: str) -> Optional[Path]:
        key = domain
        if domain in ("Teal Team", "Purple Team"):
            key = "Cloud Security"
        elif domain in ("Admin", "Primary", "primary"):
            key = "primary"
        return self._cache.get(key) or self._cache.get("primary")

    def get_pixmap(self, domain: str, size: int = 160) -> QPixmap:
        path = self.get_logo_path(domain)
        if path and path.exists():
            pix = QPixmap(str(path))
            if not pix.isNull():
                return pix.scaled(
                    size,
                    size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
        return QPixmap()
