"""
ZentriqSec.Community Operations & Learning Portal — Desktop Entrypoint.
Supports Kali Linux (X11/Wayland) and Windows 10/11 with High-DPI scaling.
"""

import sys

from PyQt6.QtCore import Qt, QThreadPool
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QApplication, QMessageBox

from client.auth.oauth_loopback import authenticate_with_google, clear_tokens
from client.network.api_client import ApiClient
from client.security.integrity import verify_runtime_integrity
from client.security.zero_trust import start_watchdog, verify_zero_trust
from client.ui.admin_portal import AdminPortalWindow
from client.ui.login_window import LoginWindow
from client.ui.member_dashboard import MemberDashboardWindow
from client.ui.onboarding_dialog import CompleteDomainDialog, OnboardingRequestDialog
from client.ui.role_selector_dialog import RoleSelectorDialog
from client.ui.splash_screen import SplashScreen
from client.ui.theme_manager import ThemeManager
from client.ui.workers import ApiWorker
from client.utils.logo_loader import LogoLoader


def _is_config_ready(config) -> bool:
    url = getattr(config, "APPS_SCRIPT_WEB_APP_URL", "")
    cid = getattr(config, "GOOGLE_CLIENT_ID", "")
    return bool(url and cid and "YOUR_" not in url and "YOUR_" not in cid)


class PortalController:
    def __init__(self, config):
        self.config = config
        self.logo_loader = LogoLoader()
        self.pool = QThreadPool.globalInstance()
        self.api = ApiClient(
            web_app_url=config.APPS_SCRIPT_WEB_APP_URL,
            client_id=config.GOOGLE_CLIENT_ID,
            client_secret=getattr(config, "GOOGLE_CLIENT_SECRET", ""),
        )
        ThemeManager.apply_theme("primary")
        self.login_win = LoginWindow(self.logo_loader)
        self.login_win.sign_in_requested.connect(self.start_oauth)
        self.splash = SplashScreen(
            self.api,
            self.logo_loader,
            config.GOOGLE_CLIENT_ID,
            getattr(config, "GOOGLE_CLIENT_SECRET", ""),
        )
        self.splash.preload_done.connect(self._on_preload_done)
        self.active_win = None

    def show(self) -> None:
        self.splash.start_preload()

    def _on_preload_done(self, result: dict) -> None:
        bootstrap = result.get("bootstrap")
        if bootstrap:
            self._on_bootstrap(bootstrap)
            return
        if not result.get("online", True):
            self.login_win.set_status("Offline / Server Unreachable — Retry Connection", enable_button=True)
        self.login_win.show()

    def start_oauth(self) -> None:
        s = self.config.get_settings()
        self.api.web_app_url = s["APPS_SCRIPT_WEB_APP_URL"]
        self.api.client_id = s["GOOGLE_CLIENT_ID"]
        self.api.client_secret = s["GOOGLE_CLIENT_SECRET"]
        worker = ApiWorker(
            authenticate_with_google,
            s["GOOGLE_CLIENT_ID"],
            s["GOOGLE_CLIENT_SECRET"],
        )
        worker.signals.result.connect(self._on_oauth_success)
        worker.signals.error.connect(self._on_auth_error)
        self.pool.start(worker)

    def _on_oauth_success(self, tokens: dict) -> None:
        self.api.set_tokens(
            id_token=str(tokens["id_token"]),
            refresh_token=str(tokens.get("refresh_token", "")),
            expires_at=float(tokens.get("expires_at", 0.0)),
        )
        self.login_win.set_status("Verifying Zero-Trust session with backend...", enable_button=False)
        worker = ApiWorker(self.api.call, "auth_bootstrap")
        worker.signals.result.connect(self._on_bootstrap)
        worker.signals.error.connect(self._on_auth_error)
        self.pool.start(worker)

    def _on_bootstrap(self, data: dict) -> None:
        status = str(data.get("status", "")).lower().strip()

        if status == "error":
            self._on_auth_error(str(data.get("message", "Authentication error")))
            return

        if status == "lockdown":
            QMessageBox.warning(
                self.login_win,
                "System Lockdown",
                str(data.get("message", "System is in administrative lockdown.")),
            )
            self.login_win.reset_view()
            return

        if status == "suspended":
            QMessageBox.critical(
                self.login_win,
                "Account Suspended",
                str(data.get("message", "Account suspended.")),
            )
            self.login_win.reset_view()
            return

        mode = str(data.get("mode", "")).lower().strip()
        status = str(data.get("status", "")).lower().strip()
        role = str(data.get("role", "")).lower().strip()
        is_admin = bool(data.get("is_admin", False))

        if mode == "admin" or status == "admin" or role == "admin" or is_admin:
            self.login_win.hide()
            self.active_win = AdminPortalWindow(self.api, self.logo_loader, data)
            self.active_win.logged_out.connect(self._on_logout)
            self.active_win.show()
            return

        if mode == "member" or status == "approved" or role == "member":
            profile = data.get("profile") or data.get("member") or {}
            if data.get("needs_domain_setup"):
                dlg = CompleteDomainDialog(self.api, self.logo_loader, profile.get("email", ""))
                if dlg.exec():
                    profile["domain"] = dlg.selected_domain
                    profile["specific_domain"] = dlg.selected_spec
                else:
                    self._on_logout()
                    return
            self.login_win.hide()
            self.active_win = MemberDashboardWindow(self.api, self.logo_loader, profile)
            self.active_win.logged_out.connect(self._on_logout)
            self.active_win.show()
            return

        if status == "pending":
            profile = data.get("profile") or data.get("request") or {}
            email = str(profile.get("email") or profile.get("Applicant_Email") or data.get("email", ""))
            dlg = OnboardingRequestDialog(
                self.api,
                self.logo_loader,
                email=email,
                pending=True,
            )
            dlg.exec()
            if dlg.approved_profile:
                self.login_win.hide()
                self.active_win = MemberDashboardWindow(self.api, self.logo_loader, dlg.approved_profile)
                self.active_win.logged_out.connect(self._on_logout)
                self.active_win.show()
                return
            self.login_win.reset_view()
            return

        if status == "rejected":
            QMessageBox.warning(
                self.login_win,
                "Application Rejected",
                str(data.get("message", "Your previous access request was rejected. You may submit a new request.")),
            )
            profile = data.get("profile") or data.get("request") or {}
            email = str(profile.get("email") or profile.get("Applicant_Email") or data.get("email", ""))
            dlg = OnboardingRequestDialog(self.api, self.logo_loader, email=email, pending=False)
            dlg.exec()
            if dlg.approved_profile:
                self.login_win.hide()
                self.active_win = MemberDashboardWindow(self.api, self.logo_loader, dlg.approved_profile)
                self.active_win.logged_out.connect(self._on_logout)
                self.active_win.show()
                return
            self.login_win.reset_view()
            return

        if status == "unregistered" or mode == "guest" or role == "unregistered":
            profile = data.get("profile") or {}
            email = str(profile.get("email") or data.get("email", ""))
            dlg = OnboardingRequestDialog(
                self.api,
                self.logo_loader,
                email=email,
                pending=bool(data.get("pending_request", False)),
            )
            dlg.exec()
            if dlg.approved_profile:
                self.login_win.hide()
                self.active_win = MemberDashboardWindow(self.api, self.logo_loader, dlg.approved_profile)
                self.active_win.logged_out.connect(self._on_logout)
                self.active_win.show()
                return
            self.login_win.reset_view()
            return

        if role == "blocked":
            QMessageBox.critical(
                self.login_win,
                "Access Blocked",
                f"Your account status is: {data.get('account_status', 'Blocked')}.\nContact an administrator.",
            )
            self.login_win.reset_view()
            return

        if role == "unregistered":
            dlg = OnboardingRequestDialog(
                self.api,
                self.logo_loader,
                email=data.get("email", ""),
                pending=bool(data.get("pending_request", False)),
            )
            dlg.exec()
            if dlg.approved_profile:
                self.login_win.hide()
                self.active_win = MemberDashboardWindow(self.api, self.logo_loader, dlg.approved_profile)
                self.active_win.logged_out.connect(self._on_logout)
                self.active_win.show()
                return
            self.login_win.reset_view()
            return

        self._on_auth_error(f"Unexpected auth response ({status}): {data}")

    def _on_auth_error(self, err: str) -> None:
        self.login_win.set_status(f"Auth Error: {err}", enable_button=True)
        QMessageBox.critical(self.login_win, "Authentication Error", err)

    def _on_logout(self) -> None:
        self.api.clear_session()
        clear_tokens()
        self.active_win = None
        self.login_win.reset_view()
        self.login_win.show()


