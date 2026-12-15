# ZentriqSec.Community — Enterprise Cybersecurity LMS & Operations Portal

A Zero-Trust PyQt6 desktop learning management and operations portal for **ZentriqSec.Community**, backed by Google Apps Script, Google Sheets, and Google Drive.

---

## Architecture & Key Features

- **Zero-Password Google OAuth 2.0 PKCE**: Authenticates via local loopback OAuth in your default browser; no passwords are stored in the client.
- **Zero-Trust Runtime Integrity & Anti-Tamper**:
  - SHA-256 manifest verification (`client/security/integrity.py`) and pinned production constants (`client/security/zero_trust.py`) checked at startup and every 15 seconds via a background watchdog.
  - Strict TLS (`verify=True`) and per-request `client_nonce`, `client_timestamp`, and `manifest_digest` signing in `client/network/api_client.py`.
- **Two-Tier Cybersecurity Domains & Dynamic Accent Engine**:
  - **Red Team (Offensive Security)** (`#EF4444`)
  - **Blue Team (Defensive Security)** (`#3B82F6`)
  - **Cloud Security** (`#14B8A6`)
  - **Gray Team (GRC & Security Engineering)** (`#94A3B8`)
  - **Admin Control** — Metallic Golden Executive Theme (`#D4AF37` / `#F5D061`)
- **Member Dashboard**:
  - Multi-select lecture downloads with automatic SHA-256 verification.
  - Deliverable uploads, social profile link management, and private exam results.
  - Per-table **Refresh** buttons and automatic post-action syncing.
- **Admin Command Center**:
  - **Access Requests Queue** with inline & batch **Approve / Reject** actions.
  - **Member Directory**, **Resource Library Mgr**, and **Audit_Exam Grading** with live Member selector.

---

## Repository Structure

```text
ZentriqSec-LMS/
├── main.py                     # Application entrypoint
├── requirements.txt            # Python dependencies
├── .gitignore                  # Git exclusions (tokens, caches, venvs)
├── README.md                   # Documentation & setup guides
└── client/
    ├── config.py               # Locked production endpoint & OAuth config
    ├── default_settings.json   # Default client settings
    ├── domain_catalog.py       # Two-tier domain & specialization catalog
    ├── main.py                 # AppController & OAuth/bootstrap orchestration
    ├── auth/                   # OAuth 2.0 loopback handler
    ├── network/                # Zero-Trust API client
    ├── security/               # Integrity manifest & Zero-Trust watchdog
    ├── ui/                     # PyQt6 windows, dialogs, themes & table utils
    └── utils/                  # File security & logo loader
```

---

## Quick Start — One-Click Launchers

The application pre-configures itself automatically on first run:

- **Windows (`ZentriqSec_LMS.bat`)**: Right-click `ZentriqSec_LMS.bat` and select **Open** (or **Run as administrator** if Python needs to be installed). It will automatically check your system, download and install all required dependencies, verify file integrity, preload modules, and launch the application.
- **Linux / Kali Linux (`launch_zentriqsec_lms.sh`)**: Right-click `launch_zentriqsec_lms.sh` and select **Run as a Program** (or run `./launch_zentriqsec_lms.sh` in terminal). It will automatically install required system/Qt libraries, set up `.venv`, verify file integrity, preload modules, and launch the application.

---

## Setup & Usage Guide — Kali Linux (Bare-Metal / Debian-based)

### 1. Update System & Install Required Libraries
Install Python, `venv`, `git`, and the XCB/OpenGL libraries required by PyQt6 on bare-metal Kali XFCE/KDE (prevents the `Could not load the Qt platform plugin "xcb"` error):

```bash
sudo apt update && sudo apt install -y \
  python3 python3-venv python3-pip git \
  libxcb-cursor0 libxcb-xinerama0 libxkbcommon-x11-0 \
  libegl1 libgl1 libdbus-1-3
```

### 2. Clone the Repository
```bash
git clone https://github.com/MuhammadInshal231/zentriqsec-community-lms.git
cd zentriqsec-community-lms
```

### 3. Create & Activate Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Launch the Application
```bash
python3 main.py
```
Complete Google OAuth sign-in in your default browser to enter the Student/Member or Administrator portal.

### Kali Linux Troubleshooting
- **`qt.qpa.plugin: Could not load the Qt platform plugin "xcb"`**: Ensure `libxcb-cursor0` and `libxcb-xinerama0` are installed (`sudo apt install -y libxcb-cursor0 libxcb-xinerama0`).
- **Wayland vs X11**: If running under Wayland and encountering window scaling or rendering issues, force XCB:
  ```bash
  QT_QPA_PLATFORM=xcb python3 main.py
  ```
- **OAuth Callback**: Ensure no firewall rule blocks `localhost` loopback ports during Google OAuth sign-in.

---

## Setup & Usage Guide — Windows (Windows 10 / Windows 11)

### 1. Install Prerequisites
- Install **Python 3.11+** from [python.org](https://www.python.org/downloads/) — **check "Add python.exe to PATH"** during installation.
- Install **Git for Windows** from [git-scm.com](https://git-scm.com/download/win).

### 2. Clone the Repository
Open **PowerShell** or **Command Prompt**:
```powershell
git clone https://github.com/MuhammadInshal231/zentriqsec-community-lms.git
cd zentriqsec-community-lms
```

### 3. Create & Activate Virtual Environment
In **PowerShell**:
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
*(If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry.)*

In **Command Prompt (CMD)**:
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

### 4. Install Dependencies
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Launch the Application
```powershell
python main.py
```
Sign in with Google in your browser to access the Student/Member Dashboard or Admin Command Center.

### Windows Troubleshooting
- **PowerShell Execution Policy**: Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` if `Activate.ps1` is blocked.
- **Windows Defender Firewall**: Allow Python on `localhost` if prompted during the OAuth 2.0 loopback callback.
- **`python` not recognized**: Re-run the Python installer and ensure **"Add python.exe to PATH"** is checked.

---

## User & Administrator Workflow

1. **New Members**: Sign in with Google → select your **Main Domain** and **Inner Specialization** (or type your own) in the onboarding dialog → wait for administrator approval (use **Check Approval Status** on the pending screen).
2. **Approved Members**: Browse and multi-select lectures in **Resource Library** (**Download Selected** verifies SHA-256 automatically), upload deliverables in **Submit Deliverable**, manage social links in **My Profile & Socials**, and view private grades in **My Exam Results**.
3. **Administrators**: Review pending applicants in **Access Requests Queue** (single-row or batch **Approve / Reject**), manage users in **Member Directory**, upload resources in **Resource Library Mgr**, and publish grades in **Audit_Exam Grading**.

---

## License & Attribution

Created and maintained by **Muhammad Inshal** ([MuhammadInshal231](https://github.com/MuhammadInshal231)).

**Custom Source-Available License**:
- Attribution to **Muhammad Inshal (`MuhammadInshal231`)** is required.
- Educational, personal, and authorized project use is permitted.
- Unauthorized redistribution without attribution, tampering with security controls, or any illegal/malicious use is strictly prohibited.
