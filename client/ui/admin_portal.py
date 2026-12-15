"""
ZentriqSec.Community Admin Authorization Portal.
Unlocked exclusively when role == 'admin' (zentriqsec.official@gmail.com or stealth recovery admin).
"""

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

from client.config import RESOURCE_CATEGORIES
from client.domain_catalog import PRIMARY_DOMAINS, get_specializations_for_domain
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


class AdminPortalWindow(QMainWindow):
    logged_out = pyqtSignal()

    def __init__(self, api: ApiClient, logo_loader: LogoLoader, bootstrap_data: dict):
        super().__init__()
        self.api = api
        self.email = str(bootstrap_data.get("email") or (bootstrap_data.get("profile") or {}).get("email") or "")
        self.logo_loader = logo_loader
        self.pool = QThreadPool.globalInstance()
        self.data = bootstrap_data
        self.lockdown_active = bool(bootstrap_data.get("lockdown_active", False))
        self.selected_res_path: Path | None = None
        self._refresh_buttons: list[tuple[QPushButton, str]] = []
        self._active_workers: set = set()

        self.palette = ThemeManager.apply_theme("Admin")
        self.setWindowTitle("ZentriqSec.Community — Admin Authorization Portal")
        self.setMinimumSize(1180, 760)

        pix = self.logo_loader.get_pixmap("primary", 64)
        if not pix.isNull():
            from PyQt6.QtGui import QIcon
            self.setWindowIcon(QIcon(pix))

        try:
            self._build_ui()
            self._populate_tables()
        except Exception as exc:
            self._log_admin_exception("AdminPortalWindow.__init__", exc)
            QMessageBox.critical(
                self,
                "Admin Portal Initialization Error",
                f"An error occurred while initializing the Admin Portal:\n{exc}\n\n"
                "Details were logged to ~/.zentriqsec_lms/app.log",
            )

    @staticmethod
    def _log_admin_exception(context: str, exc: Exception) -> None:
        import traceback
        try:
            log_dir = Path.home() / ".zentriqsec_lms"
            log_dir.mkdir(parents=True, exist_ok=True)
            with (log_dir / "app.log").open("a", encoding="utf-8") as fh:
                fh.write(f"\n[{context}] {exc}\n")
                fh.write(traceback.format_exc())
        except Exception:
            pass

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
        sb = QVBoxLayout(sidebar)
        sb.setContentsMargins(16, 20, 16, 16)
        sb.setSpacing(8)

        logo_lbl = QLabel()
        logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pix = self.logo_loader.get_pixmap("primary", 100)
        if not pix.isNull():
            logo_lbl.setPixmap(pix)
        sb.addWidget(logo_lbl)

        brand_lbl = QLabel("ZentriqSec.Community")
        brand_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_lbl.setStyleSheet("font-size: 14px; font-weight: 700; color: #F9FAFB;")
        sb.addWidget(brand_lbl)

        badge = QLabel("ADMIN CONTROL")
        badge.setObjectName("RoleBadge")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sb.addWidget(badge)

        sb.addSpacing(10)

        accent = self.palette.accent
        self.nav_buttons: list[QPushButton] = []
        nav_items = [
            ("Access Requests Queue", "queue"),
            ("Member Directory", "members"),
            ("Resource Library Mgr", "library"),
            ("Audit & Exam Grading", "audit"),
        ]
        for idx, (label, icon_name) in enumerate(nav_items):
            btn = QPushButton(f"  {label}")
            btn.setObjectName("NavBtn")
            btn.setIcon(get_svg_icon(icon_name, accent, 18))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _, i=idx: self._switch_page(i))
            sb.addWidget(btn)
            self.nav_buttons.append(btn)

        sb.addStretch()

        self.lockdown_btn = QPushButton(
            "Disable Lockdown" if self.lockdown_active else "Emergency Lockdown"
        )
        self.lockdown_btn.setObjectName("DangerBtn")
        self.lockdown_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lockdown_btn.clicked.connect(self._toggle_lockdown)
        sb.addWidget(self.lockdown_btn)

        # Bottom Admin Identity Card
        id_card = QFrame()
        id_card.setObjectName("IdentityCard")
        id_layout = QVBoxLayout(id_card)
        id_layout.setContentsMargins(12, 12, 12, 12)
        id_layout.setSpacing(8)

        id_row = QHBoxLayout()
        avatar = QLabel("AD")
        avatar.setObjectName("AvatarBadge")
        avatar.setFixedSize(36, 36)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        id_row.addWidget(avatar)

        id_text = QVBoxLayout()
        id_text.setSpacing(2)
        name_lbl = QLabel("Administrator")
        name_lbl.setStyleSheet("font-weight: 600; color: #F9FAFB; font-size: 12px;")
        email_lbl = QLabel(self.email or "admin@zentriqsec")
        email_lbl.setStyleSheet("color: #9CA3AF; font-size: 10px;")
        id_text.addWidget(name_lbl)
        id_text.addWidget(email_lbl)
        id_row.addLayout(id_text, 1)
        id_layout.addLayout(id_row)

        logout_btn = QPushButton("  Sign Out")
        logout_btn.setObjectName("SecondaryBtn")
        logout_btn.setIcon(get_svg_icon("logout", "#E5E7EB", 15))
        logout_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        logout_btn.clicked.connect(self._logout)
        id_layout.addWidget(logout_btn)

        sb.addWidget(id_card)
        root.addWidget(sidebar)

        # Main Area
        main_area = QVBoxLayout()
        main_area.setContentsMargins(0, 0, 0, 0)
        main_area.setSpacing(14)

        top_card = QFrame()
        top_card.setObjectName("TopBar")
        top_bar = QHBoxLayout(top_card)
        top_bar.setContentsMargins(20, 14, 20, 14)
        top_bar.setSpacing(12)

        self.section_title = QLabel("Administrator Command Center")
        self.section_title.setObjectName("Heading")
        top_bar.addWidget(self.section_title, 1)
        self.progress = QProgressBar()
        self.progress.setFixedWidth(140)
        self.progress.setRange(0, 0)
        self.progress.hide()
        self.conn_ctrl = ConnectionStatusController(self.api, self._refresh_all)
        top_refresh_btn = QPushButton("  Refresh")
        top_refresh_btn.setObjectName("SecondaryBtn")
        top_refresh_btn.setIcon(get_svg_icon("refresh", "#E5E7EB", 15))
        top_refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        top_refresh_btn.clicked.connect(self._refresh_all)
        top_bar.addWidget(self.conn_ctrl.pill)
        top_bar.addWidget(self.progress)
        top_bar.addWidget(top_refresh_btn)
        main_area.addWidget(top_card)
        main_area.addWidget(self.conn_ctrl.banner)

        self.diag_banner = QLabel()
        self.diag_banner.setWordWrap(True)
        self.diag_banner.setStyleSheet(
            "background-color: rgba(239, 68, 68, 0.16); color: #FCA5A5; "
            "border: 1px solid rgba(239, 68, 68, 0.45); border-radius: 12px; padding: 10px 14px;"
        )
        self.diag_banner.hide()
        main_area.addWidget(self.diag_banner)

        # 4 KPI Metric Cards
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        c1, self.kpi_members = self._make_kpi_card("Active Directory Members", "—")
        c2, self.kpi_pending = self._make_kpi_card("Pending Access Requests", "—")
        c3, self.kpi_submissions = self._make_kpi_card("Submissions Awaiting Review", "—")
        c4, self.kpi_posture = self._make_kpi_card(
            "Portal Security Posture",
            "Lockdown Active" if self.lockdown_active else "Operational",
        )
        for c in (c1, c2, c3, c4):
            kpi_row.addWidget(c, 1)
        main_area.addLayout(kpi_row)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_requests_page())
        self.stack.addWidget(self._build_members_page())
        self.stack.addWidget(self._build_resources_page())
        self.stack.addWidget(self._build_audit_page())
        main_area.addWidget(self.stack, 1)

        root.addLayout(main_area, 1)
        self._switch_page(0)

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

    def _switch_page(self, idx: int) -> None:
        self.stack.setCurrentIndex(idx)
        for i, btn in enumerate(self.nav_buttons):
            btn.setProperty("active", "true" if i == idx else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _make_refresh_btn(self, label: str) -> QPushButton:
        btn = QPushButton(label)
        btn.setObjectName("SecondaryBtn")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(self.refresh_overview)
        self._refresh_buttons.append((btn, label))
        return btn

    def _build_requests_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        hdr = QHBoxLayout()
        hdr.addStretch()
        hdr.addWidget(self._make_refresh_btn("↻ Refresh Requests"))
        layout.addLayout(hdr)
        self.req_table = QTableWidget(0, 9)
        self.req_table.setAlternatingRowColors(True)
        self.req_table.setHorizontalHeaderLabels([
            "Timestamp", "Email", "Full Name", "Track", "Specialization",
            "Status", "Decision Date", "Reviewed By", "Actions",
        ])
        self.req_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.req_table, 1)

        ctrl = QHBoxLayout()
        self.req_override_domain = QComboBox()
        self.req_override_domain.addItems(["(Keep Requested)"] + PRIMARY_DOMAINS)
        ctrl.addWidget(QLabel("Override Domain:"))
        ctrl.addWidget(self.req_override_domain)

        approve_btn = QPushButton("Approve Selected")
        approve_btn.clicked.connect(lambda: self._decide_request("Approved"))
        reject_btn = QPushButton("Reject Selected")
        reject_btn.setObjectName("DangerBtn")
        reject_btn.clicked.connect(lambda: self._decide_request("Rejected"))
        ctrl.addWidget(approve_btn)
        ctrl.addWidget(reject_btn)
        layout.addLayout(ctrl)
        return page

    def _build_members_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        search_row = QHBoxLayout()
        self.mem_search = QLineEdit()
        self.mem_search.setPlaceholderText("Search members by email or name...")
        self.mem_search.textChanged.connect(self._populate_members_table)
        search_row.addWidget(self.mem_search, 1)
        search_row.addWidget(self._make_refresh_btn("↻ Refresh Directory"))
        layout.addLayout(search_row)

        self.mem_table = QTableWidget(0, 11)
        self.mem_table.setAlternatingRowColors(True)
        self.mem_table.setHorizontalHeaderLabels([
            "Member_Email", "Full_Name", "Domain", "Specific_Domain", "Joining_Date", "Status",
            "Approved_By", "Twitter_Link", "Instagram_Link", "GitHub_Link", "LinkedIn_Link",
        ])
        self.mem_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.mem_table, 1)

        ctrl = QHBoxLayout()
        self.mem_domain_combo = QComboBox()
        self.mem_domain_combo.addItems(PRIMARY_DOMAINS)
        self.mem_domain_combo.currentTextChanged.connect(self._on_mem_domain_changed)
        self.mem_spec_combo = QComboBox()
        self.mem_spec_combo.setEditable(True)
        if self.mem_spec_combo.lineEdit() is not None:
            self.mem_spec_combo.lineEdit().setPlaceholderText(
                "Select or type your exact specialization (e.g. Web Penetration Testing)..."
            )
        self._on_mem_domain_changed(self.mem_domain_combo.currentText())
        self.mem_status_combo = QComboBox()
        self.mem_status_combo.addItems(["Active", "Suspended", "Revoked"])
        update_btn = QPushButton("Update Selected Member")
        update_btn.clicked.connect(self._update_member)
        add_btn = QPushButton("Add Member Directly")
        add_btn.setObjectName("SecondaryBtn")
        add_btn.clicked.connect(self._add_member_directly)

        ctrl.addWidget(self.mem_domain_combo)
        ctrl.addWidget(self.mem_spec_combo)
        ctrl.addWidget(self.mem_status_combo)
        ctrl.addWidget(update_btn)
        ctrl.addWidget(add_btn)
        layout.addLayout(ctrl)
        return page

    def _on_mem_domain_changed(self, domain: str) -> None:
        self.mem_spec_combo.blockSignals(True)
        self.mem_spec_combo.clear()
        self.mem_spec_combo.addItems(get_specializations_for_domain(domain))
        self.mem_spec_combo.setCurrentIndex(0)
        self.mem_spec_combo.blockSignals(False)

    def _build_resources_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        hdr = QHBoxLayout()
        hdr.addStretch()
        hdr.addWidget(self._make_refresh_btn("↻ Refresh Library"))
        layout.addLayout(hdr)

        form = QFrame()
        form.setObjectName("Card")
        fl = QVBoxLayout(form)
        row1 = QHBoxLayout()
        self.res_title = QLineEdit()
        self.res_title.setPlaceholderText("Resource Title")
        self.res_track = QComboBox()
        self.res_track.addItems(["General"] + PRIMARY_DOMAINS)
        self.res_spec = QLineEdit()
        self.res_spec.setPlaceholderText("Specialization")
        self.res_cat = QComboBox()
        self.res_cat.addItems(RESOURCE_CATEGORIES)
        row1.addWidget(self.res_title, 2)
        row1.addWidget(self.res_track, 1)
        row1.addWidget(self.res_spec, 1)
        row1.addWidget(self.res_cat, 1)
        fl.addLayout(row1)

        row2 = QHBoxLayout()
        pick_btn = QPushButton("Select Resource File")
        pick_btn.setObjectName("SecondaryBtn")
        pick_btn.clicked.connect(self._pick_resource_file)
        self.res_file_lbl = QLabel("No file selected")
        add_btn = QPushButton("Upload & Add Resource")
        add_btn.clicked.connect(self._add_resource)
        row2.addWidget(pick_btn)
        row2.addWidget(self.res_file_lbl, 1)
        row2.addWidget(add_btn)
        fl.addLayout(row2)
        layout.addWidget(form)

        self.admin_res_table = QTableWidget(0, 6)
        self.admin_res_table.setAlternatingRowColors(True)
        self.admin_res_table.setHorizontalHeaderLabels(["ID", "Track", "Specialization", "Category", "Title", "SHA-256"])
        self.admin_res_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.admin_res_table, 1)

        del_btn = QPushButton("Remove Selected Resource")
        del_btn.setObjectName("DangerBtn")
        del_btn.clicked.connect(self._delete_resource)
        layout.addWidget(del_btn)
        return page

    def _build_audit_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        hdr = QHBoxLayout()
        hdr.addStretch()
        hdr.addWidget(self._make_refresh_btn("↻ Refresh Grades & Members"))
        layout.addLayout(hdr)

        self.audit_sub_table = QTableWidget(0, 6)
        self.audit_sub_table.setAlternatingRowColors(True)
        self.audit_sub_table.setHorizontalHeaderLabels(["Timestamp", "Sender", "Track", "Type", "File Name", "SHA-256"])
        self.audit_sub_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.audit_sub_table, 1)

        dl_btn = QPushButton("  Download & Verify SHA-256")
        dl_btn.setIcon(get_svg_icon("download", "#FFFFFF", 16))
        dl_btn.clicked.connect(self._download_submission)
        layout.addWidget(dl_btn)

        grade_card = QFrame()
        grade_card.setObjectName("Card")
        gl = QHBoxLayout(grade_card)
        self.grade_member_combo = QComboBox()
        self.grade_member_combo.currentIndexChanged.connect(self._on_grade_member_selected)
        self.grade_email = QLineEdit()
        self.grade_email.setPlaceholderText("Member Email")
        self.grade_track = QComboBox()
        self.grade_track.addItems(PRIMARY_DOMAINS)
        self.grade_name = QLineEdit()
        self.grade_name.setPlaceholderText("Assessment / Exam Name")
        self.grade_score = QLineEdit()
        self.grade_score.setPlaceholderText("Score / Marks (e.g. 92%)")
        self.grade_status = QComboBox()
        self.grade_status.addItems(["Passed", "Failed", "Merit", "Needs Retake"])
        self.grade_remarks = QLineEdit()
        self.grade_remarks.setPlaceholderText("Admin Remarks")
        grade_btn = QPushButton("Save & Publish Grade")
        grade_btn.clicked.connect(self._add_exam_result)

        gl.addWidget(self.grade_member_combo)
        gl.addWidget(self.grade_email)
        gl.addWidget(self.grade_track)
        gl.addWidget(self.grade_name)
        gl.addWidget(self.grade_score)
        gl.addWidget(self.grade_status)
        gl.addWidget(self.grade_remarks)
        gl.addWidget(grade_btn)
        layout.addWidget(grade_card)
        return page

    def _on_grade_member_selected(self, idx: int) -> None:
        if idx < 0:
            return
        data = self.grade_member_combo.itemData(idx)
        if isinstance(data, dict):
            self.grade_email.setText(str(data.get("Member_Email", "") or ""))
            dom = str(data.get("Domain", "") or "")
            for i in range(self.grade_track.count()):
                if dom and dom in self.grade_track.itemText(i):
                    self.grade_track.setCurrentIndex(i)
                    break

    @staticmethod
    def _safe_clear_table(table: QTableWidget) -> None:
        table.blockSignals(True)
        table.setSortingEnabled(False)
        for r in range(table.rowCount()):
            for c in range(table.columnCount()):
                w = table.cellWidget(r, c)
                if w is not None:
                    table.removeCellWidget(r, c)
                    w.deleteLater()
        table.clearContents()

    def _populate_tables(self) -> None:
        def _g(d: dict, *keys: str) -> str:
            lower_map = {str(k).lower(): v for k, v in d.items()}
            for k in keys:
                if k in d and d[k] is not None:
                    return str(d[k])
                if k.lower() in lower_map and lower_map[k.lower()] is not None:
                    return str(lower_map[k.lower()])
            return ""

        reqs = list(self.data.get("requests") or self.data.get("access_requests") or [])
        reqs.sort(key=lambda x: 0 if _g(x, "Approval_Status", "approval_status", "Status").strip().lower() == "pending" else 1)
        self._safe_clear_table(self.req_table)
        self.req_table.setRowCount(len(reqs))
        pending_count = 0
        for r, item in enumerate(reqs):
            status_val = _g(item, "Approval_Status", "approval_status", "Status") or "Pending"
            if status_val.strip().lower() == "pending":
                pending_count += 1
            self.req_table.setItem(r, 0, QTableWidgetItem(_g(item, "Request_Timestamp", "request_timestamp", "Timestamp")))
            self.req_table.setItem(r, 1, QTableWidgetItem(_g(item, "Applicant_Email", "applicant_email", "Email")))
            self.req_table.setItem(r, 2, QTableWidgetItem(_g(item, "Full_Name", "full_name", "Name")))
            self.req_table.setItem(r, 3, QTableWidgetItem(_g(item, "Requested_Track", "requested_track", "Domain")))
            self.req_table.setItem(r, 4, QTableWidgetItem(_g(item, "Requested_Specialization", "requested_specialization", "Specialization")))
            self.req_table.setItem(r, 5, QTableWidgetItem(status_val))
            self.req_table.setItem(r, 6, QTableWidgetItem(_g(item, "Decision_Date", "Reviewed_At", "reviewed_at")))
            self.req_table.setItem(r, 7, QTableWidgetItem(_g(item, "Reviewed_By", "reviewed_by")))
            if status_val.strip().lower() == "pending":
                act_w = QWidget()
                act_l = QHBoxLayout(act_w)
                act_l.setContentsMargins(4, 2, 4, 2)
                act_l.setSpacing(6)
                ap_btn = QPushButton("Approve")
                ap_btn.setStyleSheet("padding: 4px 10px; font-size: 11px;")
                ap_btn.clicked.connect(lambda _, e=_g(item, "Applicant_Email", "applicant_email", "Email"): self._decide_request_for(e, "Approved"))
                rj_btn = QPushButton("Reject")
                rj_btn.setObjectName("DangerBtn")
                rj_btn.setStyleSheet("padding: 4px 10px; font-size: 11px;")
                rj_btn.clicked.connect(lambda _, e=_g(item, "Applicant_Email", "applicant_email", "Email"): self._decide_request_for(e, "Rejected"))
                act_l.addWidget(ap_btn)
                act_l.addWidget(rj_btn)
                self.req_table.setCellWidget(r, 8, act_w)
            else:
                self.req_table.setCellWidget(r, 8, None)
                self.req_table.setItem(r, 8, QTableWidgetItem("—"))

        if hasattr(self, "kpi_pending"):
            self.kpi_pending.setText(str(pending_count))
        if hasattr(self, "kpi_members"):
            self.kpi_members.setText(str(len(self.data.get("members") or [])))
        if hasattr(self, "grade_member_combo"):
            self.grade_member_combo.blockSignals(True)
            self.grade_member_combo.clear()
            for m in (self.data.get("members") or []):
                em = str(m.get("Member_Email", "") or "")
                fn = str(m.get("Full_Name", "") or "")
                self.grade_member_combo.addItem(f"{em} — {fn}", m)
            self.grade_member_combo.blockSignals(False)
            if self.grade_member_combo.count() > 0:
                self._on_grade_member_selected(0)
        if hasattr(self, "kpi_submissions"):
            self.kpi_submissions.setText(str(len(self.data.get("submissions") or [])))

        self._populate_members_table()

        resources = self.data.get("resources", [])
        self.admin_res_table.setRowCount(len(resources))
        for r, res in enumerate(resources):
            self.admin_res_table.setItem(r, 0, QTableWidgetItem(str(res.get("Resource_ID", ""))))
            self.admin_res_table.setItem(r, 1, QTableWidgetItem(str(res.get("Track", ""))))
            self.admin_res_table.setItem(r, 2, QTableWidgetItem(str(res.get("Specialization", ""))))
            self.admin_res_table.setItem(r, 3, QTableWidgetItem(str(res.get("Category", ""))))
            self.admin_res_table.setItem(r, 4, QTableWidgetItem(str(res.get("Title", ""))))
            self.admin_res_table.setItem(r, 5, QTableWidgetItem(str(res.get("SHA256_Hash", ""))[:16] + "..."))

        subs = self.data.get("submissions", [])
        self.audit_sub_table.setRowCount(len(subs))
        for r, s in enumerate(subs):
            self.audit_sub_table.setItem(r, 0, QTableWidgetItem(str(s.get("Timestamp", ""))))
            self.audit_sub_table.setItem(r, 1, QTableWidgetItem(str(s.get("Sender_Email", ""))))
            self.audit_sub_table.setItem(r, 2, QTableWidgetItem(str(s.get("Track", ""))))
            self.audit_sub_table.setItem(r, 3, QTableWidgetItem(str(s.get("Submission_Type", ""))))
            self.audit_sub_table.setItem(r, 4, QTableWidgetItem(str(s.get("File_Name", ""))))
            self.audit_sub_table.setItem(r, 5, QTableWidgetItem(str(s.get("SHA256_Hash", ""))[:16] + "..."))

    def _populate_members_table(self) -> None:
        q = self.mem_search.text().lower().strip()
        members = [
            m for m in self.data.get("members", [])
            if not q or q in str(m.get("Member_Email", "")).lower() or q in str(m.get("Full_Name", "")).lower()
        ]
        self.mem_table.setRowCount(len(members))
        for r, m in enumerate(members):
            self.mem_table.setItem(r, 0, QTableWidgetItem(str(m.get("Member_Email", ""))))
            self.mem_table.setItem(r, 1, QTableWidgetItem(str(m.get("Full_Name", ""))))
            self.mem_table.setItem(r, 2, QTableWidgetItem(str(m.get("Domain", ""))))
            self.mem_table.setItem(r, 3, QTableWidgetItem(str(m.get("Specific_Domain", ""))))
            self.mem_table.setItem(r, 4, QTableWidgetItem(str(m.get("Joining_Date", ""))))
            self.mem_table.setItem(r, 5, QTableWidgetItem(str(m.get("Status", ""))))
            self.mem_table.setItem(r, 6, QTableWidgetItem(str(m.get("Approved_By", ""))))
            self.mem_table.setItem(r, 7, QTableWidgetItem(str(m.get("Twitter_Link", ""))))
            self.mem_table.setItem(r, 8, QTableWidgetItem(str(m.get("Instagram_Link", ""))))
            self.mem_table.setItem(r, 9, QTableWidgetItem(str(m.get("GitHub_Link", ""))))
            self.mem_table.setItem(r, 10, QTableWidgetItem(str(m.get("LinkedIn_Link", ""))))

    def _run_admin_action(self, action: str, payload: dict, on_success=None) -> None:
        self.progress.show()
        worker = ApiWorker(self.api.call, action, payload, timeout=120)
        self._active_workers.add(worker)
        worker.signals.result.connect(on_success or (lambda res: self._on_action_done(res)))
        worker.signals.error.connect(self._on_error)
        worker.signals.finished.connect(self.progress.hide)
        worker.signals.finished.connect(lambda w=worker: self._active_workers.discard(w))
        self.pool.start(worker)

    def _on_action_done(self, res: dict) -> None:
        QMessageBox.information(self, "Success", res.get("message", "Action completed."))
        self._refresh_all()

    def refresh_overview(self) -> None:
        for btn, _ in getattr(self, "_refresh_buttons", []):
            btn.setEnabled(False)
            btn.setText("Syncing...")
        self._run_admin_action("admin_get_overview", {}, self._apply_overview_data)

    def _refresh_all(self) -> None:
        self.refresh_overview()

    def _apply_overview_data(self, data: dict) -> None:
        for btn, label in getattr(self, "_refresh_buttons", []):
            btn.setEnabled(True)
            btn.setText(label)

        try:
            log_dir = Path.home() / ".zentriqsec_lms"
            log_dir.mkdir(parents=True, exist_ok=True)
            with (log_dir / "app.log").open("a", encoding="utf-8") as fh:
                fh.write(
                    f"\n[admin_get_overview] status={data.get('status')} keys={list(data.keys())} "
                    f"members={len(data.get('members') or [])} "
                    f"requests={len(data.get('requests') or [])} "
                    f"submissions={len(data.get('submissions') or [])} "
                    f"resources={len(data.get('resources') or [])} "
                    f"results={len(data.get('results') or [])}\n"
                )
        except Exception:
            pass

        if data.get("status") != "ok":
            if hasattr(self, "diag_banner"):
                self.diag_banner.setText(str(data.get("message") or "Failed to load admin overview."))
                self.diag_banner.show()
            return

        if hasattr(self, "diag_banner"):
            self.diag_banner.hide()

        QTimer.singleShot(0, lambda d=data: self._render_overview_tables(d))

    def _render_overview_tables(self, data: dict) -> None:
        self.data = data
        self._populate_tables()
        for tbl in (self.req_table, self.mem_table, self.admin_res_table, self.audit_sub_table):
            tbl.blockSignals(False)
            tbl.viewport().update()

    def _update_req_batch_counts(self) -> None:
        n = len(get_checked_rows(self.req_table))
        if hasattr(self, "batch_approve_btn"):
            self.batch_approve_btn.setText(f"✓ Approve Selected ({n})")
        if hasattr(self, "batch_reject_btn"):
            self.batch_reject_btn.setText(f"✕ Reject Selected ({n})")

    def _batch_decide_requests(self, decision: str) -> None:
        rows = get_checked_rows(self.req_table)
        if not rows:
            QMessageBox.information(self, "No Selection", "Check one or more requests first.")
            return
        for r in rows:
            item = self.req_table.item(r, 2)
            if item is not None:
                self._decide_request_for(item.text(), decision)

    def _decide_request_for(self, email: str, decision: str) -> None:
        if not email:
            return
        override = self.req_override_domain.currentText()
        payload = {"applicant_email": email, "decision": decision}
        if override != "(Keep Requested)":
            payload["domain"] = override
        if decision == "Approved":
            self._run_admin_action("admin_decide_request", payload, self._on_member_provisioned)
        else:
            self._run_admin_action("admin_decide_request", payload)

    def _decide_request(self, decision: str) -> None:
        row = self.req_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "No Selection", "Select a pending request first.")
            return
        email = self.req_table.item(row, 1).text()
        override = self.req_override_domain.currentText()
        payload = {"applicant_email": email, "decision": decision}
        if override != "(Keep Requested)":
            payload["domain"] = override
        if decision == "Approved":
            self._run_admin_action("admin_decide_request", payload, self._on_member_provisioned)
        else:
            self._run_admin_action("admin_decide_request", payload)

    def _on_member_provisioned(self, res: dict) -> None:
        if isinstance(res, dict) and ("requests" in res or "members" in res):
            self._apply_overview_data(res)
        else:
            self.refresh_overview()
        QMessageBox.information(
            self,
            "Cross-Directory Sync Complete",
            res.get(
                "message",
                "Member provisioned and synced across Member Directory, Access Requests, Exam Results, and Submissions Log (Resource Library excluded).",
            ),
        )

    def _update_member(self) -> None:
        row = self.mem_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "No Selection", "Select a member row first.")
            return
        email = self.mem_table.item(row, 0).text()
        payload = {
            "member_email": email,
            "domain": self.mem_domain_combo.currentText(),
            "specific_domain": self.mem_spec_combo.currentText().strip(),
            "status": self.mem_status_combo.currentText(),
        }
        self._run_admin_action("admin_update_member", payload)

    def _add_member_directly(self) -> None:
        from PyQt6.QtWidgets import QInputDialog
        email, ok1 = QInputDialog.getText(self, "Add Member Directly", "Member Gmail:")
        if not ok1 or not email.strip():
            return
        name, ok2 = QInputDialog.getText(self, "Add Member Directly", "Full Name:")
        if not ok2 or not name.strip():
            return
        self._run_admin_action(
            "admin_add_member",
            {
                "member_email": email.strip().lower(),
                "full_name": name.strip(),
                "domain": self.mem_domain_combo.currentText(),
                "specific_domain": self.mem_spec_combo.currentText().strip() or "General",
                "status": self.mem_status_combo.currentText(),
            },
            self._on_member_provisioned,
        )

    def _pick_resource_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select Resource File")
        if path:
            self.selected_res_path = Path(path)
            self.res_file_lbl.setText(self.selected_res_path.name)

    def _add_resource(self) -> None:
        if not self.selected_res_path or not self.res_title.text().strip():
            QMessageBox.warning(self, "Required", "Enter a title and select a file.")
            return
        try:
            pkg = prepare_upload_package(self.selected_res_path)
        except Exception as exc:
            QMessageBox.warning(self, "Package Error", str(exc))
            return
        self._run_admin_action(
            "admin_add_resource",
            {
                "title": self.res_title.text().strip(),
                "track": self.res_track.currentText(),
                "specialization": self.res_spec.text().strip() or "General",
                "category": self.res_cat.currentText(),
                "file_name": pkg["file_name"],
                "file_base64": pkg["file_base64"],
                "sha256_hash": pkg["sha256_hash"],
            },
        )

    def _delete_resource(self) -> None:
        row = self.admin_res_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "No Selection", "Select a resource row first.")
            return
        res_id = self.admin_res_table.item(row, 0).text()
        self._run_admin_action("admin_delete_resource", {"resource_id": res_id})

    def _download_submission(self) -> None:
        row = self.audit_sub_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "No Selection", "Select a submission row first.")
            return
        sub = self.data.get("submissions", [])[row]
        drive_link = str(sub.get("Drive_Link", ""))
        expected_sha = str(sub.get("SHA256_Hash", ""))
        self._run_admin_action(
            "admin_download_submission",
            {"drive_link": drive_link, "expected_sha256": expected_sha},
            lambda data: self._save_submission(data, expected_sha),
        )

    def _save_submission(self, data: dict, expected_sha: str) -> None:
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Verified Submission", data.get("file_name", "submission.bin"))
        if not save_path:
            return
        try:
            dest = verify_and_save_download(data["file_base64"], expected_sha or data.get("sha256_hash", ""), save_path)
            QMessageBox.information(self, "Verified & Saved", f"SHA-256 verified.\nSaved to: {dest}")
        except Exception as exc:
            QMessageBox.critical(self, "Integrity Error", str(exc))

    def _add_exam_result(self) -> None:
        email = self.grade_email.text().strip()
        name = self.grade_name.text().strip()
        score = self.grade_score.text().strip()
        if not email or not name or not score:
            QMessageBox.warning(self, "Required", "Member email, assessment name, and score are required.")
            return
        self._run_admin_action(
            "admin_add_exam_result",
            {
                "member_email": email,
                "track": self.grade_track.currentText(),
                "specialization": "",
                "assessment_name": name,
                "score": score,
                "status": self.grade_status.currentText(),
                "admin_remarks": self.grade_remarks.text().strip(),
            },
        )

    def _toggle_lockdown(self) -> None:
        target = not self.lockdown_active
        self._run_admin_action("admin_toggle_lockdown", {"enable": target}, self._on_lockdown_toggled)

    def _on_lockdown_toggled(self, res: dict) -> None:
        self.lockdown_active = bool(res.get("lockdown_active", False))
        self.lockdown_btn.setText("Disable Lockdown" if self.lockdown_active else "Emergency Lockdown")
        if hasattr(self, "kpi_posture"):
            self.kpi_posture.setText("Lockdown Active" if self.lockdown_active else "Operational")
        QMessageBox.information(self, "Lockdown Status", res.get("message", "Updated."))

    def _on_error(self, err: str) -> None:
        QMessageBox.critical(self, "Admin Error", err)

    def _logout(self) -> None:
        ThemeManager.apply_theme("primary")
        self.logged_out.emit()
        self.close()
