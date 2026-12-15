"""
ZentriqSec.Community Desktop Client Configuration
Copy config.example.py to config.py and fill in your deployed values.
"""

APPS_SCRIPT_WEB_APP_URL = "https://script.google.com/macros/s/YOUR_DEPLOYMENT_ID/exec"
GOOGLE_CLIENT_ID = "YOUR_GOOGLE_OAUTH_CLIENT_ID.apps.googleusercontent.com"
GOOGLE_CLIENT_SECRET = ""  # Optional for Desktop PKCE; set if Google Cloud requires it

MAIN_ADMIN_EMAIL = "zentriqsec.official@gmail.com"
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
