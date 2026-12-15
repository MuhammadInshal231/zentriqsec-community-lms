"""
Idempotent Logo Normalization & Icon Generation for ZentriqSec.Community LMS.
Standardizes logos/ filenames to:
  - logo_primary.<ext>
  - logo_red.<ext>
  - logo_blue.<ext>
  - logo_teal.<ext>
  - logo_gray.<ext>
And generates logos/app_icon.ico (multi-res) and logos/app_icon.png (256x256).
"""

from pathlib import Path
from typing import Optional

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def _classify_logo(stem: str) -> Optional[str]:
    s = stem.lower()
    if s in ("logo_primary", "logo_red", "logo_blue", "logo_teal", "logo_gray"):
        return s
    if any(k in s for k in ("red", "offensive")):
        return "logo_red"
    if any(k in s for k in ("blue", "defensive")):
        return "logo_blue"
    if any(k in s for k in ("teal", "cloud")):
        return "logo_teal"
    if any(k in s for k in ("gray", "grey", "grc")):
        return "logo_gray"
    if any(k in s for k in ("primary", "main", "whatsapp", "zentriqsec")):
        return "logo_primary"
    return None


def normalize_logos(logos_dir: Path) -> None:
    if not logos_dir.exists() or not logos_dir.is_dir():
        return

    for p in sorted(logos_dir.iterdir()):
        if not p.is_file() or p.suffix.lower() not in IMAGE_EXTS:
            continue
        if p.name in ("app_icon.png", "app_icon.ico"):
            continue
        target_stem = _classify_logo(p.stem)
        if not target_stem:
            continue
        target_path = logos_dir / f"{target_stem}{p.suffix.lower()}"
        if p != target_path and not target_path.exists():
            p.rename(target_path)

    _generate_app_icons(logos_dir)


def _generate_app_icons(logos_dir: Path) -> None:
    primary_path = None
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        candidate = logos_dir / f"logo_primary{ext}"
        if candidate.exists():
            primary_path = candidate
            break
    if not primary_path:
        return

    ico_path = logos_dir / "app_icon.ico"
    png_path = logos_dir / "app_icon.png"
    if ico_path.exists() and png_path.exists():
        return

    try:
        from PIL import Image

        with Image.open(primary_path) as img:
            rgba = img.convert("RGBA")
            if not png_path.exists():
                rgba.resize((256, 256), Image.Resampling.LANCZOS).save(png_path, format="PNG")
            if not ico_path.exists():
                sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
                rgba.save(ico_path, format="ICO", sizes=sizes)
    except Exception:
        # Fallback to PyQt6 QImage if Pillow is not installed
        try:
            from PyQt6.QtCore import Qt
            from PyQt6.QtGui import QImage

            qimg = QImage(str(primary_path))
            if not qimg.isNull():
                scaled = qimg.scaled(
                    256,
                    256,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                if not png_path.exists():
                    scaled.save(str(png_path), "PNG")
                if not ico_path.exists():
                    scaled.save(str(ico_path), "ICO")
        except Exception:
            pass


if __name__ == "__main__":
    root_logos = Path(__file__).resolve().parents[1] / "logos"
    normalize_logos(root_logos)
    print(f"Normalized logos in {root_logos}")
