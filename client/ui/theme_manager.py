"""
Centralized Dynamic Theme Manager for ZentriqSec.Community.
Switches QSS palette, accent colors, and active domain state.
"""

from dataclasses import dataclass
from typing import Dict

from PyQt6.QtWidgets import QApplication


@dataclass(frozen=True)
class DomainPalette:
    name: str
    accent: str
    secondary: str
    hover: str
    pill_border: str
    tint: str


PALETTES: Dict[str, DomainPalette] = {
    "primary": DomainPalette(
        name="Primary",
        accent="#E63946",
        secondary="#F4A261",
        hover="#F0525E",
        pill_border="#E63946",
        tint="rgba(230, 57, 70, 0.14)",
    ),
    "Red Team": DomainPalette(
        name="Red Team",
        accent="#EF4444",
        secondary="#991B1B",
        hover="#F87171",
        pill_border="#EF4444",
        tint="rgba(239, 68, 68, 0.14)",
    ),
    "Blue Team": DomainPalette(
        name="Blue Team",
        accent="#3B82F6",
        secondary="#1E3A8A",
        hover="#60A5FA",
        pill_border="#3B82F6",
        tint="rgba(59, 130, 246, 0.14)",
    ),
    "Cloud Security": DomainPalette(
        name="Cloud Security",
        accent="#14B8A6",
        secondary="#115E59",
        hover="#2DD4BF",
        pill_border="#14B8A6",
        tint="rgba(20, 184, 166, 0.14)",
    ),
    "Gray Team": DomainPalette(
        name="Gray Team",
        accent="#94A3B8",
        secondary="#334155",
        hover="#CBD5E1",
        pill_border="#94A3B8",
        tint="rgba(148, 163, 184, 0.14)",
    ),
    "Admin": DomainPalette(
        name="Admin",
        accent="#D4AF37",
        secondary="#AA820A",
        hover="#F5D061",
        pill_border="#D4AF37",
        tint="rgba(212, 175, 55, 0.16)",
    ),
}


