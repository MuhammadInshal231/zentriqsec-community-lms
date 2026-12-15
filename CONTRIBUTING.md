# Contributing to ZentriqSec Community LMS

1. Fork the repository and create a feature branch from `main`.
2. Copy `.env.example` to `.env` and configure your local OAuth credentials (never commit `.env`).
3. Keep changes focused, clean, and compatible with Python 3.11+ and PyQt6.
4. If you modify `client/config.py`, regenerate its SHA-256 hash in `client/security/integrity.py` and verify `verify_zero_trust()` passes.
5. Open a Pull Request describing your changes clearly.
