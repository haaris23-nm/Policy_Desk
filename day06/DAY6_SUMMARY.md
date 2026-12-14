# Day 6 Summary — SOLID, Ports & Adapters, Twelve-Factor Config (`Lab 6`)

## 1. Rebuilt `app/config.py` and `app/ports.py` (`scripts.lab start 6`)
- **`day6/app/ports.py`**: Defined `typing.Protocol` interfaces `ChatModel` and `Embedder` importing only `typing.Protocol` and `app.domain.Completion` (no web or database dependencies).
- **`day6/app/config.py`**: Defined frozen dataclass `Settings` (`DEV_ONLY_SECRET`, all 20 settings, `is_prod` property) and `load_settings(env)` with fail-early checks:
  - Production (`APP_ENV` = `prod`/`production`) rejects empty, `< 32`-char, or `DEV_ONLY_SECRET` `SECRET_KEY`.
  - Development (`dev`) generates a fresh random `secret_key` via `secrets.token_urlsafe(32)` whenever `SECRET_KEY` is unset.
  - Non-offline `LLM_PROVIDER` or `EMBEDDING_PROVIDER` rejects a missing `LLM_API_KEY` at startup; `openai` also requires `LLM_API_URL`.
  - Also supports `MAX_QUESTION_CHARS` and `MAX_BODY_BYTES` from environment variables.

## 2. Verification Results
- `python -m scripts.lab check 6` → **`4 passed in 0.55s`**
- `python -m pytest` (full suite with rebuilt `config.py` & `ports.py`) → **`136 passed in 98.96s`**
- `ruff check .` → **`All checks passed!`**
- `ruff format --check .` → **`105 files already formatted`**
- `mypy` → **`Success: no issues found in 59 source files`**

## 3. Break It on Purpose (`tests/test_domain.py`)
Replaced the production secret check in `app/config.py` with `if False:` and ran `python -m pytest tests/test_domain.py`:
- Exit code `1`: **`1 failed, 3 passed in 0.33s`** (`FAILED tests/test_domain.py::test_production_refuses_a_weak_secret - Failed: DID NOT RAISE RuntimeError`).
- Restored reference `app/config.py` and `app/ports.py` cleanly afterwards via `python -m scripts.lab restore 6`.

## 4. Drill: Splitting Responsibilities & Extending Without Editing Ticket Rules
- **Splitting a two-responsibility class**: A typical monolithic `TicketHandler` / `OrderManager` that both runs SQL inserts and sends SMTP emails changes for two reasons (database schema vs mail provider). Splitting it into a repository/service (`TicketService`) and a `Notifier` `Protocol` keeps each module single-purpose and testable without a mail server.
- **Where to add email notification without editing `app/tickets.py` rules**:
  - Define a small `Notifier` `Protocol` in `app/ports.py` (and wire it in `app/services.py` as a decorator/wrapper around `TicketService` or after `confirm` in the API/job layer, checking `result["created"]` is `True`).
  - Even better for reliability: enqueue an async notification job in `app/jobs.py` / `app/worker.py` when `created=True` so a slow or failing mail server never blocks ticket confirmation or breaks idempotency.
