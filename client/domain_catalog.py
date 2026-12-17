"""
Centralized Two-Tier Cybersecurity Domain & Specialization Catalog
for ZentriqSec.Community LMS.
"""

from typing import Dict, List

PRIMARY_DOMAINS: List[str] = [
    "Red Team (Offensive Security)",
    "Blue Team (Defensive Security)",
    "Cloud Security",
    "Gray Team (GRC & Security Engineering)",
    "Teal Team",
]

DOMAIN_SPECIALIZATIONS: Dict[str, List[str]] = {
    "Red Team (Offensive Security)": [
        "Penetration Testing",
        "Web & API Exploitation",
        "Active Directory & Internal Red Teaming",
        "Exploit Development & Reverse Engineering",
        "Mobile & IoT Security",
        "Red Team Operations & Adversary Simulation",
        "Social Engineering & OSINT",
        "Wireless & Hardware Hacking",
    ],
    "Blue Team (Defensive Security)": [
        "SOC Analysis (Tier 1 / Tier 2 / Tier 3)",
        "Incident Response & Triage",
        "Digital Forensics & Incident Response (DFIR)",
        "Threat Hunting & Detection Engineering",
        "Malware Analysis",
        "Threat Intelligence & Threat Reporting",
        "SIEM / SOAR Engineering",
        "Network Security & Defense",
    ],
    "Cloud Security": [
        "AWS / Azure / GCP Security Architecture",
        "Cloud Penetration Testing & Posture Management (CSPM)",
        "Kubernetes & Container Security",
        "DevSecOps & CI/CD Pipeline Hardening",
        "Identity & Access Management (IAM)",
        "Cloud Incident Response & Forensics",
    ],
    "Gray Team (GRC & Security Engineering)": [
        "Governance, Risk & Compliance (GRC)",
        "ISO 27001 / SOC 2 / NIST Auditing",
        "Security Architecture & Hardening",
        "Vulnerability Management & Remediation",
        "Application Security (AppSec) & Secure Code Review",
        "Cryptography & PKI Engineering",
        "Privacy & Data Protection",
    ],
    "Teal Team": [
        "Cloud & Infrastructure Security",
        "Purple / Hybrid Operations",
    ],
}


CANONICAL_DOMAIN_MAP: Dict[str, str] = {
    "Red Team (Offensive Security)": "Red Team",
    "Blue Team (Defensive Security)": "Blue Team",
    "Cloud Security": "Cloud Security",
    "Gray Team (GRC & Security Engineering)": "Gray Team",
    "Teal Team": "Teal Team",
}


def canonical_domain(domain: str) -> str:
    """Return clean canonical domain string for Google Sheets validation."""
    raw = (domain or "").strip()
    if raw in CANONICAL_DOMAIN_MAP:
        return CANONICAL_DOMAIN_MAP[raw]
    for prefix in ("Red Team", "Blue Team", "Cloud Security", "Gray Team"):
        if prefix in raw:
            return prefix
    return raw


def get_specializations_for_domain(domain: str) -> List[str]:
    """Return curated inner specializations for a given primary domain."""
    if domain in DOMAIN_SPECIALIZATIONS:
        return list(DOMAIN_SPECIALIZATIONS[domain])
    lowered = (domain or "").lower()
    for key, specs in DOMAIN_SPECIALIZATIONS.items():
        if key.lower() in lowered or lowered in key.lower():
            return list(specs)
    return []
