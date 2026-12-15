"""
Reusable Connection Status Pill, Alert Banner, and 15s Auto-Reconnect Heartbeat.
"""

from typing import Callable

from PyQt6.QtCore import QThreadPool, QTimer
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton

from client.network.api_client import ApiClient
from client.ui.workers import ApiWorker


class ConnectionStatusController:
    """Manages a header status pill, offline alert banner, and 15s heartbeat probe."""

    def __init__(self, api: ApiClient, on_reconnected: Callable[[], None]):
        self.api = api
        self.on_reconnected = on_reconnected
        self.pool = QThreadPool.globalInstance()

        self.pill = QLabel("● Connected")
        self.pill.setStyleSheet("color: #39D98A; font-weight: 600; font-size: 12px;")

        self.banner = QFrame()
        self.banner.setStyleSheet(
            "QFrame { background-color: #2A0E14; border: 1px solid #DC143C; border-radius: 8px; }"
        )
        bl = QHBoxLayout(self.banner)
        bl.setContentsMargins(14, 8, 14, 8)
        msg = QLabel("Connection to ZentriqSec Backend lost. Check your internet and reconnect.")
        msg.setStyleSheet("color: #FFFFFF; border: none; font-weight: 500;")
        self.reconnect_btn = QPushButton("Reconnect Now")
        self.reconnect_btn.setStyleSheet(
            "background-color: #DC143C; color: #FFFFFF; padding: 6px 14px; border-radius: 6px;"
        )
        self.reconnect_btn.clicked.connect(self.try_reconnect)
        bl.addWidget(msg, 1)
        bl.addWidget(self.reconnect_btn)
        self.banner.hide()

        self.timer = QTimer()
        self.timer.setInterval(15000)
        self.timer.timeout.connect(self.try_reconnect)

        self.api.connection_status_changed.connect(self._on_status_changed)

    def _on_status_changed(self, connected: bool, _msg: str) -> None:
        if connected:
            self.pill.setText("● Connected")
            self.pill.setStyleSheet("color: #39D98A; font-weight: 600; font-size: 12px;")
            self.banner.hide()
            self.timer.stop()
        else:
            self.pill.setText("● Connection Lost")
            self.pill.setStyleSheet("color: #DC143C; font-weight: 600; font-size: 12px;")
            self.banner.show()
            if not self.timer.isActive():
                self.timer.start()

    def try_reconnect(self) -> None:
        self.reconnect_btn.setEnabled(False)
        worker = ApiWorker(self.api.ping, timeout=8)
        worker.signals.result.connect(self._on_ping_ok)
        worker.signals.finished.connect(lambda: self.reconnect_btn.setEnabled(True))
        self.pool.start(worker)

    def _on_ping_ok(self, _res: dict) -> None:
        self._on_status_changed(True, "Connected")
        self.on_reconnected()
