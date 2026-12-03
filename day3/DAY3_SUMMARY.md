# Day 3 Summary — PRD Rewrite, Traceability & FR Test Review

## 1. PRD Changes (`day3/docs/PRD.md`)
- Rewrote `## Main user story` (plus its Acceptance criteria) in fresh, plain wording.
- Rewrote **FR-03** and **FR-05** in fresh wording while keeping all **57** requirement IDs (`FR-01`–`FR-15` and all `NFR-*` IDs) intact.
- **No application or test code was modified.**

## 2. Traceability Proof (`python -m scripts.trace_matrix`)
- **With rewritten Day 3 PRD** (exit code `0`):
  ```text
  57 requirements, 50 with automated tests, 7 proven another way
  missing tests: none
  tests naming unknown requirements: none
  ```
- **Break it on purpose** (temporarily added `| FR-16 | Send a weekly report | Could | Test |`, exit code `1`, then removed):
  ```text
  58 requirements, 50 with automated tests, 7 proven another way
  missing tests: FR-16
  tests naming unknown requirements: none
  ```

## 3. Functional Requirements Review (FR-01 to FR-15)
All 15 functional requirements have `Proof = Test` and can be proven by automated tests. Below is what is currently proven and what negative cases (wrong user, repeat request, service down) are still missing.

| ID | Provable by Test? | Current Test Input & Expected Result | Missing Negative Cases |
| --- | --- | --- | --- |
| **FR-01** | Yes | Valid `asha` login sets `HttpOnly`/`SameSite=Strict` cookie; logout yields `401`; wrong password vs unknown email share one `AuthError`; expired/bad JWT fails. | Repeat login rate-limit (`429`), deleted/disabled user token, DB unavailable (`500`). |
| **FR-02** | Yes | `asha` cannot list/retrieve `vendor-payments`; `farid` can; `admin` sees whole org; MCP/agent/RAG enforce department/tenant filter. | `acme` admin vs `globex` docs check, DB unavailable on `/api/documents`. |
| **FR-03** | Yes | `asha` asks leave question (`test_api.py`, `test_rag.py`) → `status="answered"`, `"24 days"` in text, citation to `leave-policy` (`Leave Policy`). | Unauthenticated `/api/ask` (`401`), repeat `/api/ask` HTTP cache hit, AI/embedder down via `/api/ask` returning `degraded`. |
| **FR-04** | Yes | `asha` asks `"What is the capital of France?"` → `status="not_found"`, `model.calls == []`. | Unauthenticated unrelated query, repeat unrelated query, embedder down still returning `not_found` with `0` model calls. |
| **FR-05** | Yes | Ticket request returns `needs_approval`; confirm creates `1` ticket; second `AgentService.confirm` raises `NotFound`; same idempotency key returns `created=False`. | Wrong user / repeat `POST /api/agent/confirm` over HTTP (`404`), AI model down on `POST /api/agent`. |
| **FR-06** | Yes | `"VPN keeps disconnecting"` → `"it"`, `"Water leaking..."` → `"facilities"`, `"hello there"` → `"needs_review"`. | Blank/punctuation-only text, repeat prediction consistency, missing/corrupt model fallback on `POST /api/tickets`. |
| **FR-07** | Yes | `ingest_document` returns `"created"`, repeat identical text returns `"unchanged"`, changed text returns `"updated"` (`version=2`). | Non-admin / repeat identical `POST /api/documents` HTTP check, embedder down rolling back partial document writes. |
| **FR-08** | Yes | `farid` rating `asha`'s answer → `404`; `asha` rating `1` → `200`; rating `5` → `422`. | Unauthenticated (`401`), repeat rating updating `1` to `-1`, nonexistent `interaction_id` (`404`). |
| **FR-09** | Yes | `asha` creates ticket → `farid` sees `[]`, `sunita` sees `1`, `gita` sees `[]` (`TicketService.list_for`). | HTTP `GET /api/tickets` checks for `farid`/`sunita`/`gita`/`401`, repeat-ticket listing order. |
| **FR-10** | Yes | `admin` `GET /api/admin/audit` shows `chain_intact=True` and excludes `u-gita`; DB tamper flips `verify_audit_chain` to `False`. | Non-admin HTTP `403` marked to `FR-10`, tampered `chain_intact=False` verified over HTTP `/api/admin/audit`. |
| **FR-11** | Yes | MCP `list_tools` exposes only `{"search_documents", "list_my_tickets"}`; `asha` `search_documents` returns `"24 days"`. | Calling unknown/write MCP tool fails, cross-tenant `list_my_tickets` isolation, embedder down during MCP search. |
| **FR-12** | Yes | `asha` `GET /api/me/data` returns own profile, `1` question, `1` ticket, `1` feedback, and no `"password"`. | Wrong user (`farid` never sees `asha` rows), unauthenticated (`401`), repeat export after erasure. |
| **FR-13** | Yes | `asha` `DELETE /api/me/data` returns `{"questions": 1, "feedback": 1, "tickets": 1}`, replaces text with `[ERASED]`, keeps token count. | Wrong user isolation (`farid` data untouched), repeat `DELETE /api/me/data` idempotency, unauthenticated (`401`). |
| **FR-14** | Yes | `admin` `POST /api/admin/ingest-jobs` returns `202` (`"queued"`), `run_once` finishes (`"done"`), `rag.find` finds doc. | Non-admin (`403`) & cross-tenant `job_id` (`404`), repeat identical HTTP job upload, embedder down marking job retry/failed. |
| **FR-15** | Yes | After `asha` asks leave question, `admin` `GET /api/admin/ops` shows `answers_24h={"answered": 1}`, `tokens_month > 0`, `audit_chain_intact=True`. | Non-admin (`403`) & cross-tenant isolation, AI model down reporting `circuit="open"`, empty-DB zero baseline. |

## 4. Proposed Additions (Awaiting Approval — No Code Changed)
| Target File | Proposed Test Cases | Covers Missing Gaps |
| --- | --- | --- |
| `tests/test_api.py` | Add HTTP tests for repeat `/api/ask` cache hit, degraded `/api/ask` when model is down, repeat `/api/agent/confirm` (`404`), wrong-user `/api/agent/confirm` (`404`), repeat `/api/feedback` vote update, and `GET /api/tickets` per role. | FR-03, FR-05, FR-08, FR-09 |
| `tests/test_security.py` | Add HTTP `/api/login` rate-limit (`429`) and deleted-user token rejection test. | FR-01 |
| `tests/test_privacy.py` | Add cross-user export/erase isolation check and repeat `DELETE /api/me/data` idempotency test. | FR-12, FR-13 |
| `tests/test_jobs.py` | Add non-admin `403`, cross-tenant job `404`, and embedder-failure job status test. | FR-14 |
| `tests/test_ops.py` | Add open-circuit reporting check on `/api/admin/ops` when model fails 3 times and tenant isolation check. | FR-15 |
| `tests/test_mcp.py` | Add disallowed-tool call failure test and `list_my_tickets` tenant isolation test. | FR-11 |
