# Production readiness checklist — PolicyDesk

> Marked for PolicyDesk (internal staff policy Q&A and helpdesk tool). Items requiring external hosting/legal sign-off remain flagged as `gap` or `not verified`.

| Area | Question | Status | Proof to show |
| --- | --- | --- | --- |
| Security | Are access checks on the server and tested? | **pass** | `app/security.py` + SQL `_access_filter`; verified by `pytest` (`136 passed`) |
| AI safety | Do injection and misuse cases pass? | **pass** | `app/guardrails.py` + `tests/test_safety.py`; 5-attack probe (`day12/`) |
| Privacy | Can a user export and erase data? | **pass** | `app/retention.py` (`/api/me/data` GET/DELETE) + `tests/test_privacy.py` (`4 passed`) |
| Scale | Load test against the target? | **gap** | Analytical sizing (`scripts.capacity --users 100000`, `day04/`), live load test not run yet |
| Reliability | What happens when the model is down? | **pass** | `app/resilience.py` circuit breaker + `RagService._degraded` (`200` `status="degraded"`, `day11/`) |
| Recovery | When was a restore last timed? | **not verified** | `scripts/backup.py` exists (`day23` lab pending timed restore drill) |
| Observability | Can one request be traced by id? | **pass** | `request_id` JSON logs + `/api/admin/ops` + `tests/test_ops.py` |
| AI quality | Did the golden set pass today? | **pass** | `python -m scripts.evaluate` -> `RELEASE GATE: PASS` (`50` cases, `day02/`) |
| Cost | Budget, alert and price model? | **pass** | `app/cost.py` monthly budget gate + `scripts/pricing.py` (`day04/`, `day13/`) |
| Delivery | Pipeline green and rollback rehearsed? | **gap** | Local checks green; production CI deploy & rollback drill pending deployment |
| Ownership | Runbook, contacts and known risks? | **pass** | `docs/runbook.md`, `docs/threat-model.md`, `docs/adr/0001..0008` |

## Launch hygiene: legal and trust
Not legal advice. A qualified person must check what applies to your product and country.

| Item | PolicyDesk status | Launch mark | Scope |
| --- | --- | --- | --- |
| Privacy policy | Draft completed in `day19/docs/privacy-policy-template.md`; legal review needed | **gap** (draft ready) | Both (staff + public) |
| Terms of service | Draft completed in `day19/docs/terms-template.md`; legal review needed | **gap** (draft ready) | Both (staff + public) |
| Refund policy | Needed once you sell | **not applicable** (internal staff tool; required if sold publicly) | Public shop only |
| Cookie policy | One necessary sign-in cookie (`HttpOnly`, `SameSite=strict`); stated on My data page | **pass** (note live; add link in policy footer) | Both |
| Cookie consent banner | Only strictly necessary session/CSRF cookies used; needed if analytics/ads added | **not applicable** (no tracking cookies) | Public / if non-essential cookies added |
| Consent on forms | Purpose and "do not type personal details" notice shown on Ask page | **pass** (`web/src/App.tsx`) | Both |
| Collect only needed data | Email, role, department, PII-masked questions (`app/privacy.py`) | **pass** (`test_privacy.py` + `app/privacy.py`) | Both |
| Review third-party code and services | Python/npm dependencies in `requirements*.txt` & `package.json`; provider configured via env | **gap** (formal license/subprocessor sign-off pending) | Both |
| No dark patterns | Cancel (`Helpdesk`) and `Erase my data` (`My data`) are one click + confirm | **pass** (`web/src/App.tsx`) | Both |
| No hidden fees | Internal tool; no checkout | **not applicable** (internal staff tool; required if sold publicly) | Public shop only |
| No fake reviews | None; never invent testimonials | **pass** (verified by inspection) | Both |
| No unsupported claims | Ask page states "Answers are written by software from your documents and can be wrong." | **pass** (`web/src/App.tsx`) | Both |
| Alt text | Checked automatically by `scripts/ui_check.py` (`no unlabelled images`) | **pass** (`UI checks passed.`) | Both |
| Colour contrast | Checked by `scripts/ui_check.py` (all variable pairs >= 4.5:1) | **pass** (`tests/test_web.py`) | Both |
| Keyboard use | `:focus-visible` rule present (`day18/`); automated Playwright check pending install | **not verified** (CSS passes; Playwright `browser_check.py` skipped) | Both |
| Business details | Generic demo footer shown; add legal entity name, address, and privacy contact before launch | **gap** (footer needs legal entity before external launch) | Both |
| Children's data | Staff tool (`employees/support/admin`); DPDP/age gating needed only if minors could access | **not applicable** (staff only; verify age policy if opened) | Staff note / Public shop if open to minors |
| Unsubscribe link | Needed once marketing email is sent | **not applicable** (no marketing email in staff tool) | Public shop / marketing only |
| Licensed images and fonts | Custom `favicon.svg`, system font stack (`styles.css`) | **pass** (`web/public/favicon.svg`, system font) | Both |
| Data deletion | Built: My data export/erase (`app/retention.py`) + `scripts/purge.py` (90 days) | **pass** (`tests/test_privacy.py`) | Both |

## Page quality (signs of an unfinished site)
| Sign | Rule | Status |
| --- | --- | --- |
| Default tab title, default icon, placeholder text, invented testimonials | Never release with these | **pass** (`scripts/ui_check.py`) |
| Purple gradients, sparkle icons, glowing shapes, glass or bento cards, dot grids | Use only for a reason you can state | **pass** (`web/src/styles.css`) |
| Same icon set, font and three-card layout as every template | Choose to fit the user's task | **pass** (`web/src/App.tsx`) |
| Emoji in headings, dashes everywhere, hover effects on everything, three price tiers by habit | Remove what does not help | **pass** (`scripts/ui_check.py`) |
