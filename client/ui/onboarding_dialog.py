"""
Onboarding & First-Time Domain Setup Dialogs with Live Domain Logo & Theme Preview.
"""

from datetime import date

from PyQt6.QtCore import Qt, QThreadPool
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from client.domain_catalog import PRIMARY_DOMAINS, canonical_domain, get_specializations_for_domain
from client.network.api_client import ApiClient
from client.ui.theme_manager import ThemeManager
from client.ui.workers import ApiWorker
from client.utils.logo_loader import LogoLoader


class OnboardingRequestDialog(QDialog):
    """Shown when role == 'unregistered'."""

    def __init__(self, api: ApiClient, logo_loader: LogoLoader, email: str, pending: bool = False):
        super().__init__()
        self.api = api
        self.logo_loader = logo_loader
        self.email = email
        self.pool = QThreadPool.globalInstance()
        self.approved_profile: dict | None = None

        self.setWindowTitle("ZentriqSec.Community — Access Request")
        self.setMinimumWidth(480)
        self._build_ui(pending)

    def _build_ui(self, pending: bool) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(16)

        header = QHBoxLayout()
        self.logo_lbl = QLabel()
        pix = self.logo_loader.get_pixmap("primary", 64)
        if not pix.isNull():
            self.logo_lbl.setPixmap(pix)
        header.addWidget(self.logo_lbl)

        title_box = QVBoxLayout()
        t = QLabel("Request Community Access")
        t.setObjectName("Heading")
        s = QLabel(f"Verified Account: {self.email}  |  Date: {date.today().isoformat()}")
        s.setObjectName("SubHeading")
        title_box.addWidget(t)
        title_box.addWidget(s)
        header.addLayout(title_box, 1)
        layout.addLayout(header)

        if pending:
            card = QFrame()
            card.setObjectName("Card")
            cl = QVBoxLayout(card)
            lbl = QLabel(
                "Your request is pending. Please wait for your approval.\n"
                "You can check your approval status below once an administrator approves your account."
            )
            lbl.setWordWrap(True)
            cl.addWidget(lbl)
            layout.addWidget(card)

            btn_row = QHBoxLayout()
            self.check_btn = QPushButton("Check Approval Status")
            self.check_btn.clicked.connect(self._check_approval_status)
            close_btn = QPushButton("Close")
            close_btn.setObjectName("SecondaryBtn")
            close_btn.clicked.connect(self.accept)
            btn_row.addWidget(self.check_btn)
            btn_row.addWidget(close_btn)
            layout.addLayout(btn_row)
            return

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Full Name (e.g., Alex Mercer)")
        layout.addWidget(QLabel("Full Name"))
        layout.addWidget(self.name_input)

        self.track_combo = QComboBox()
        self.track_combo.addItems(PRIMARY_DOMAINS)
        self.track_combo.currentTextChanged.connect(self._on_track_changed)
        layout.addWidget(QLabel("Step 1 — Main Domain"))
        layout.addWidget(self.track_combo)

        self.spec_combo = QComboBox()
        self.spec_combo.setEditable(True)
        if self.spec_combo.lineEdit() is not None:
            self.spec_combo.lineEdit().setPlaceholderText(
                "Select or type your exact specialization (e.g. Web Penetration Testing)..."
            )
        self.spec_combo.currentTextChanged.connect(self._update_submit_state)
        layout.addWidget(QLabel("Step 2 — Inner Field / Specialization"))
        layout.addWidget(self.spec_combo)

        self.submit_btn = QPushButton("Confirm & Continue")
        self.submit_btn.clicked.connect(self._submit)
        layout.addWidget(self.submit_btn)

        self._on_track_changed(self.track_combo.currentText())

    def _on_track_changed(self, track: str) -> None:
        self.spec_combo.blockSignals(True)
        self.spec_combo.clear()
        self.spec_combo.addItems(get_specializations_for_domain(track))
        self.spec_combo.setCurrentIndex(0)
        self.spec_combo.blockSignals(False)
        self._update_submit_state()
        pix = self.logo_loader.get_pixmap(track, 64)
        if not pix.isNull():
            self.logo_lbl.setPixmap(pix)
        ThemeManager.apply_theme(track)

    def _update_submit_state(self) -> None:
        has_spec = bool(self.spec_combo.currentText().strip())
        self.submit_btn.setEnabled(has_spec)

    def _submit(self) -> None:
        full_name = self.name_input.text().strip()
        if not full_name:
            QMessageBox.warning(self, "Required", "Please enter your full name.")
            return
        track = canonical_domain(self.track_combo.currentText().strip())
        spec = self.spec_combo.currentText().strip()
        if not spec:
            QMessageBox.warning(self, "Required", "Please select or type your exact specialization.")
            return

        self.submit_btn.setEnabled(False)
        worker = ApiWorker(
            self.api.call,
            "submit_access_request",
            {
                "full_name": full_name,
                "track": track,
                "specialization": spec,
                "requested_track": track,
                "requested_specialization": spec,
            },
        )
        worker.signals.result.connect(self._on_submitted)
        worker.signals.error.connect(self._on_error)
        self.pool.start(worker)

    def _on_submitted(self, res: dict) -> None:
        ThemeManager.apply_theme("primary")
        status = res.get("status", "")
        if status == "ok" and res.get("role") == "member" and res.get("profile"):
            self.approved_profile = res["profile"]
            self.accept()
            return
        if status in ("ok", "pending", "already_pending"):
            QMessageBox.information(
                self,
                "Request Pending",
                "Your request is pending. Please wait for your approval.",
            )
            self.accept()
        else:
            self.submit_btn.setEnabled(True)
            QMessageBox.critical(self, "Submission Failed", res.get("message", "Unknown error."))

    def _check_approval_status(self) -> None:
        if hasattr(self, "check_btn"):
            self.check_btn.setEnabled(False)
        worker = ApiWorker(self.api.call, "auth_bootstrap", {})
        worker.signals.result.connect(self._on_status_checked)
        worker.signals.error.connect(self._on_status_error)
        self.pool.start(worker)

    def _on_status_checked(self, res: dict) -> None:
        if hasattr(self, "check_btn"):
            self.check_btn.setEnabled(True)
        if res.get("status") == "ok" and res.get("role") == "member" and res.get("profile"):
            self.approved_profile = res["profile"]
            self.accept()
            return
        QMessageBox.information(
            self,
            "Still Pending",
            "Your request is pending. Please wait for your approval.",
        )

    def _on_status_error(self, err: str) -> None:
        if hasattr(self, "check_btn"):
            self.check_btn.setEnabled(True)
        QMessageBox.critical(self, "Status Check Failed", err)

    def _on_error(self, err: str) -> None:
        self.submit_btn.setEnabled(True)
        QMessageBox.critical(self, "Submission Failed", err)


