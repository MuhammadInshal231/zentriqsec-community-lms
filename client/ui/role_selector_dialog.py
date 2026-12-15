"""
Dual-Privilege Account Role Selector Dialog.
Shown when auth_bootstrap returns status == 'choose_role' or role == 'choose_role'.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from client.utils.logo_loader import LogoLoader


class RoleSelectorDialog(QDialog):
    """Allows dual-privilege accounts to choose Member or Administrator session."""

    def __init__(self, logo_loader: LogoLoader):
        super().__init__()
        self.logo_loader = logo_loader
        self.chosen_role: str | None = None

        self.setWindowTitle("ZentriqSec.Community — Select Session Role")
        self.setMinimumWidth(460)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        header = QHBoxLayout()
        logo_lbl = QLabel()
        pix = self.logo_loader.get_pixmap("primary", 64)
        if not pix.isNull():
            logo_lbl.setPixmap(pix)
        header.addWidget(logo_lbl)

        title = QLabel(
            "Backup Security Account Verified (inshalsabirec.edu@gmail.com)\n"
            "Select how you want to enter the portal:"
        )
        title.setObjectName("Heading")
        title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.addWidget(title, 1)
        layout.addLayout(header)

        btn_member = QPushButton("Log in as Student / Community Member")
        btn_member.setObjectName("SecondaryBtn")
        btn_member.setMinimumHeight(42)
        btn_member.clicked.connect(lambda: self._select("member"))
        layout.addWidget(btn_member)

        btn_admin = QPushButton("Log in as Backup Administrator")
        btn_admin.setMinimumHeight(42)
        btn_admin.clicked.connect(lambda: self._select("admin"))
        layout.addWidget(btn_admin)

    def _select(self, role: str) -> None:
        self.chosen_role = role
        self.accept()
