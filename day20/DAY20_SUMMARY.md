# Day 20 — Scalability and Performance

## Objectives Completed
1. **Drill Analysis**:
   - **Designing for 100,000 users (change one box at a time, with concrete triggers)**:
     1. *In-process Python vector scan -> PostgreSQL + `pgvector`*: **Trigger** when semantic search exceeds `100 ms` or corpus size passes `~5,000` chunks.
     2. *Single SQLite database + in-process memory cache/rate limiter -> PostgreSQL + Redis*: **Trigger** as soon as a second app instance is needed (SQLite write-lock contention and per-process cache/rate-limit state cannot be shared across processes).
     3. *Blocking worker thread pool -> Async model HTTP client + multiple app instances behind a load balancer*: **Trigger** when threads sit idle waiting on remote LLM calls (Little's Law: `40 threads / ~0.82s` caps one process near `~45 req/s`).
     4. *Synchronous upload handling -> Object storage + background job queue (`jobs` / dedicated workers)*: **Trigger** for large document uploads and bulk re-indexing so web handlers return `202` immediately without timing out.
     5. *Single deployable monolith -> Managed container platform (then Kubernetes if needed)*: **Trigger** only when multiple independent teams, release cadences, or burst-scaling profiles justify the operational overhead.
   - **Where a user can see stale data after adding caches and replicas**:
     - *Answer cache (`TTLCache` / Redis)*: Updated or newly uploaded documents (`corpus_version` / TTL lag up to `300s`) may still serve pre-edit answers until invalidated or bumped.
     - *Read replicas*: Replication lag after a write (raising a ticket, updating permissions/departments, or erasing user data on `/api/me/data`) can make a subsequent read on a replica briefly return old rows or miss a newly created ticket unless read-your-writes goes to primary.
     - *Client / CDN / stale-job windows*: Browser in-memory React state (`useState`) until refreshed, or background ingestion lag between `202 Accepted` and worker completion (`jobs` queue).

2. **Lab 20 (`python -m scripts.lab start 20`) & Rebuilt Modules**:
   - Rebuilt [`app/jobs.py`](app/jobs.py):
     - `STALE_SECONDS = 300`, `Job` frozen dataclass, and `JobQueue` (`enqueue`, `claim`, `complete`, `fail`).
     - Deduplicates queued/active jobs atomically via `ON CONFLICT (tenant_id, dedupe_key) DO NOTHING` while allowing completed/dead jobs with identical payload to be re-queued.
     - Reclaims crashed workers' jobs stuck in `'running'` past `STALE_SECONDS` (marking them `'dead'` if out of attempts), claims queued rows transactionally, and applies exponential backoff (`10s`, `20s`, capped at `300s`) until `max_attempts` (`3`) -> `'dead'`.
   - Rebuilt [`app/worker.py`](app/worker.py):
     - `handle(services, job)` processes `"ingest"` jobs via `ingest_document(...)` and raises `ValueError` on unknown job kinds.
     - `run_once(services, queue)` catches exceptions safely so one bad job records failure (`type(error).__name__`) without crashing the worker, logs structured `job done` / `job failed` events, and drives `main()`.

3. **Local Load Test (`scripts.load_test`, localhost temporary instance on port `8001` with `OFFLINE_DELAY_MS=800`)**:
   - **Unique questions (`requests 300, concurrency 100, unique=True`)**:
     - `throughput 33.6 per second` | `p50 2631 ms` | `p95 3302 ms` | `p99 3800 ms` | `status codes {200: 300}` | `FAIL (errors 0, p95 target 3000 ms)`
   - **Repeated cached question (`requests 300, concurrency 100, unique=False`)**:
     - `throughput 48.2 per second` | `p50 1433 ms` | `p95 2600 ms` | `p99 3823 ms` | `status codes {200: 300}` | `PASS`
   - **Explanation (three sentences)**:
     Each unique `/api/ask` request holds one of the single server process's 40 blocking worker threads for at least the 800 ms simulated model delay plus SQLite/embedding work, capping throughput at `33.6 req/s` with zero HTTP errors (`300/300` HTTP `200`). Pushing concurrency to `100` under Little's Law forces roughly `60` excess requests to wait in line, pushing unique `p95` latency to `3,302 ms` (above the `3,000 ms` target). Reusing the same question drops `p95` to `2,600 ms` (`48.2 req/s`, `PASS`) because responses hit `TTLCache` and skip the 800 ms model call once the initial concurrent wave populates the cache.

4. **Verification**:
   - `python -m ruff check app/jobs.py app/worker.py`: `All checks passed!`.
   - `python -m mypy app/jobs.py app/worker.py`: `Success: no issues found in 2 source files`.
   - `python -m scripts.lab check 20`: `4 passed in 5.42s`.
   - Full suite `python -m pytest` (with rebuilt `app/jobs.py` and `app/worker.py`): `136 passed in 43.76s`.
   - Restored [`day01/`](../day01/) cleanly via `python -m scripts.lab restore 20`.