class CompleteDomainDialog(QDialog):
    """Shown when role == 'member' and needs_domain_setup == True."""

    def __init__(self, api: ApiClient, logo_loader: LogoLoader, email: str):
        super().__init__()
        self.api = api
        self.logo_loader = logo_loader
        self.email = email
        self.pool = QThreadPool.globalInstance()
        self.approved_profile: dict | None = None
        self.selected_domain = ""
        self.selected_spec = ""

        self.setWindowTitle("ZentriqSec.Community — Complete Domain Setup")
        self.setMinimumWidth(460)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(16)

        header = QHBoxLayout()
        self.logo_lbl = QLabel()
        pix = self.logo_loader.get_pixmap("primary", 64)
        if not pix.isNull():
            self.logo_lbl.setPixmap(pix)
        header.addWidget(self.logo_lbl)

        title = QLabel("Complete Your Domain Profile")
        title.setObjectName("Heading")
        header.addWidget(title, 1)
        layout.addLayout(header)

        self.domain_combo = QComboBox()
        self.domain_combo.addItems(PRIMARY_DOMAINS)
        self.domain_combo.currentTextChanged.connect(self._on_domain_changed)
        layout.addWidget(QLabel("Select Domain"))
        layout.addWidget(self.domain_combo)

        self.spec_input = QLineEdit()
        self.spec_input.setPlaceholderText("Enter your Specific Domain (e.g., Penetration Testing)")
        layout.addWidget(QLabel("Specific Domain"))
        layout.addWidget(self.spec_input)

        self.save_btn = QPushButton("Save Domain Profile")
        self.save_btn.clicked.connect(self._save)
        layout.addWidget(self.save_btn)

        self._on_domain_changed(self.domain_combo.currentText())

    def _on_domain_changed(self, domain: str) -> None:
        pix = self.logo_loader.get_pixmap(domain, 64)
        if not pix.isNull():
            self.logo_lbl.setPixmap(pix)
        ThemeManager.apply_theme(domain)

    def _save(self) -> None:
        domain = self.domain_combo.currentText()
        spec = self.spec_input.text().strip()
        if not spec:
            QMessageBox.warning(self, "Required", "Please enter your Specific Domain.")
            return

        self.save_btn.setEnabled(False)
        self.selected_domain = domain
        self.selected_spec = spec

        worker = ApiWorker(
            self.api.call,
            "complete_member_domain",
            {"domain": domain, "specific_domain": spec},
        )
        worker.signals.result.connect(lambda _: self.accept())
        worker.signals.error.connect(self._on_error)
        self.pool.start(worker)

    def _check_approval_status(self) -> None:
        if hasattr(self, "check_btn"):
            self.check_btn.setEnabled(False)
        worker = ApiWorker(self.api.call, "auth_bootstrap", {})
        worker.signals.result.connect(self._on_status_checked)
        worker.signals.error.connect(self._on_status_error)
        self.pool.start(worker)

    def _on_status_checked(self, res: dict) -> None:
        if hasattr(self, "check_btn"):
            self.check_btn.setEnabled(True)
        if res.get("status") == "ok" and res.get("role") == "member" and res.get("profile"):
            self.approved_profile = res["profile"]
            self.accept()
            return
        QMessageBox.information(
            self,
            "Still Pending",
            "Your request is pending. Please wait for your approval.",
        )

    def _on_status_error(self, err: str) -> None:
        if hasattr(self, "check_btn"):
            self.check_btn.setEnabled(True)
        QMessageBox.critical(self, "Status Check Failed", err)

    def _on_error(self, err: str) -> None:
        self.save_btn.setEnabled(True)
        QMessageBox.critical(self, "Error", err)
