# Day 14 Summary — A Secure Web API (`Lab 14`)

## 1. Rebuilt `app/ratelimit.py` and `app/main.py` (`scripts.lab start 14`)
- **`day14/app/ratelimit.py`**:
  - Thread-safe token-bucket `RateLimiter(per_minute, clock=time.monotonic)` returning `0` when allowed or whole wait seconds (`Retry-After`) when exhausted, pruning idle keys once `len(_buckets) > 10_000`.
- **`day14/app/main.py`**:
  - `Gateway(BaseHTTPMiddleware)`: assigns per-request `request_id` (`X-Request-ID`), enforces `max_body_bytes` (`413`) and CSRF `X-Requested-With: policydesk` (`403`), catches unhandled exceptions into safe `500` JSON without internal details, collapses unknown paths to `"other"` in Prometheus counters, logs structured request metadata (no questions/passwords), and adds `SECURITY_HEADERS` (`CSP`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy`), `Cache-Control: no-store` on `/api/*`, and `Strict-Transport-Security` in production.
  - `discover_routes()` loads routes dynamically from `app.api.*`, and `create_app(services)` wires `Starlette` + `handle_app_error` (`Retry-After` on `RateLimited`) + static UI from `web/dist`.

## 2. Verification & Bad-Request Matrix
- `python -m scripts.lab check 14` (`tests/test_api.py`) → **`23 passed in 29.77s`**
- `python -m pytest` (full suite with rebuilt `ratelimit.py` & `main.py`) → **`136 passed in 41.73s`**
- `ruff check .` → **`All checks passed!`**
- `ruff format --check .` → **`105 files already formatted`**
- `mypy` → **`Success: no issues found in 59 source files`**
- **Bad-request live probe results**:
  - Unauthenticated (`GET /api/me`) → **`401`** (`{"error": {"code": "not_signed_in", "message": "Please sign in.", "request_id": "..."}}`)
  - Cross-site / missing `X-Requested-With` (`POST /api/ask`) → **`403`** (`{"error": {"code": "csrf_check", "message": "Missing X-Requested-With header.", "request_id": "..."}}`)
  - Wrong role (`GET /api/admin/ops` as `asha`) → **`403`** (`{"error": {"code": "forbidden", "message": "Your role is not allowed to do this.", "request_id": "..."}}`)
  - Invalid body (`POST /api/ask` `{"question": ""}`) → **`422`** (`{"error": {"code": "invalid_input", "message": "Please type a question.", "request_id": "..."}}`)
  - Oversized payload (`70,000` bytes) → **`413`**
  - Rate limit exceeded → **`429`** with `Retry-After: 60` and `rate_limited` JSON error + `Content-Security-Policy` headers on every response.

## 3. Drill Answers
1. **HTTP status codes by failure type**:
   - **Not signed in**: `401` (`AuthError`, `not_signed_in`)
   - **Wrong role**: `403` (`Forbidden`, `forbidden`)
   - **Bad input**: `422` (`Invalid`, `invalid_input`; `413` when body exceeds `max_body_bytes`)
   - **Too many requests**: `429` (`RateLimited`, `rate_limited`, plus `Retry-After`)
   - **Model failure**: `502` (`ProviderError`, `provider_error`, when surfaced directly; `RagService` catches it and degrades gracefully with `200` `status="degraded"`)
2. **How to version the API without breaking old clients**:
   - Mount additive, non-breaking versions under URL prefixes (`/api/v1/...`, `/api/v2/...`) or a negotiated `API-Version` header while keeping existing routes and fields intact behind shared domain services (`app/services.py`). Announce retirements with `Deprecation` and `Sunset` response headers, track remaining traffic per route in metrics, and retire old versions only after client traffic drops to zero.
