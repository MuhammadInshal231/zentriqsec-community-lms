"""
Branded Frameless Splash Screen & Async LMS Preloader for ZentriqSec.Community.
"""

from PyQt6.QtCore import QObject, QRunnable, Qt, QThreadPool, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtWidgets import QFrame, QLabel, QProgressBar, QVBoxLayout, QWidget

from client.auth.oauth_loopback import load_refresh_token, refresh_id_token
from client.network.api_client import ApiClient
from client.utils.logo_loader import LogoLoader


class _PreloadSignals(QObject):
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(dict)


class _PreloadWorker(QRunnable):
    def __init__(self, api: ApiClient, client_id: str, client_secret: str):
        super().__init__()
        self.api = api
        self.client_id = client_id
        self.client_secret = client_secret
        self.signals = _PreloadSignals()

    @pyqtSlot()
    def run(self) -> None:
        result = {"online": False, "bootstrap": None, "error": ""}

        self.signals.progress.emit(20, "Initializing LMS Core & Security Modules...")
        try:
            self.signals.progress.emit(50, "Connecting to ZentriqSec Cloud Backend...")
            self.api.ping(timeout=8)
            result["online"] = True
        except Exception as exc:
            result["online"] = False
            result["error"] = str(exc)
            self.signals.progress.emit(100, "Offline mode — ready.")
            self.signals.finished.emit(result)
            return

        self.signals.progress.emit(75, "Verifying Encrypted Session...")
        refresh_tok = load_refresh_token()
        if refresh_tok:
            try:
                refreshed = refresh_id_token(
                    client_id=self.client_id,
                    refresh_token=refresh_tok,
                    client_secret=self.client_secret,
                )
                self.api.set_tokens(
                    id_token=str(refreshed["id_token"]),
                    refresh_token=refresh_tok,
                    expires_at=float(refreshed["expires_at"]),
                )
                bootstrap = self.api.call("auth_bootstrap", timeout=15)
                result["bootstrap"] = bootstrap
            except Exception:
                self.api.clear_session()

        self.signals.progress.emit(100, "Ready.")
        self.signals.finished.emit(result)


class SplashScreen(QWidget):
    """Frameless obsidian splash screen shown before the main window."""

    preload_done = pyqtSignal(dict)

    def __init__(self, api: ApiClient, logo_loader: LogoLoader, client_id: str, client_secret: str = ""):
        super().__init__()
        self.api = api
        self.logo_loader = logo_loader
        self.client_id = client_id
        self.client_secret = client_secret
        self.pool = QThreadPool.globalInstance()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.SplashScreen
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(460, 360)
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        card = QFrame()
        card.setStyleSheet(
            """
            QFrame {
                background-color: #0A0B0D;
                border: 1px solid #1E242B;
                border-radius: 14px;
            }
            """
        )
        layout = QVBoxLayout(card)
        layout.setContentsMargins(32, 32, 32, 28)
        layout.setSpacing(14)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        logo_lbl = QLabel()
        logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pix = self.logo_loader.get_pixmap("primary", 140)
        if not pix.isNull():
            logo_lbl.setPixmap(pix)
        layout.addWidget(logo_lbl)

        title = QLabel("ZentriqSec.Community LMS")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #FFFFFF; font-size: 19px; font-weight: 700; border: none;")
        layout.addWidget(title)

        self.status_lbl = QLabel("Initializing...")
        self.status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_lbl.setStyleSheet("color: #9CA3AF; font-size: 12px; border: none;")
        layout.addWidget(self.status_lbl)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(5)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(7)
        self.progress.setStyleSheet(
            """
            QProgressBar {
                background-color: #16181D;
                border: 1px solid #1E242B;
                border-radius: 3px;
            }
            QProgressBar::chunk {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0EA5C6, stop:1 #39D98A
                );
                border-radius: 3px;
            }
            """
        )
        layout.addWidget(self.progress)
        outer.addWidget(card)

    def start_preload(self) -> None:
        self.show()
        self.progress.setValue(45)
        self.status_lbl.setText("Initializing ZentriqSec.Community LMS...")
        QTimer.singleShot(420, self._launch_async_and_proceed)

    def _launch_async_and_proceed(self) -> None:
        self.progress.setValue(100)
        self.close()
        self.preload_done.emit({"online": True, "bootstrap": None})

        worker = _PreloadWorker(self.api, self.client_id, self.client_secret)
        self.pool.start(worker)

    def _on_progress(self, value: int, message: str) -> None:
        self.progress.setValue(value)
        self.status_lbl.setText(message)

    def _on_finished(self, result: dict) -> None:
        self.close()
        self.preload_done.emit(result)
