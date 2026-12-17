# Day 13 Summary — Answer Service: RAG, Cache & Budget (`Lab 13`)

## 1. Rebuilt `app/cache.py`, `app/cost.py`, and `app/rag.py` (`scripts.lab start 13`)
- **`day13/app/cache.py`**:
  - `cache_key(*parts)` hashes JSON-serialized key components with SHA-256.
  - `TTLCache(ttl_seconds, max_items=1000, clock=time.monotonic)` provides a thread-safe (`threading.Lock`) `OrderedDict` cache with TTL expiration and bounded FIFO/LRU eviction.
- **`day13/app/cost.py`**:
  - `cost_usd(input_tokens, output_tokens, settings)`, `month_start(now)` (UTC month boundary), and `tokens_this_month(conn, tenant_id, now)`.
- **`day13/app/rag.py`**:
  - `RagService` executes the ordered pipeline: `check_question` → `mask_pii` → `looks_like_injection` (`blocked`) → access-filtered `find` (`not_found` with zero model calls when empty) → permission- and version-scoped `TTLCache` lookup → `monthly_token_budget` gate (`degraded`) → `model.complete` (`degraded` on `ProviderError`) → `check_answer` (`answered` cached, `not_found`, or `degraded`) → `_record` latency/tokens/cost in `interactions`.

## 2. Verification & Repeat-Question Cache Demo
- `python -m scripts.lab check 13` (`tests/test_rag.py`) → **`13 passed in 14.44s`**
- `python -m pytest` (full suite with rebuilt `cache.py`, `cost.py`, `rag.py`) → **`136 passed in 81.44s`**
- `ruff check .` → **`All checks passed!`**
- `ruff format --check .` → **`105 files already formatted`**
- `mypy` → **`Success: no issues found in 59 source files`**
- **Asking the same question twice (`POST /api/ask`)**:
  - Call 1: `status="answered"`, `cached=False`, `input_tokens=268`
  - Call 2: `status="answered"`, `cached=True`, `input_tokens=0`

## 3. Break It on Purpose (`tests/test_rag.py`)
Removed `user.tenant_id`, `user.role == "admin"`, and `sorted(user.readable_departments())` from `cache_key(...)` in `RagService._answer` and ran `python -m pytest tests/test_rag.py`:
- Exit code `1`: **`1 failed, 12 passed`** (`FAILED tests/test_rag.py::test_cache_is_not_shared_across_access_groups`).
- Restored `day01/` cleanly via `python -m scripts.lab restore 13`.

## 4. Drill Answers
1. **A user's department changes at noon. Which cache entries could be wrong? Check the key.**
   - Look at `cache_key`: `(user.tenant_id, user.role == "admin", sorted(user.readable_departments()), question.lower(), version, PROMPT_VERSION, self.model.name)`.
   - Because `user_from_token` reloads the user's current `departments` and `role` from SQLite on every request and both are hashed into `cache_key`, the user's new department list generates a **brand-new cache key** immediately at noon. None of the old cache entries match the new department set, so **zero** wrong or unauthorized cached answers are served (stale keys for the old department tuple simply expire unused after `300s`).
2. **Multi-college platform: what else must join the cache key?**
   - Alongside `college_id` (`tenant_id`), `role`, `corpus_version`, `PROMPT_VERSION`, and `model.name`, include any permission or variant dimensions that change what documents or output a student/staff member sees: enrolled courses/sections/programs, campus/branch ID, academic term/year, user role/tier (`student` vs `faculty` vs `admin`), embedder model name, and response language/locale.
