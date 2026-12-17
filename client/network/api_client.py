"""
Encrypted HTTPS API Client for ZentriqSec.Community Apps Script Backend.
Includes urllib3 Retry, automatic id_token refresh, and Qt connection status signals.
"""

import json
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, Optional

import requests
from PyQt6.QtCore import QObject, pyqtSignal
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from client.auth.oauth_loopback import refresh_id_token


class ApiClient(QObject):
    """Thread-safe HTTPS client with automatic id_token refresh and connection signals."""

    connection_status_changed = pyqtSignal(bool, str)

    def __init__(
        self,
        web_app_url: str,
        client_id: str,
        client_secret: str = "",
    ):
        super().__init__()
        self.web_app_url = web_app_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.id_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.expires_at: float = 0.0
        self.is_connected: bool = True

        self.session = requests.Session()
        self.session.verify = True
        retry_strategy = Retry(
            total=2,
            backoff_factor=0.6,
            status_forcelist=[502, 503, 504],
            allowed_methods=["POST"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("https://", adapter)

    def set_tokens(self, id_token: str, refresh_token: str = "", expires_at: float = 0.0) -> None:
        self.id_token = id_token
        if refresh_token:
            self.refresh_token = refresh_token
        self.expires_at = expires_at or (time.time() + 3600)

    def clear_session(self) -> None:
        self.id_token = None
        self.refresh_token = None
        self.expires_at = 0.0

    def _emit_status(self, connected: bool, message: str = "") -> None:
        if self.is_connected != connected or not connected:
            self.is_connected = connected
            self.connection_status_changed.emit(connected, message)

    def _ensure_fresh_token(self) -> None:
        if not self.id_token:
            raise RuntimeError("Not authenticated. Please sign in with Google.")
        if time.time() >= (self.expires_at - 60) and self.refresh_token:
            refreshed = refresh_id_token(
                client_id=self.client_id,
                refresh_token=self.refresh_token,
                client_secret=self.client_secret,
            )
            self.id_token = str(refreshed["id_token"])
            self.expires_at = float(refreshed["expires_at"])

    def ping(self, timeout: int = 10) -> Dict[str, Any]:
        """Lightweight health/reachability ping (no auth required)."""
        try:
            resp = self.session.post(
                self.web_app_url,
                data=json.dumps({"action": "ping"}),
                headers={"Content-Type": "text/plain;charset=utf-8"},
                allow_redirects=True,
                timeout=timeout,
                verify=True,
            )
            resp.raise_for_status()
            data = resp.json()
            self._emit_status(True, "Connected")
            return data
        except requests.RequestException as exc:
            self._emit_status(False, f"Connection lost: {exc}")
            raise RuntimeError(f"Server unreachable: {exc}") from exc

    def call(self, action: str, payload: Optional[Dict[str, Any]] = None, timeout: int = 60, _retried: bool = False) -> Dict[str, Any]:
        self._ensure_fresh_token()
        import secrets
        from client.security.zero_trust import get_manifest_digest

        body: Dict[str, Any] = dict(payload or {})
        body["action"] = action
        body["id_token"] = self.id_token
        body["client_nonce"] = secrets.token_hex(16)
        body["client_timestamp"] = int(time.time())
        body["manifest_digest"] = get_manifest_digest()

        url = self.web_app_url
        headers = {
            "Content-Type": "text/plain;charset=utf-8",
        }

        last_exc: Optional[Exception] = None
        resp = None
        for attempt in range(3):
            try:
                resp = self.session.post(
                    url,
                    data=json.dumps(body),
                    headers=headers,
                    allow_redirects=False,
                    timeout=timeout,
                    verify=True,
                )
                if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("Location"):
                    redirect_url = resp.headers["Location"]
                    resp = self.session.get(
                        redirect_url,
                        timeout=timeout,
                        verify=True,
                    )
                if resp.status_code >= 500 and attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                self._emit_status(True, "Connected")
                break
            except requests.RequestException as exc:
                last_exc = exc
                if attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                self._emit_status(False, f"Network error: {exc}")
                raise RuntimeError(f"Connection to ZentriqSec Backend lost: {exc}") from exc

        if resp is None:
            raise RuntimeError(f"Connection to ZentriqSec Backend lost: {last_exc}")

        if resp.status_code != 200:
            snippet = (resp.text or "")[:300]
            self._log_http_error(resp.status_code, snippet)
            raise RuntimeError(f"Backend HTTP {resp.status_code}: {snippet}")

        raw_text = (resp.text or "").lstrip("\ufeff \t\r\n")
        if raw_text.startswith("<"):
            snippet = raw_text[:120]
            self._log_http_error(resp.status_code, snippet)
            raise RuntimeError(
                f"Backend returned HTML (HTTP {resp.status_code}, URL: {resp.url}): {snippet}"
            )

        try:
            data = json.loads(raw_text)
        except ValueError as exc:
            snippet = raw_text[:300]
            self._log_http_error(resp.status_code, snippet)
            raise RuntimeError(f"Invalid JSON response from server: {snippet}") from exc

        if not isinstance(data, dict):
            raise RuntimeError(f"Unexpected server response: {data}")

        status = data.get("status")
        if status == "error":
            code = data.get("code", 400)
            msg = str(data.get("message", "Unknown server error."))
            if (
                not _retried
                and self.refresh_token
                and ("id_token" in msg.lower() or code == 401)
            ):
                refreshed = refresh_id_token(
                    client_id=self.client_id,
                    refresh_token=self.refresh_token,
                    client_secret=self.client_secret,
                )
                self.id_token = str(refreshed["id_token"])
                self.expires_at = float(refreshed["expires_at"])
                return self.call(action, payload=payload, timeout=timeout, _retried=True)
            if code == 403:
                raise PermissionError(msg)
            raise RuntimeError(f"[{code}] {msg}")
        if status == "lockdown":
            raise PermissionError(data.get("message", "Portal is in Emergency Maintenance Lockdown."))

        return data

    @staticmethod
    def _log_http_error(status_code: int, snippet: str) -> None:
        try:
            log_path = Path.home() / ".zentriqsec_lms" / "app.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("a", encoding="utf-8") as f:
                f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} [API] HTTP {status_code}: {snippet}\n")
        except Exception:
            pass
