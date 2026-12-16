"""
Hardened Google OAuth 2.0 PKCE Loopback Flow for Desktop Apps (Kali Linux & Windows).
Scopes: openid email profile ONLY (zero Drive/Sheets scopes on the client).
"""

import base64
import hashlib
import http.server
import os
import platform
import secrets
import shutil
import subprocess
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Dict, Optional

import requests

try:
    import keyring
    from keyring.errors import KeyringError
except Exception:  # pragma: no cover - fallback if keyring unavailable
    keyring = None
    KeyringError = Exception


GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
KEYRING_SERVICE = "ZentriqSecCommunityPortal"
APP_LOG_PATH = Path.home() / ".zentriqsec_lms" / "app.log"

_MEMORY_TOKEN_STORE: Dict[str, str] = {}


def _log_auth(message: str) -> None:
    try:
        APP_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with APP_LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {message}\n")
    except Exception:
        pass


def _generate_pkce_pair() -> tuple[str, str]:
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode("ascii")
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


class _OAuthCallbackHandler(http.server.BaseHTTPRequestHandler):
    auth_code: Optional[str] = None
    auth_error: Optional[str] = None
    expected_state: str = ""
    done_event: threading.Event = threading.Event()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

        state = params.get("state", [""])[0]
        if state != self.expected_state:
            self.__class__.auth_error = "OAuth state mismatch."
            self._send_html(400, "Authentication Failed", "Invalid OAuth state parameter.", "#DC143C")
            self.__class__.done_event.set()
            return

        if "error" in params:
            self.__class__.auth_error = params["error"][0]
            self._send_html(400, "Authentication Cancelled", f"Error: {self.__class__.auth_error}", "#DC143C")
            self.__class__.done_event.set()
            return

        code = params.get("code", [""])[0]
        if code:
            self.__class__.auth_code = code
            self._send_html(
                200,
                "ZentriqSec.Community Verified",
                "Zero-Password OAuth 2.0 session verified. You may close this tab.",
                "#39D98A",
            )
            self.__class__.done_event.set()
        else:
            self.__class__.auth_error = "Missing authorization code."
            self._send_html(400, "Authentication Failed", "No authorization code received.", "#DC143C")
            self.__class__.done_event.set()

    def _send_html(self, status_code: int, title: str, message: str, accent: str):
        html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>{title}</title>
  <style>
    body {{
      background-color: #111313;
      color: #FFFFFF;
      font-family: 'Segoe UI', Arial, sans-serif;
      display: flex;
      align-items: center;
      justify-content: center;
      height: 100vh;
      margin: 0;
    }}
    .card {{
      background-color: #181B1B;
      border: 1px solid #2A2F2F;
      border-radius: 10px;
      padding: 36px 44px;
      text-align: center;
      max-width: 440px;
    }}
    .check {{
      font-size: 46px;
      color: {accent};
      margin-bottom: 12px;
    }}
    h2 {{ margin: 0 0 10px 0; font-size: 20px; }}
    p {{ color: #9CA3AF; font-size: 14px; line-height: 1.5; }}
  </style>
  <script>setTimeout(function() {{ window.close(); }}, 2500);</script>
</head>
<body>
  <div class="card">
    <div class="check">&#10004;</div>
    <h2>{title}</h2>
    <p>{message}</p>
  </div>
</body>
</html>"""
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def log_message(self, format, *args):
        return  # Suppress console HTTP logs


def save_refresh_token(token: str) -> None:
    _MEMORY_TOKEN_STORE["refresh_token"] = token
    if keyring is not None:
        try:
            keyring.set_password(KEYRING_SERVICE, "refresh_token", token)
        except Exception:
            pass


def load_refresh_token() -> Optional[str]:
    if "refresh_token" in _MEMORY_TOKEN_STORE:
        return _MEMORY_TOKEN_STORE["refresh_token"]
    if keyring is not None:
        try:
            tok = keyring.get_password(KEYRING_SERVICE, "refresh_token")
            if tok:
                _MEMORY_TOKEN_STORE["refresh_token"] = tok
                return tok
        except Exception:
            pass
    return None


def clear_tokens() -> None:
    _MEMORY_TOKEN_STORE.clear()
    if keyring is not None:
        try:
            keyring.delete_password(KEYRING_SERVICE, "refresh_token")
        except Exception:
            pass


def _open_in_chrome(auth_url: str) -> None:
    """Launch Google Chrome explicitly on Linux/Windows, falling back to default browser."""
    system = platform.system()
    chrome_candidates: list[str] = []

    if system == "Windows":
        for candidate in (
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        ):
            if Path(candidate).exists():
                chrome_candidates.append(candidate)
    else:
        for cmd in ("google-chrome", "google-chrome-stable", "chromium"):
            found = shutil.which(cmd)
            if found:
                chrome_candidates.append(found)

    for chrome_path in chrome_candidates:
        try:
            subprocess.Popen([chrome_path, auth_url], start_new_session=True)
            return
        except Exception:
            continue

    webbrowser.open(auth_url, new=1, autoraise=True)


def authenticate_with_google(
    client_id: str,
    client_secret: str = "",
    timeout_seconds: int = 180,
) -> Dict[str, object]:
    """
    Run PKCE loopback OAuth 2.0 flow and return:
    { id_token, refresh_token, expires_at }
    """
    cid = (client_id or "").strip()
    if not cid or cid.startswith("YOUR_"):
        raise RuntimeError(
            "Google OAuth Client ID (GOOGLE_CLIENT_ID) is not configured.\n\n"
            "Please copy .env.example to .env and set GOOGLE_CLIENT_ID "
            "(or configure it in your environment) before signing in."
        )

    verifier, challenge = _generate_pkce_pair()
    state = secrets.token_urlsafe(24)

    _OAuthCallbackHandler.auth_code = None
    _OAuthCallbackHandler.auth_error = None
    _OAuthCallbackHandler.expected_state = state
    _OAuthCallbackHandler.done_event = threading.Event()

    server = http.server.HTTPServer(("127.0.0.1", 0), _OAuthCallbackHandler)
    port = server.server_address[1]
    redirect_uri = f"http://127.0.0.1:{port}"

    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    try:
        params = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": state,
            "access_type": "offline",
            "prompt": "consent",
        }
        auth_url = f"{GOOGLE_AUTH_URL}?{urllib.parse.urlencode(params)}"
        _log_auth("[AUTH] Opening Chrome for Google Sign-In...")
        _open_in_chrome(auth_url)

        completed = _OAuthCallbackHandler.done_event.wait(timeout=timeout_seconds)
        if not completed:
            raise TimeoutError("Google sign-in timed out. Please try again.")
        if _OAuthCallbackHandler.auth_error:
            raise RuntimeError(f"Google sign-in failed: {_OAuthCallbackHandler.auth_error}")
        if not _OAuthCallbackHandler.auth_code:
            raise RuntimeError("No authorization code received from Google.")

        _log_auth("[AUTH] Callback received, exchanging authorization code...")

        token_payload = {
            "client_id": client_id,
            "code": _OAuthCallbackHandler.auth_code,
            "code_verifier": verifier,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
        }
        if client_secret:
            token_payload["client_secret"] = client_secret

        resp = requests.post(GOOGLE_TOKEN_URL, data=token_payload, timeout=20, verify=True)
        resp.raise_for_status()
        data = resp.json()
        _log_auth("[AUTH] Token exchanged successfully.")

        id_token = data.get("id_token")
        if not id_token:
            raise RuntimeError("Google token response did not include an id_token.")

        refresh_token = data.get("refresh_token", "")
        if refresh_token:
            save_refresh_token(refresh_token)

        expires_in = int(data.get("expires_in", 3600))
        return {
            "id_token": id_token,
            "refresh_token": refresh_token,
            "expires_at": time.time() + expires_in,
        }
    finally:
        server.shutdown()
        server.server_close()


def refresh_id_token(
    client_id: str,
    refresh_token: str,
    client_secret: str = "",
) -> Dict[str, object]:
    """Silently refresh id_token using refresh_token."""
    payload = {
        "client_id": client_id,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    }
    if client_secret:
        payload["client_secret"] = client_secret

    resp = requests.post(GOOGLE_TOKEN_URL, data=payload, timeout=20, verify=True)
    resp.raise_for_status()
    data = resp.json()
    id_token = data.get("id_token")
    if not id_token:
        raise RuntimeError("Failed to refresh Google id_token.")
    expires_in = int(data.get("expires_in", 3600))
    return {
        "id_token": id_token,
        "expires_at": time.time() + expires_in,
    }
