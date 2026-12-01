# Day 1 Summary

## Completed Steps
1. Created Python virtual environment (`.venv`) and installed `requirements-dev.txt`.
2. Seeded demo data (`python -m scripts.seed` → `Added 5 users and saved 8 documents.`) and trained ticket triage model (`python -m scripts.train_triage` → `macro F1: 0.771`, `PROMOTED to var/model`).
3. Built frontend (`web/dist/main.js`, `web/dist/main.css`) and started `uvicorn app.main:create_app --factory --reload` at `http://127.0.0.1:8000`.
4. Verified `"What is the limit for vendor payments?"` in the live UI and API:
   - `asha@acme.example` (no finance access) → `not_found`: `"I could not find this in the documents you can read. You can raise a ticket."`
   - `farid@acme.example` (finance access) → `answered`: `"A finance manager approves vendor payments up to 500000 rupees. [1]"` with citation `[1] Vendor Payment Controls: Approval limits`.
5. Ran `python -m pytest` → **`136 passed`**.

## Question-to-Answer Path (No Source Files Changed)
1. **Browser form & HTTP call** (`web/src/App.tsx`, `web/src/api.ts`) sends `POST /api/ask` with session cookie and `X-Requested-With: policydesk`.
2. **Gateway middleware** (`app/main.py`) assigns `request_id`, enforces body size (`413`) and CSRF header (`403`), and adds security headers, metrics, and request logs.
3. **Auth, rate limit & validation** (`app/api/ask.py`, `app/api/deps.py`, `app/security.py`) validates JWT cookie/user, checks per-user rate limit, validates `AskInput`, and wires `RagService` via `app/services.py`.
4. **Input cleanup, PII masking & injection check** (`app/rag.py`, `app/guardrails.py`, `app/privacy.py`) cleans whitespace/length, masks PII, and blocks prompt injections (`blocked`).
5. **Access-filtered hybrid search** (`app/rag.py`, `app/repo.py`, `app/retrieval.py`) filters chunks by `tenant_id` and allowed departments in SQL before BM25 + vector RRF ranking; returns `not_found` with no model call when nothing matches.
6. **Cache & token budget** (`app/rag.py`, `app/cache.py`, `app/cost.py`) checks permission-scoped `TTLCache` and monthly token budget.
7. **Model call** (`app/rag.py`, `app/providers.py`, `app/resilience.py`) calls the configured `ChatModel` with retries and circuit breaker.
8. **Output check, audit & UI** (`app/guardrails.py`, `app/rag.py`, `web/src/App.tsx`) verifies canary/HTML/citations, records interaction cost/latency in SQLite, and renders the answer and sources.

### When the AI Model Is Down
- Steps 1–6 and 8 keep working: auth, Gateway checks, rate limits, PII masking, injection blocking, SQL access filtering, BM25 keyword fallback (`vector = []` if embeddings fail), cached answers, `not_found` responses, and `_degraded` passage fallback (`"The AI service is not available. Closest passages: ..."`). Only generating a new natural-language answer for an uncached query requires the chat model.
