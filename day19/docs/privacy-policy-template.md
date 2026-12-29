# Privacy notice (DRAFT — legal review required before use)

> **Status:** Draft example completed for PolicyDesk launch review. Must be verified by qualified legal counsel before production use.

Who we are: Acme Technologies Pvt. Ltd. (fictional demo entity), 42 Residency Road, Bengaluru 560025, India. Privacy contact: `privacy@acme.example`.

| What we collect | Why | Kept for |
| --- | --- | --- |
| Work email, role, department | Sign-in and access control | While the account exists |
| Questions (personal details masked) | Answer and improve quality | 90 days, then erased (`scripts/purge.py`) |
| Tickets | Resolve your request | 365 days after closure, or erased immediately on user request |
| Audit events | Security | 365 days (IDs, timestamps, and action names only — never erased text) |

Shared with: Model provider (`offline` extractive mode locally; Google Gemini API in US/EU regions when enabled) and cloud application host (India region).
Cookie: one sign-in cookie (`HttpOnly`, `SameSite=strict`), needed for the service. No analytics or advertising cookies.
Your choices: download or erase your data anytime on the **My data** page (`/api/me/data`); raise a complaint with our Data Protection Officer (`privacy@acme.example`) or the Data Protection Board of India.
