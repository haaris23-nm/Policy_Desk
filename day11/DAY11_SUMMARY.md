# Day 11 Summary — Model Providers & Reliability (`Lab 11`)

## 1. Rebuilt `app/resilience.py` (`scripts.lab start 11`)
- **`day11/app/resilience.py`**:
  - `retry(work, attempts=3, base_delay=0.5, sleep=time.sleep)`: retries only when `ProviderError.retryable` is `True`, using exponential backoff with random jitter (`base_delay * 2 ** (attempt - 1) * random.uniform(0.5, 1.5)`).
  - `CircuitBreaker(failure_threshold=3, reset_seconds=30, clock=time.monotonic)`: thread-safe three-state machine (`closed` → `open` → `half-open` allowing only one trial call) guarded by `threading.Lock`, releasing the lock during the actual `work()` call so other callers fail fast instead of blocking.

## 2. Verification & Degraded-Mode Demo
- `python -m scripts.lab check 11` (`tests/test_providers.py`) → **`12 passed in 0.15s`**
- `python -m pytest` (full suite with rebuilt `app/resilience.py`) → **`136 passed in 53.84s`**
- `ruff check .` → **`All checks passed!`**
- `ruff format --check .` → **`105 files already formatted`**
- `mypy` → **`Success: no issues found in 59 source files`**
- **Degraded-mode test (`LLM_PROVIDER=openai`, `LLM_API_URL=http://127.0.0.1:9/v1/chat/completions`)**:
  - `POST /api/ask` returned `HTTP 200` with `status: "degraded"`, `"The AI service is not available. Closest passages: ..."`, `3` source citations, `input_tokens: 0`, and `output_tokens: 0`.

## 3. Why `GeminiModel` Counts Thinking Tokens (`app/providers.py`)
In `GeminiModel.complete`:
```python
# Thinking tokens are billed as output, so count them too.
output = usage.get("total_output_tokens", estimate_tokens(text))
output += usage.get("total_thought_tokens", 0)
```
Reasoning (`total_thought_tokens`) is not shown in the final answer text, yet Google bills it at the output-token price. Adding `total_thought_tokens` to `output_tokens` keeps `cost_usd` (`app/cost.py`) and `monthly_token_budget` (`app/rag.py`) accurate instead of under-reporting real spend.

## 4. Drill Answers
1. **100 users when the model takes `20` seconds — without vs with a circuit breaker**:
   ```mermaid
   flowchart LR
     U100[100 Users] -->|No breaker| WAIT[All 100 wait 20s-40s+]
     WAIT --> POOL[Thread pool fills -> fast routes stall/timeout]
     U100 -->|With breaker| FIRST3[First 3 fail -> Breaker opens]
     FIRST3 --> FAST[Remaining 97 fail fast in ms -> degraded passages]
     FAST -->|After 30s| TRIAL[Half-open: 1 trial call tests recovery]
   ```
   - **Without a breaker**: Every request hangs for `20s` (or `40s+` with 1 retry), saturating the server's worker thread pool and starving fast endpoints (`/healthz`, `/api/login`, cached hits, `not_found`).
   - **With a breaker (`failure_threshold=3`, `reset_seconds=30`)**: After `3` failures the breaker opens, failing subsequent calls immediately (`retryable=False`) so `RagService` returns `_degraded` passages in milliseconds and keeps the server responsive until a single `half-open` trial succeeds after `30s`.
2. **Where a backup model provider fits & what must be tested first**:
   - Fit a `FallbackModel(primary, backup)` implementing `ChatModel` in `app/providers.py` (wired in `build_model(settings)`), where each provider keeps its own `ResilientModel` (`retry` + `CircuitBreaker`). When the primary fails or its breaker is `open`, `FallbackModel` tries the backup before returning `ProviderError` / `_degraded`.
   - **Must test first**: (a) failover on primary `ProviderError` / open breaker; (b) `scripts.evaluate` golden-case accuracy, citation format (`[n]`), and `NOT_FOUND` adherence on the backup model; (c) per-model cost/token pricing and budget tracking (`Completion.model`); and (d) PII/data-residency policy compliance for the second vendor.