class ThemeManager:
    """Generates and applies domain-specific obsidian QSS stylesheets."""

    _current_domain: str = "primary"

    @classmethod
    def normalize_domain(cls, domain_name: str | None) -> str:
        raw = str(domain_name or "").strip()
        if raw.lower() == "admin":
            return "Admin"
        if raw.lower() in ("primary", "all", ""):
            return "primary"
        if "Red Team" in raw:
            return "Red Team"
        if "Blue Team" in raw:
            return "Blue Team"
        if "Cloud Security" in raw or raw in ("Teal Team", "Purple Team"):
            return "Cloud Security"
        if "Gray Team" in raw:
            return "Gray Team"
        if raw in PALETTES:
            return raw
        return "primary"

    @classmethod
    def get_palette(cls, domain_name: str | None = None) -> DomainPalette:
        key = cls.normalize_domain(domain_name or cls._current_domain)
        return PALETTES[key]

    @classmethod
    def current_accent(cls) -> str:
        return cls.get_palette().accent

    @classmethod
    def apply_theme(cls, domain_name: str) -> DomainPalette:
        key = cls.normalize_domain(domain_name)
        cls._current_domain = key
        palette = PALETTES[key]

        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(cls._build_qss(palette))
        return palette

    @staticmethod
    def _build_qss(p: DomainPalette) -> str:
        return f"""
QMainWindow, QDialog, QWidget {{
    background-color: #0B0D11;
    color: #E5E7EB;
    font-family: 'Segoe UI', 'Inter', 'Ubuntu', sans-serif;
    font-size: 13px;
}}

QLabel {{
    background-color: transparent;
    border: none;
}}

QFrame#Card, QFrame#KpiCard, QFrame#TopBar, QFrame#TableCard {{
    background-color: #13161D;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 16px;
}}

QFrame#KpiCard {{
    border-radius: 14px;
}}

QFrame#LoginCard {{
    background-color: #13161D;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 20px;
}}

QFrame#DialogCard {{
    background-color: #13161D;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 18px;
}}

QFrame#Sidebar {{
    background-color: #13161D;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 16px;
}}

QFrame#IdentityCard {{
    background-color: #1A1E28;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 14px;
}}

QLabel#Heading {{
    color: #F9FAFB;
    font-size: 20px;
    font-weight: 700;
}}

QLabel#SubHeading {{
    color: #9CA3AF;
    font-size: 12px;
}}

QLabel#KpiLabel {{
    color: #9CA3AF;
    font-size: 11px;
    font-weight: 600;
}}

QLabel#KpiValue {{
    color: #F9FAFB;
    font-size: 20px;
    font-weight: 700;
}}

QLabel#RoleBadge {{
    background-color: {p.tint};
    color: #F9FAFB;
    border: 1px solid {p.pill_border};
    border-radius: 12px;
    padding: 4px 12px;
    font-weight: 600;
    font-size: 11px;
}}

QLabel#StatusPill {{
    background-color: rgba(16, 185, 129, 0.14);
    color: #34D399;
    border: 1px solid rgba(52, 211, 153, 0.35);
    border-radius: 12px;
    padding: 4px 12px;
    font-weight: 600;
    font-size: 11px;
}}

QLabel#InfoBanner {{
    background-color: #1A1E28;
    color: #CBD5E1;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 10px 14px;
    font-size: 12px;
}}

QLabel#AvatarBadge {{
    background-color: {p.tint};
    color: {p.accent};
    border: 1px solid {p.pill_border};
    border-radius: 18px;
    font-weight: 700;
    font-size: 13px;
}}

QPushButton {{
    background-color: {p.accent};
    color: #FFFFFF;
    border: none;
    border-radius: 10px;
    padding: 10px 18px;
    font-weight: 600;
}}

QPushButton:hover {{
    background-color: {p.hover};
}}

QPushButton:pressed {{
    background-color: {p.secondary};
}}

QPushButton:disabled {{
    background-color: #1F242D;
    color: #6B7280;
}}

QPushButton#SecondaryBtn {{
    background-color: rgba(255, 255, 255, 0.05);
    color: #E5E7EB;
    border: 1px solid rgba(255, 255, 255, 0.10);
}}

QPushButton#SecondaryBtn:hover {{
    background-color: rgba(255, 255, 255, 0.09);
    border-color: {p.accent};
}}

QPushButton#DangerBtn {{
    background-color: rgba(239, 68, 68, 0.18);
    color: #FCA5A5;
    border: 1px solid rgba(239, 68, 68, 0.4);
}}

QPushButton#DangerBtn:hover {{
    background-color: #DC2626;
    color: #FFFFFF;
}}

QPushButton#NavBtn {{
    background-color: transparent;
    color: #9CA3AF;
    text-align: left;
    padding: 10px 14px;
    border-radius: 10px;
    font-weight: 500;
}}

QPushButton#NavBtn:hover {{
    background-color: #1A1E28;
    color: #F9FAFB;
}}

QPushButton#NavBtn[active="true"] {{
    background-color: {p.tint};
    color: #FFFFFF;
    border-left: 3px solid {p.pill_border};
    font-weight: 700;
}}

QLineEdit, QComboBox, QTextEdit {{
    background-color: #1A1E28;
    color: #F9FAFB;
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 10px;
    padding: 9px 14px;
}}

QLineEdit:focus, QComboBox:focus, QTextEdit:focus {{
    border: 1px solid {p.accent};
}}

QComboBox::drop-down {{
    border: none;
    width: 26px;
}}

QComboBox QAbstractItemView {{
    background-color: #13161D;
    color: #F9FAFB;
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 10px;
    selection-background-color: {p.tint};
    padding: 4px;
}}

QTableWidget {{
    background-color: #13161D;
    alternate-background-color: #161A23;
    color: #E5E7EB;
    gridline-color: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 14px;
    selection-background-color: {p.tint};
    selection-color: #FFFFFF;
}}

QTableWidget::item {{
    padding: 8px 10px;
    border-radius: 6px;
}}

QHeaderView::section {{
    background-color: #1A1E28;
    color: #9CA3AF;
    padding: 10px 12px;
    border: none;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    font-weight: 600;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 4px 2px;
}}

QScrollBar::handle:vertical {{
    background: rgba(255, 255, 255, 0.16);
    border-radius: 4px;
    min-height: 24px;
}}

QScrollBar::handle:vertical:hover {{
    background: {p.accent};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 8px;
    margin: 2px 4px;
}}

QScrollBar::handle:horizontal {{
    background: rgba(255, 255, 255, 0.16);
    border-radius: 4px;
    min-width: 24px;
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

QProgressBar {{
    background-color: #1A1E28;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 6px;
    height: 8px;
    text-align: center;
}}

QProgressBar::chunk {{
    background-color: {p.accent};
    border-radius: 6px;
}}
"""
