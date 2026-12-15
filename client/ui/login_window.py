"""
ZentriqSec.Community Login Window (Zero-Password Google OAuth 2.0 PKCE).
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from client.ui.icons import get_svg_icon
from client.ui.theme_manager import ThemeManager
from client.utils.logo_loader import LogoLoader


class LoginWindow(QMainWindow):
    sign_in_requested = pyqtSignal()

    def __init__(self, logo_loader: LogoLoader):
        super().__init__()
        self.logo_loader = logo_loader
        self.setWindowTitle("ZentriqSec.Community — Operations & Learning Portal")
        self.setMinimumSize(520, 600)

        pix = self.logo_loader.get_pixmap("primary", 64)
        if not pix.isNull():
            from PyQt6.QtGui import QIcon
            self.setWindowIcon(QIcon(pix))

        self._build_ui()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setObjectName("LoginCard")
        card.setFixedWidth(440)
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 12)
        shadow.setColor(QColor(0, 0, 0, 140))
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(36, 40, 36, 36)
        layout.setSpacing(16)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_label.setStyleSheet("background-color: transparent;")
        logo_pix = self.logo_loader.get_pixmap("primary", 180)
        if not logo_pix.isNull():
            logo_label.setPixmap(logo_pix)
        layout.addWidget(logo_label)

        title = QLabel("ZentriqSec.Community")
        title.setObjectName("Heading")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Enterprise Operations & Cyber Learning Portal")
        subtitle.setObjectName("SubHeading")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        badge_row = QHBoxLayout()
        badge_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge = QLabel("Zero-Password OAuth 2.0 Verified Session")
        badge.setObjectName("RoleBadge")
        badge_row.addWidget(badge)
        layout.addLayout(badge_row)

        self.sign_in_btn = QPushButton("  Continue with Google")
        self.sign_in_btn.setIcon(get_svg_icon("lock", "#FFFFFF", 18))
        self.sign_in_btn.setMinimumHeight(46)
        self.sign_in_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sign_in_btn.clicked.connect(self._on_sign_in_clicked)
        layout.addWidget(self.sign_in_btn)

        self.status_label = QLabel("Ready to authenticate.")
        self.status_label.setObjectName("SubHeading")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        footer = QLabel("OAuth 2.0 PKCE  •  SHA-256 Verified  •  Role-Isolated Access")
        footer.setObjectName("SubHeading")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet("font-size: 11px; color: #6B7280; background-color: transparent;")
        layout.addWidget(footer)

        outer.addWidget(card)

    def _on_sign_in_clicked(self) -> None:
        self.sign_in_btn.setEnabled(False)
        self.status_label.setText("Opening browser for Google OAuth 2.0 verification...")
        self.sign_in_requested.emit()

    def set_status(self, text: str, enable_button: bool = True) -> None:
        self.status_label.setText(text)
        self.sign_in_btn.setEnabled(enable_button)

    def reset_view(self) -> None:
        ThemeManager.apply_theme("primary")
        self.set_status("Ready to authenticate.", enable_button=True)
