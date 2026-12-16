"""
Cross-platform Desktop & App Menu Shortcut Installer for ZentriqSec.Community LMS.
Generates a shield icon in client/assets/ and creates shortcuts on Windows and Linux.
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT_DIR / "client" / "assets"
PNG_ICON = ASSETS_DIR / "zentriqsec.png"
ICO_ICON = ASSETS_DIR / "zentriqsec.ico"


def ensure_icons() -> None:
    """Generate clean ZentriqSec shield icons (.png and .ico) if missing."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    if PNG_ICON.exists() and ICO_ICON.exists():
        return

    from PIL import Image, ImageDraw

    size = 256
    img = Image.new("RGBA", (size, size), (11, 13, 17, 255))
    draw = ImageDraw.Draw(img)

    # Outer shield polygon
    shield = [
        (128, 20),
        (220, 56),
        (206, 152),
        (128, 236),
        (50, 152),
        (36, 56),
    ]
    draw.polygon(shield, fill=(22, 26, 35, 255), outline=(230, 57, 70, 255), width=10)

    # Inner accent diamond
    inner = [(128, 68), (176, 124), (128, 184), (80, 124)]
    draw.polygon(inner, fill=(230, 57, 70, 220))

    img.save(PNG_ICON, format="PNG")
    img.save(ICO_ICON, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (32, 32)])


def install_windows_shortcuts() -> None:
    """Create Desktop and Start Menu shortcuts on Windows."""
    bat_path = ROOT_DIR / "ZentriqSec_LMS.bat"
    desktop = Path(os.environ.get("USERPROFILE", Path.home())) / "Desktop"
    start_menu = Path(os.environ.get("APPDATA", Path.home())) / "Microsoft" / "Windows" / "Start Menu" / "Programs"

    targets = [
        desktop / "ZentriqSec Community LMS.lnk",
        start_menu / "ZentriqSec Community LMS.lnk",
    ]

    for lnk in targets:
        lnk.parent.mkdir(parents=True, exist_ok=True)
        ps_script = (
            f'$ws = New-Object -ComObject WScript.Shell; '
            f'$s = $ws.CreateShortcut("{lnk}"); '
            f'$s.TargetPath = "{bat_path}"; '
            f'$s.WorkingDirectory = "{ROOT_DIR}"; '
            f'$s.IconLocation = "{ICO_ICON}"; '
            f'$s.Description = "ZentriqSec.Community LMS"; '
            f'$s.Save()'
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def install_linux_shortcuts() -> None:
    """Create .desktop entries in Applications menu and Desktop on Linux."""
    launcher = ROOT_DIR / "launch_zentriqsec_lms.sh"
    entry = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=ZentriqSec Community LMS\n"
        "Comment=Enterprise Cybersecurity Operations & Learning Portal\n"
        f"Exec=\"{launcher}\"\n"
        f"Path={ROOT_DIR}\n"
        f"Icon={PNG_ICON}\n"
        "Terminal=false\n"
        "Categories=Education;Security;\n"
    )

    apps_dir = Path.home() / ".local" / "share" / "applications"
    desktop_dir = Path.home() / "Desktop"
    targets = [
        apps_dir / "zentriqsec-lms.desktop",
        desktop_dir / "ZentriqSec-LMS.desktop",
    ]

    for path in targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(entry, encoding="utf-8")
        os.chmod(path, 0o755)
        if path.parent == desktop_dir:
            subprocess.run(
                ["gio", "set", str(path), "metadata::trusted", "true"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )


def main() -> None:
    ensure_icons()
    if sys.platform == "win32":
        install_windows_shortcuts()
    else:
        install_linux_shortcuts()
    print("Desktop & App Menu shortcuts installed.")


if __name__ == "__main__":
    main()
