# Security Policy

## Reporting a Vulnerability
If you discover a security vulnerability in **ZentriqSec Community LMS**, please report it privately to the maintainer (**Muhammad Inshal / MuhammadInshal231**) rather than opening a public GitHub issue.

## Secrets & Credentials
- **Never** post `.env` files, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `token.json`, or `credentials.json` publicly.
- Always verify `python3 -c "from client.security.zero_trust import verify_zero_trust; verify_zero_trust()"` passes before distributing or running builds.
