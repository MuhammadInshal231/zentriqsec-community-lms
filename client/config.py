"""
ZentriqSec.Community Desktop Client Configuration
"""

import os
from pathlib import Path

# Load optional local .env file if present (never committed to git)
_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
if _ENV_FILE.exists():
    for _line in _ENV_FILE.read_text(encoding="utf-8").splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

APPS_SCRIPT_DEPLOYMENT_ID = "AKfycbx5GgIIGkLC2MTmHS0RidCe5pSVCBO3y5RpuxfSI4BYVI_X8umRyQjkGg0ldmMxxFBq"
APPS_SCRIPT_WEB_APP_URL = (
    f"https://script.google.com/macros/s/{APPS_SCRIPT_DEPLOYMENT_ID}/exec"
)
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()

if not GOOGLE_CLIENT_ID:
    _defaults_file = Path(__file__).resolve().parent / "default_settings.json"
    if _defaults_file.exists():
        try:
            import json as _json
            _defaults = _json.loads(_defaults_file.read_text(encoding="utf-8"))
            _cid = str(_defaults.get("GOOGLE_CLIENT_ID", "")).strip()
            _csec = str(_defaults.get("GOOGLE_CLIENT_SECRET", "")).strip()
            if _cid and not _cid.startswith("YOUR_"):
                GOOGLE_CLIENT_ID = _cid
            if _csec and not _csec.startswith("YOUR_") and not GOOGLE_CLIENT_SECRET:
                GOOGLE_CLIENT_SECRET = _csec
        except Exception:
            pass
PRIMARY_ADMIN_EMAIL = "zentriqsec.official@gmail.com"
RECOVERY_ADMIN_EMAIL = "inshalsabirec.edu@gmail.com"
MAIN_ADMIN_EMAIL = PRIMARY_ADMIN_EMAIL

MAX_UPLOAD_MB = 35
WARN_EXTENSIONS = {".iso", ".ova", ".vmdk", ".qcow2"}

DOMAIN_TAXONOMY = {
    "Red Team": [
        "Penetration Testing",
        "Web & API Exploitation",
        "Red Team Operations",
        "Vulnerability Research / Exploit Dev",
        "Social Engineering & OSINT",
    ],
    "Blue Team": [
        "SOC Analysis",
        "Digital Forensics & Incident Response (DFIR)",
        "Threat Hunting & Intelligence",
        "Malware Analysis",
        "Network & Endpoint Defense",
    ],
    "Cloud Security": [
        "Cloud Infrastructure Security",
        "Identity & Access Management (IAM)",
        "DevSecOps & CI/CD Hardening",
        "Container & Kubernetes Security",
        "Cloud Incident Response",
    ],
    "Gray Team": [
        "Governance, Risk & Compliance (GRC)",
        "Security Audits",
        "Policy & Operations",
        "Full-Spectrum Security (Red + Blue)",
    ],
}

SUBMISSION_TYPES = [
    "Project",
    "Lab Report",
    "Task Deliverable",
    "Assessment",
]

RESOURCE_CATEGORIES = [
    "Lecture",
    "Lab",
    "Study Notes",
    "Tool / Script",
    "Reference Guide",
]


def get_settings() -> dict:
    return {
        "APPS_SCRIPT_WEB_APP_URL": APPS_SCRIPT_WEB_APP_URL,
        "GOOGLE_CLIENT_ID": GOOGLE_CLIENT_ID,
        "GOOGLE_CLIENT_SECRET": GOOGLE_CLIENT_SECRET,
    }


def get_config() -> dict:
    return get_settings()


def is_configured() -> bool:
    return True
