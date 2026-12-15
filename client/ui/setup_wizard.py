"""
No-Code First-Time Portal Connection Setup Wizard.
Saves configuration to ~/.zentriqsec_lms/settings.json.
"""

from PyQt6.QtCore import QThreadPool
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from client.config import save_user_settings
from client.network.api_client import ApiClient
from client.ui.workers import ApiWorker
from client.utils.logo_loader import LogoLoader


class SetupWizardDialog(QDialog):
    """GUI wizard for configuring Web App URL and Google OAuth Client ID."""

    def __init__(self, logo_loader: LogoLoader):
        super().__init__()
        self.logo_loader = logo_loader
        self.pool = QThreadPool.globalInstance()
        self.saved_settings: dict | None = None

        self.setWindowTitle("ZentriqSec.Community — First-Time Portal Connection Setup")
        self.setMinimumWidth(500)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        header = QHBoxLayout()
        logo_lbl = QLabel()
        pix = self.logo_loader.get_pixmap("primary", 64)
        if not pix.isNull():
            logo_lbl.setPixmap(pix)
        header.addWidget(logo_lbl)

        title_box = QVBoxLayout()
        t = QLabel("First-Time Portal Connection Setup")
        t.setObjectName("Heading")
        s = QLabel("Enter your ZentriqSec.Community backend details (saved locally).")
        s.setObjectName("SubHeading")
        title_box.addWidget(t)
        title_box.addWidget(s)
        header.addLayout(title_box, 1)
        layout.addLayout(header)

        layout.addWidget(QLabel("Apps Script Web App URL"))
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://script.google.com/macros/s/.../exec")
        layout.addWidget(self.url_input)

        layout.addWidget(QLabel("Google OAuth Client ID"))
        self.client_id_input = QLineEdit()
        self.client_id_input.setPlaceholderText("1234567890-abc.apps.googleusercontent.com")
        layout.addWidget(self.client_id_input)

        layout.addWidget(QLabel("Google OAuth Client Secret (Optional)"))
        self.secret_input = QLineEdit()
        self.secret_input.setPlaceholderText("Leave blank if not required")
        self.secret_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.secret_input)

        self.test_btn = QPushButton("Test & Save Connection")
        self.test_btn.clicked.connect(self._test_and_save)
        layout.addWidget(self.test_btn)

    def _test_and_save(self) -> None:
        url = self.url_input.text().strip()
        cid = self.client_id_input.text().strip()
        secret = self.secret_input.text().strip()

        if not url.startswith("https://script.google.com/"):
            QMessageBox.warning(self, "Invalid Web App URL", "Web App URL must start with https://script.google.com/")
            return
        if not cid.endswith(".apps.googleusercontent.com"):
            QMessageBox.warning(self, "Invalid Client ID", "Google OAuth Client ID must end with .apps.googleusercontent.com")
            return

        self.test_btn.setEnabled(False)
        self.test_btn.setText("Testing Connection...")
        api = ApiClient(web_app_url=url, client_id=cid, client_secret=secret)
        worker = ApiWorker(api.ping, timeout=10)
        worker.signals.result.connect(lambda _: self._on_ping_ok(url, cid, secret))
        worker.signals.error.connect(self._on_ping_error)
        self.pool.start(worker)

    def _on_ping_ok(self, url: str, cid: str, secret: str) -> None:
        self.saved_settings = save_user_settings(url, cid, secret)
        QMessageBox.information(self, "Connected", "Connection verified and saved!")
        self.accept()

    def _on_ping_error(self, err: str) -> None:
        self.test_btn.setEnabled(True)
        self.test_btn.setText("Test & Save Connection")
        QMessageBox.critical(self, "Connection Failed", f"Could not reach backend:\n{err}")