def main() -> int:
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ZentriqSec.Community.LMS.v1")
        except Exception:
            pass

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("ZentriqSec.Community Portal")

    from pathlib import Path
    from PyQt6.QtGui import QIcon
    _root = Path(__file__).resolve().parents[1]
    _icon_path = _root / "logos" / ("app_icon.ico" if sys.platform == "win32" else "app_icon.png")
    if not _icon_path.exists():
        _icon_path = _root / "logos" / "app_icon.png"
    if _icon_path.exists():
        app.setWindowIcon(QIcon(str(_icon_path)))

    try:
        verify_runtime_integrity()
        verify_zero_trust()
        start_watchdog()

        # Pre-warm Google Apps Script backend (up to 3 attempts with backoff)
        import time
        from client import config as _cfg
        _prewarm_api = ApiClient(_cfg.APPS_SCRIPT_WEB_APP_URL, _cfg.GOOGLE_CLIENT_ID, _cfg.GOOGLE_CLIENT_SECRET)
        for _attempt in range(3):
            try:
                _prewarm_api.ping(timeout=8)
                break
            except Exception:
                if _attempt < 2:
                    time.sleep(1.5 * (_attempt + 1))
    except RuntimeError as exc:
        ThemeManager.apply_theme("primary")
        QMessageBox.critical(None, "Security Integrity Violation", str(exc))
        return 1

    from client import config
    controller = PortalController(config)
    controller.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
