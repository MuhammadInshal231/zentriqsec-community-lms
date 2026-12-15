"""
ZentriqSec.Community Member Dashboard Window.
Dynamically adapts logo, QSS palette, and SVG icons to the member's assigned Domain.
"""

import webbrowser
from pathlib import Path

from PyQt6.QtCore import Qt, QThreadPool, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from client.config import RESOURCE_CATEGORIES, SUBMISSION_TYPES
from client.network.api_client import ApiClient
from client.ui.connection_banner import ConnectionStatusController
from client.ui.icons import get_svg_icon
from client.ui.table_utils import (
    add_checkbox_cell,
    configure_table,
    get_checked_rows,
    make_centered_item,
    safe_clear_table,
    toggle_all_rows,
)
from client.ui.theme_manager import ThemeManager
from client.ui.workers import ApiWorker
from client.utils.file_security import prepare_upload_package, verify_and_save_download
from client.utils.logo_loader import LogoLoader


class MemberDashboardWindow(QMainWindow):
    logged_out = pyqtSignal()

    def __init__(self, api: ApiClient, logo_loader: LogoLoader, profile: dict, user_email: str = ""):
        super().__init__()
        self.api = api
        self.logo_loader = logo_loader
        self.profile = profile or {}
        self.user_email = user_email
        self.email = str(
            self.profile.get("email")
            or self.profile.get("Member_Email")
            or user_email
            or ""
        ).strip().lower()
        self.pool = QThreadPool.globalInstance()
        self.selected_upload_path: Path | None = None
        self.resources_cache: list[dict] = []

        domain = profile.get("domain", "primary")
        self.palette = ThemeManager.apply_theme(domain)

        self.setWindowTitle(f"ZentriqSec.Community — {domain} Portal")
        self.setMinimumSize(1120, 720)

        pix = self.logo_loader.get_pixmap("primary", 64)
        if not pix.isNull():
            from PyQt6.QtGui import QIcon
            self.setWindowIcon(QIcon(pix))

        self._build_ui()
        self.refresh_dashboard()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(16)

        # Sidebar (240px rounded rail)
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(240)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(16, 20, 16, 16)
        sb_layout.setSpacing(8)

        logo_lbl = QLabel()
        logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        domain_pix = self.logo_loader.get_pixmap(self.profile.get("domain", "primary"), 100)
        if not domain_pix.isNull():
            logo_lbl.setPixmap(domain_pix)
        sb_layout.addWidget(logo_lbl)

        brand_lbl = QLabel("ZentriqSec.Community")
        brand_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_lbl.setStyleSheet("font-size: 14px; font-weight: 700; color: #F9FAFB;")
        sb_layout.addWidget(brand_lbl)

        role_badge = QLabel(f"{self.profile.get('domain', 'Member')}")
        role_badge.setObjectName("RoleBadge")
        role_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        role_badge.setWordWrap(True)
        sb_layout.addWidget(role_badge)

        sb_layout.addSpacing(10)

        accent = self.palette.accent
        self.nav_buttons: list[QPushButton] = []
        nav_items = [
            ("Command Overview", "dashboard"),
            ("Submit Deliverable", "upload"),
            ("Resource Library", "library"),
            ("My Exam Results", "results"),
            ("My Profile & Socials", "members"),
        ]
        for idx, (label, icon_name) in enumerate(nav_items):
            btn = QPushButton(f"  {label}")
            btn.setObjectName("NavBtn")
            btn.setIcon(get_svg_icon(icon_name, accent, 18))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _, i=idx: self._switch_page(i))
            sb_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        sb_layout.addStretch()

        # Bottom User Identity Card
        id_card = QFrame()
        id_card.setObjectName("IdentityCard")
        id_layout = QVBoxLayout(id_card)
        id_layout.setContentsMargins(12, 12, 12, 12)
        id_layout.setSpacing(8)

        name = self.profile.get("full_name") or self.profile.get("email", "Member")
        initials = "".join(p[0].upper() for p in name.split()[:2] if p) or "ZS"
        id_row = QHBoxLayout()
        avatar = QLabel(initials)
        avatar.setObjectName("AvatarBadge")
        avatar.setFixedSize(36, 36)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        id_row.addWidget(avatar)

        id_text = QVBoxLayout()
        id_text.setSpacing(2)
        name_lbl = QLabel(name)
        name_lbl.setStyleSheet("font-weight: 600; color: #F9FAFB; font-size: 12px;")
        email_lbl = QLabel(self.profile.get("email", ""))
        email_lbl.setStyleSheet("color: #9CA3AF; font-size: 10px;")
        id_text.addWidget(name_lbl)
        id_text.addWidget(email_lbl)
        id_row.addLayout(id_text, 1)
        id_layout.addLayout(id_row)

        logout_btn = QPushButton("  Sign Out")
        logout_btn.setObjectName("DangerBtn")
        logout_btn.setIcon(get_svg_icon("logout", "#FCA5A5", 15))
        logout_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        logout_btn.clicked.connect(self._logout)
        id_layout.addWidget(logout_btn)

        sb_layout.addWidget(id_card)
        root.addWidget(sidebar)

        # Main Content
        main_area = QVBoxLayout()
        main_area.setContentsMargins(0, 0, 0, 0)
        main_area.setSpacing(14)

        # Executive Top Bar
        top_card = QFrame()
        top_card.setObjectName("TopBar")
        top_bar = QHBoxLayout(top_card)
        top_bar.setContentsMargins(20, 14, 20, 14)
        top_bar.setSpacing(12)

        spec = self.profile.get("specific_domain", "")
        self.section_title = QLabel("Command Overview")
        self.section_title.setObjectName("Heading")
        sub = QLabel(f"{self.profile.get('domain', 'Member')}  •  {spec}")
        sub.setObjectName("SubHeading")
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title_col.addWidget(self.section_title)
        title_col.addWidget(sub)
        top_bar.addLayout(title_col, 1)

        self.progress = QProgressBar()
        self.progress.setFixedWidth(140)
        self.progress.setRange(0, 0)
        self.progress.hide()
        self.conn_ctrl = ConnectionStatusController(self.api, self.refresh_dashboard)

        top_refresh_btn = QPushButton("  Refresh")
        top_refresh_btn.setObjectName("SecondaryBtn")
        top_refresh_btn.setIcon(get_svg_icon("refresh", "#E5E7EB", 15))
        top_refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        top_refresh_btn.clicked.connect(self.refresh_dashboard)

        top_bar.addWidget(self.conn_ctrl.pill)
        top_bar.addWidget(self.progress)
        top_bar.addWidget(top_refresh_btn)
        main_area.addWidget(top_card)
        main_area.addWidget(self.conn_ctrl.banner)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_overview_page())
        self.stack.addWidget(self._build_submit_page())
        self.stack.addWidget(self._build_library_page())
        self.stack.addWidget(self._build_results_page())
        self.stack.addWidget(self._build_profile_page())
        main_area.addWidget(self.stack, 1)

        root.addLayout(main_area, 1)
        self._switch_page(0)

    def _switch_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        titles = [
            "Command Overview",
            "Submit Deliverable",
            "Resource Library",
            "My Exam Results",
            "My Profile & Socials",
        ]
        if hasattr(self, "section_title") and 0 <= index < len(titles):
            self.section_title.setText(titles[index])
        for i, btn in enumerate(self.nav_buttons):
            btn.setProperty("active", "true" if i == index else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _make_kpi_card(self, label_text: str, value_text: str) -> tuple[QFrame, QLabel]:
        card = QFrame()
        card.setObjectName("KpiCard")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(6)
        lbl = QLabel(label_text)
        lbl.setObjectName("KpiLabel")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        val = QLabel(value_text)
        val.setObjectName("KpiValue")
        val.setAlignment(Qt.AlignmentFlag.AlignCenter)
        val.setWordWrap(True)
        cl.addWidget(lbl)
        cl.addWidget(val)
        return card, val

    def _build_overview_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        c1, self.kpi_domain = self._make_kpi_card(
            "Assigned Domain & Track",
            self.profile.get("specific_domain") or self.profile.get("domain", "Member"),
        )
        c2, self.kpi_resources = self._make_kpi_card("Available Lab Resources", "—")
        c3, self.kpi_submissions = self._make_kpi_card("Submitted Reports", "—")
        c4, self.kpi_results = self._make_kpi_card("Verified Evaluations", "—")
        for c in (c1, c2, c3, c4):
            kpi_row.addWidget(c, 1)
        layout.addLayout(kpi_row)

        wa_note = QLabel(
            "Community discussions & announcements run on the official ZentriqSec WhatsApp channel."
        )
        wa_note.setObjectName("InfoBanner")
        wa_note.setWordWrap(True)
        layout.addWidget(wa_note)

        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(20, 18, 20, 18)
        h = QLabel(f"Domain Overview — {self.profile.get('domain', '')}")
        h.setObjectName("Heading")
        cl.addWidget(h)
        self.overview_info = QLabel("Loading your domain resources, submissions, and exam results...")
        self.overview_info.setWordWrap(True)
        cl.addWidget(self.overview_info)
        layout.addWidget(card)
        layout.addStretch()
        return page

    def _build_submit_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(14)

        form_card = QFrame()
        form_card.setObjectName("Card")
        fl = QVBoxLayout(form_card)
        fl.setContentsMargins(20, 20, 20, 20)
        fl.setSpacing(10)

        self.sub_type_combo = QComboBox()
        self.sub_type_combo.addItems(SUBMISSION_TYPES)
        fl.addWidget(QLabel("Submission Type"))
        fl.addWidget(self.sub_type_combo)

        pick_row = QHBoxLayout()
        btn_file = QPushButton("Select File")
        btn_file.setObjectName("SecondaryBtn")
        btn_file.clicked.connect(self._pick_file)
        btn_dir = QPushButton("Select Folder (Auto-ZIP)")
        btn_dir.setObjectName("SecondaryBtn")
        btn_dir.clicked.connect(self._pick_folder)
        pick_row.addWidget(btn_file)
        pick_row.addWidget(btn_dir)
        fl.addLayout(pick_row)

        self.upload_info_lbl = QLabel("No file or folder selected (Max 35 MB).")
        self.upload_info_lbl.setObjectName("SubHeading")
        fl.addWidget(self.upload_info_lbl)

        self.upload_btn = QPushButton("  Upload & Verify SHA-256")
        self.upload_btn.setIcon(get_svg_icon("upload", "#FFFFFF", 16))
        self.upload_btn.clicked.connect(self._upload_submission)
        fl.addWidget(self.upload_btn)

        layout.addWidget(form_card)

        self.sub_table = QTableWidget(0, 5)
        self.sub_table.setAlternatingRowColors(True)
        self.sub_table.setHorizontalHeaderLabels(["Timestamp", "Type", "File Name", "SHA-256", "Status"])
        self.sub_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.sub_table, 1)
        return page

    def _build_library_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        filter_row = QHBoxLayout()
        self.lib_search = QLineEdit()
        self.lib_search.setPlaceholderText("Search resources by title or ID...")
        self.lib_search.textChanged.connect(self._filter_resources)
        self.lib_cat = QComboBox()
        self.lib_cat.addItems(["All Categories"] + RESOURCE_CATEGORIES)
        self.lib_cat.currentTextChanged.connect(self._filter_resources)
        filter_row.addWidget(self.lib_search, 1)
        filter_row.addWidget(self.lib_cat)
        layout.addLayout(filter_row)

        self.res_table = QTableWidget(0, 6)
        self.res_table.setAlternatingRowColors(True)
        self.res_table.setHorizontalHeaderLabels(["ID", "Track", "Specialization", "Category", "Title", "SHA-256"])
        self.res_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.res_table, 1)

        dl_btn = QPushButton("  Download & Verify SHA-256")
        dl_btn.setIcon(get_svg_icon("download", "#FFFFFF", 16))
        dl_btn.clicked.connect(self._download_selected_resource)
        layout.addWidget(dl_btn)
        return page

    def _build_results_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        top_bar = QHBoxLayout()
        privacy_lbl = QLabel("Private Record — Visible only to your authenticated account")
        privacy_lbl.setObjectName("SubHeading")
        refresh_btn = QPushButton("↻ Refresh Results")
        refresh_btn.setObjectName("SecondaryBtn")
        refresh_btn.clicked.connect(self.refresh_dashboard)
        top_bar.addWidget(privacy_lbl, 1)
        top_bar.addWidget(refresh_btn)
        layout.addLayout(top_bar)

        self.results_table = QTableWidget(0, 8)
        configure_table(
            self.results_table,
            ["Select", "Date", "Domain", "Specialization", "Assessment Name", "Score", "Status", "Admin Remarks"],
        )
        layout.addWidget(self.results_table, 1)
        return page

    def _build_profile_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(20, 20, 20, 20)
        cl.setSpacing(10)

        h = QLabel("My Profile & Social Links")
        h.setObjectName("Heading")
        cl.addWidget(h)

        info = QLabel(
            f"Name: {self.profile.get('full_name', '')}  |  "
            f"Email: {self.profile.get('email', '')}  |  "
            f"Domain: {self.profile.get('domain', '')} ({self.profile.get('specific_domain', '')})"
        )
        info.setObjectName("SubHeading")
        cl.addWidget(info)

        self.social_inputs: dict[str, QLineEdit] = {}
        for key, label in [
            ("twitter_link", "Twitter / X Link"),
            ("instagram_link", "Instagram Link"),
            ("github_link", "GitHub Link"),
            ("linkedin_link", "LinkedIn Profile Link"),
        ]:
            cl.addWidget(QLabel(label))
            row = QHBoxLayout()
            inp = QLineEdit(str(self.profile.get(key, "") or ""))
            inp.setPlaceholderText("https://...")
            open_btn = QPushButton("Open")
            open_btn.setObjectName("SecondaryBtn")
            open_btn.clicked.connect(lambda _, i=inp: self._open_social_url(i.text().strip()))
            row.addWidget(inp, 1)
            row.addWidget(open_btn)
            cl.addLayout(row)
            self.social_inputs[key] = inp

        save_btn = QPushButton("Save Social Links")
        save_btn.clicked.connect(self._save_social_links)
        cl.addWidget(save_btn)
        layout.addWidget(card)
        layout.addStretch()
        return page

    def _open_social_url(self, url: str) -> None:
        if url.startswith("https://") or url.startswith("http://"):
            webbrowser.open(url)
        else:
            QMessageBox.warning(self, "Invalid URL", "Please enter a valid https:// URL first.")

    def _save_social_links(self) -> None:
        payload = {
            "full_name": self.profile.get("full_name", ""),
            "domain": self.profile.get("domain", ""),
            "specific_domain": self.profile.get("specific_domain", ""),
        }
        payload.update({k: inp.text().strip() for k, inp in self.social_inputs.items()})
        self.progress.show()
        worker = ApiWorker(self.api.call, "update_member_profile", payload)
        worker.signals.result.connect(lambda res: self._on_social_saved(res, payload))
        worker.signals.error.connect(self._on_error)
        worker.signals.finished.connect(self.progress.hide)
        self.pool.start(worker)

    def _on_social_saved(self, res: dict, payload: dict) -> None:
        self.profile.update(payload)
        QMessageBox.information(self, "Saved", res.get("message", "Social links updated."))
        self.refresh_dashboard()

    def refresh_dashboard(self) -> None:
        self.progress.show()
        worker = ApiWorker(self.api.call, "get_member_dashboard")
        worker.signals.result.connect(self._on_dashboard_loaded)
        worker.signals.error.connect(self._on_error)
        worker.signals.finished.connect(self.progress.hide)
        self.pool.start(worker)

    @staticmethod
    def _s(val) -> str:
        return str(val if val is not None else "")

    @staticmethod
    def _log_member_exception(context: str, exc: Exception) -> None:
        import traceback
        try:
            log_dir = Path.home() / ".zentriqsec_lms"
            log_dir.mkdir(parents=True, exist_ok=True)
            with (log_dir / "app.log").open("a", encoding="utf-8") as fh:
                fh.write(f"\n[{context}] {exc}\n")
                fh.write(traceback.format_exc())
        except Exception:
            pass

    def _on_dashboard_loaded(self, data: dict) -> None:
        QTimer.singleShot(0, lambda d=data: self._render_dashboard_tables(d))

    def _render_dashboard_tables(self, data: dict) -> None:
        try:
            self.resources_cache = data.get("resources") or []
            submissions = data.get("submissions") or []
            results = data.get("results") or []

            self.kpi_resources.setText(str(len(self.resources_cache)))
            self.kpi_submissions.setText(str(len(submissions)))
            self.kpi_results.setText(str(len(results)))

            self.overview_info.setText(
                f"Authorized Resources: {len(self.resources_cache)}\n"
                f"Your Submissions: {len(submissions)}\n"
                f"Graded Assessments: {len(results)}"
            )

            safe_clear_table(self.sub_table)
            self.sub_table.setRowCount(len(submissions))
            for r, s in enumerate(submissions):
                add_checkbox_cell(self.sub_table, r)
                self.sub_table.setItem(r, 1, make_centered_item(self._s(s.get("Timestamp"))))
                self.sub_table.setItem(r, 2, make_centered_item(self._s(s.get("Submission_Type"))))
                self.sub_table.setItem(r, 3, make_centered_item(self._s(s.get("File_Name"))))
                self.sub_table.setItem(r, 4, make_centered_item(self._s(s.get("SHA256_Hash"))[:16] + "..."))
                self.sub_table.setItem(r, 5, make_centered_item(self._s(s.get("Review_Status"))))
            self.sub_table.blockSignals(False)
            self.sub_table.viewport().update()

            self._filter_resources()

            if not getattr(self, "email", ""):
                p = data.get("profile") or {}
                self.email = str(p.get("email") or p.get("Member_Email") or "").strip().lower()

            member_email = self._s(getattr(self, "email", "")).strip().lower()
            own_results = [
                res for res in results
                if not res.get("Member_Email") or self._s(res.get("Member_Email")).strip().lower() == member_email
            ]
            safe_clear_table(self.results_table)
            self.results_table.setRowCount(len(own_results))
            for r, res in enumerate(own_results):
                add_checkbox_cell(self.results_table, r)
                self.results_table.setItem(r, 1, make_centered_item(self._s(res.get("Timestamp") or res.get("Date"))))
                self.results_table.setItem(r, 2, make_centered_item(self._s(res.get("Domain") or res.get("Track"))))
                self.results_table.setItem(r, 3, make_centered_item(self._s(res.get("Specialization"))))
                self.results_table.setItem(r, 4, make_centered_item(self._s(res.get("Assessment_Name"))))
                self.results_table.setItem(r, 5, make_centered_item(self._s(res.get("Score"))))
                self.results_table.setItem(r, 6, make_centered_item(self._s(res.get("Status"))))
                self.results_table.setItem(r, 7, make_centered_item(self._s(res.get("Admin_Remarks"))))
            self.results_table.blockSignals(False)
            self.results_table.viewport().update()
        except Exception as exc:
            self._log_member_exception("MemberDashboardWindow._render_dashboard_tables", exc)
            QMessageBox.warning(self, "Dashboard Load Warning", f"Error rendering dashboard data: {exc}")

    def _update_dl_count(self) -> None:
        if hasattr(self, "dl_selected_btn"):
            n = len(get_checked_rows(self.res_table))
            self.dl_selected_btn.setText(f"⬇ Download Selected ({n})")

    def _download_selected_lectures(self) -> None:
        rows = get_checked_rows(self.res_table)
        if not rows:
            QMessageBox.information(self, "No Selection", "Check one or more lectures to download.")
            return
        folder = QFileDialog.getExistingDirectory(self, "Select Download Folder")
        if not folder:
            return
        for r in rows:
            item = self.res_table.item(r, 1)
            if item is not None:
                res_id = item.text()
                title_item = self.res_table.item(r, 5)
                fname = (title_item.text() if title_item else res_id) or res_id
                dest = Path(folder) / fname
                worker = ApiWorker(self.api.call, "download_resource", {"resource_id": res_id})
                worker.signals.result.connect(lambda d, p=dest: self._save_batch_download(d, p))
                worker.signals.error.connect(self._on_error)
                self.pool.start(worker)
        self.refresh_dashboard()

    def _save_batch_download(self, data: dict, dest: Path) -> None:
        if data.get("status") == "ok" and data.get("file_base64"):
            try:
                verify_and_save_download(data["file_base64"], data.get("sha256_hash", ""), dest)
            except Exception as exc:
                self._log_member_exception("_save_batch_download", exc)

    def _filter_resources(self) -> None:
        q = self.lib_search.text().lower().strip()
        cat = self.lib_cat.currentText()
        filtered = [
            r for r in self.resources_cache
            if (cat == "All Categories" or str(r.get("Category", "")) == cat)
            and (not q or q in str(r.get("Title", "")).lower() or q in str(r.get("Resource_ID", "")).lower())
        ]
        safe_clear_table(self.res_table)
        self.res_table.setRowCount(len(filtered))
        for row, res in enumerate(filtered):
            add_checkbox_cell(self.res_table, row, self._update_dl_count)
            self.res_table.setItem(row, 1, make_centered_item(self._s(res.get("Resource_ID"))))
            self.res_table.setItem(row, 2, make_centered_item(self._s(res.get("Track"))))
            self.res_table.setItem(row, 3, make_centered_item(self._s(res.get("Specialization"))))
            self.res_table.setItem(row, 4, make_centered_item(self._s(res.get("Category"))))
            self.res_table.setItem(row, 5, make_centered_item(self._s(res.get("Title"))))
            self.res_table.setItem(row, 6, make_centered_item(self._s(res.get("SHA256_Hash"))[:16] + "..."))
        self.res_table.blockSignals(False)
        self.res_table.viewport().update()
        self._update_dl_count()

    def _pick_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select Deliverable File")
        if path:
            self.selected_upload_path = Path(path)
            self.upload_info_lbl.setText(f"Selected: {self.selected_upload_path.name}")

    def _pick_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select Deliverable Folder")
        if path:
            self.selected_upload_path = Path(path)
            self.upload_info_lbl.setText(f"Selected Folder (will auto-zip): {self.selected_upload_path.name}")

    def _upload_submission(self) -> None:
        if not self.selected_upload_path:
            QMessageBox.warning(self, "No File", "Please select a file or folder first.")
            return
        try:
            pkg = prepare_upload_package(self.selected_upload_path)
        except Exception as exc:
            QMessageBox.warning(self, "Package Error", str(exc))
            return

        self.upload_btn.setEnabled(False)
        self.progress.show()
        worker = ApiWorker(
            self.api.call,
            "upload_submission",
            {
                "submission_type": self.sub_type_combo.currentText(),
                "file_name": pkg["file_name"],
                "file_base64": pkg["file_base64"],
                "sha256_hash": pkg["sha256_hash"],
            },
            timeout=120,
        )
        worker.signals.result.connect(self._on_upload_done)
        worker.signals.error.connect(self._on_error)
        worker.signals.finished.connect(self._on_upload_finished)
        self.pool.start(worker)

    def _on_upload_done(self, res: dict) -> None:
        QMessageBox.information(self, "Uploaded", res.get("message", "Submission uploaded."))
        self.refresh_dashboard()

    def _on_upload_finished(self) -> None:
        self.upload_btn.setEnabled(True)
        self.progress.hide()

    def _download_selected_resource(self) -> None:
        row = self.res_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "No Selection", "Select a resource row first.")
            return
        res_id = self.res_table.item(row, 0).text()
        expected_sha = next(
            (str(r.get("SHA256_Hash", "")) for r in self.resources_cache if str(r.get("Resource_ID", "")) == res_id),
            "",
        )

        self.progress.show()
        worker = ApiWorker(self.api.call, "download_resource", {"resource_id": res_id}, timeout=120)
        worker.signals.result.connect(lambda data: self._save_downloaded(data, expected_sha))
        worker.signals.error.connect(self._on_error)
        worker.signals.finished.connect(self.progress.hide)
        self.pool.start(worker)

    def _save_downloaded(self, data: dict, expected_sha: str) -> None:
        file_name = data.get("file_name", "resource.bin")
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Verified Resource", file_name)
        if not save_path:
            return
        try:
            dest = verify_and_save_download(data["file_base64"], expected_sha or data.get("sha256_hash", ""), save_path)
            QMessageBox.information(self, "Verified & Saved", f"SHA-256 verified.\nSaved to: {dest}")
        except Exception as exc:
            QMessageBox.critical(self, "Integrity Error", str(exc))

    def _on_error(self, err: str) -> None:
        QMessageBox.critical(self, "Error", err)

    def _logout(self) -> None:
        ThemeManager.apply_theme("primary")
        self.logged_out.emit()
        self.close()
