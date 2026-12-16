# ZentriqSec.Community LMS

The official desktop learning & operations portal for **ZentriqSec.Community**.

---

## Quick Start for Windows (No Coding Required)

1. Click the green **`<> Code`** button at the top of this GitHub page → click **Download ZIP**.
2. Right-click the downloaded ZIP file → click **Extract All...** → click **Extract**.
3. Make sure **Python 3.11+** is installed from [python.org/downloads](https://www.python.org/downloads/) — **check "Add python.exe to PATH"** during installation.
4. Open the extracted `zentriqsec-community-lms` folder and **double-click `ZentriqSec_LMS.bat`**.
5. **That's it!** On first run, it automatically installs everything, puts a **ZentriqSec Community LMS** icon on your **Desktop & Start Menu** (just like Google Chrome), connects to the community server, and opens the app. From then on, just double-click the Desktop icon!

---

## Quick Start for Linux (Kali / Ubuntu / Debian)

1. Download ZIP & extract (or run):
   ```bash
   git clone https://github.com/MuhammadInshal231/zentriqsec-community-lms.git
   cd zentriqsec-community-lms
   ```
2. Run the one-click installer once:
   ```bash
   ./install_linux.sh
   ```
   It automatically installs required system/Qt libraries, sets up the environment, puts a **ZentriqSec Community LMS** icon on your **Desktop & Applications Menu**, and launches the app.

---

## How to Join & Use the App

1. **Sign In**: Click **Continue with Google** → pick your Google account in the browser → allow Windows Firewall on `localhost` if prompted.
2. **Request Access**: Enter your Full Name, pick your **Domain** (`Red Team`, `Blue Team`, `Cloud Security`, or `Gray Team`) and **Specialization**, and click **Confirm & Continue**.
3. **Get Approved**: Wait for an Administrator to approve your request (you can click **Check Approval Status** on the pending screen). Once approved, you can download lectures (with automatic SHA-256 verification), upload lab deliverables, update your social links, and view your private exam results.

---

## Technical Architecture & Troubleshooting

- **Zero-Trust Security**: Verifies SHA-256 file integrity (`client/security/integrity.py`) and pinned backend constants (`client/security/zero_trust.py`) at startup and every 15 seconds.
- **Kali Linux `xcb` error**: If Qt reports missing `xcb`, run `sudo apt install -y libxcb-cursor0 libxcb-xinerama0` or launch with `QT_QPA_PLATFORM=xcb python3 -m client.main`.
- **Windows `python` not found**: Re-run the Python installer and ensure **"Add python.exe to PATH"** is checked.

---

## Attribution

Created and maintained by **Muhammad Inshal** ([MuhammadInshal231](https://github.com/MuhammadInshal231)).
