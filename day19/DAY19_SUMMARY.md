# Day 19 — Privacy, Law and Launch Hygiene

## Objectives Completed
1. **Drill Analysis**:
   - **Four-line policy — user requests erasure while an investigation needs the audit log**:
     1. Promptly erase all user-authored text (masked questions, ticket titles/bodies, feedback, and pending actions) and strip `user_id` from token-accounting rows.
     2. Retain only minimal, hash-chained security audit metadata (actor ID, action name, timestamp, sequence hash — never question or ticket text) as required for investigation and integrity.
     3. Restrict audit log reads to authorized administrators (`require_role(user, "admin")`) and purge or anonymize aged records once the stated retention period expires.
     4. Disclose transparently to the user what content was erased, what accounting/audit fields stay, and the legal/security reason why.
   - **Launch items — staff tool vs. public shop**:
     - *Applies to a staff tool (and public products)*: privacy policy/notice, terms of use, necessary cookie notice, purpose shown at collection, data minimization, third-party/provider review, no dark patterns, no unsupported claims, alt text, WCAG colour contrast, keyboard access, business/contact details before launch, data deletion/retention.
     - *Applies only when selling publicly / to consumers (public shop)*: refund policy, showing full fees before purchase (no hidden fees), unsubscribe link in marketing emails, cookie consent banner before any analytics/advertising cookies, fake-review prohibitions on public storefronts, and age/child-safety controls if minors can access the site.

2. **Lab 19 (`python -m scripts.lab start 19`) & Rebuilt `app/retention.py`**:
   - Rebuilt [`app/retention.py`](app/retention.py):
     - `ERASED = "[erased]"`
     - `export_user_data(db, user)`: returns `profile` (no password hashes), `questions`, `tickets`, and `feedback` for the caller within their tenant.
     - `erase_user_data(db, user, now)`: deletes `feedback` and `pending_actions`, overwrites `interactions.question_masked` and `interactions.user_id` with `"[erased]"` (so billing token counts remain intact without tying back to the user), overwrites `tickets.title` and `tickets.body` with `"[erased]"`, and appends an empty-detail `"data_erased"` audit entry.
     - `purge_old_text(db, keep_days, now)`: overwrites `interactions.question_masked` with `"[erased]"` for rows older than `keep_days * 86_400` that are not yet erased.

3. **Docs Drafts & Launch Checklist Completed**:
   - [`docs/privacy-policy-template.md`](docs/privacy-policy-template.md) — completed draft with example legal entity, 90-day / 365-day retention windows, hosting/model disclosure, cookie note, and DPO/board complaint path (explicitly marked as DRAFT requiring legal review).
   - [`docs/terms-template.md`](docs/terms-template.md) — completed draft covering availability target, support channel, internal billing scope, liability cap, and governing law (explicitly marked as DRAFT requiring legal review).
   - [`docs/checklist.md`](docs/checklist.md) — marked every item in both the **Production readiness checklist** (`pass` / `gap` / `not verified` with evidence) and **Launch hygiene: legal and trust** (distinguishing internal staff applicability vs. public shop gaps).

4. **Verification & Break-It Test**:
   - `python -m ruff check app/retention.py`: `All checks passed!`.
   - `python -m mypy app/retention.py`: `Success: no issues found in 1 source file`.
   - `python -m scripts.purge --days 90`: `Erased text from 0 old records.`.
   - `python -m scripts.lab check 19`: `4 passed in 13.51s`.
   - Full suite `python -m pytest` (with rebuilt `app/retention.py`): `136 passed in 80.73s`.
   - **Break-it-on-purpose** (replaced `UPDATE interactions` with `DELETE FROM interactions`): `pytest tests/test_privacy.py` -> `1 failed, 3 passed in 16.81s` (`test_erase_removes_text_but_keeps_the_token_count` failed with `assert 0 == 286` because `tokens_this_month` dropped to `0`).
   - Restored [`day01/`](../day01/) cleanly via `python -m scripts.lab restore 19`.

5. **Defend — Handling Erasure Requests While Preserving Logs**:
   - *In my own words*: We separate user-identifiable text from operational accounting and security audit records. When someone invokes **Erase my data**, we wipe their feedback, pending approvals, ticket text, and question text (`"[erased]"`) and detach `user_id` from usage rows so their identity cannot be reconstructed, while leaving numeric token totals intact (preventing budget evasion) and preserving hash-chained audit events (`"data_erased"` action + actor ID + timestamp, zero prompt text) for a defined security retention window, explained openly to the user.
   - *Proof from today*: In `test_erase_removes_text_but_keeps_the_token_count`, calling `DELETE /api/me/data` returns `{"questions": 1, "feedback": 1, "tickets": 1}`, clears exported questions to `[]` and overwrites `interactions.question_masked` and `tickets[0]["body"]` with `"[erased]"`, yet `tokens_this_month` remains unchanged (`286` tokens), while replacing that `UPDATE` with `DELETE FROM interactions` immediately drops `tokens_this_month` to `0` (`AssertionError: assert 0 == 286`).
