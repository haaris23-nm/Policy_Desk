# Day 4 Summary — Capacity, Availability & Pricing (`Lab 4`)

## 1. Rebuilt `app/capacity.py` (`scripts.lab start 4`)
- Implemented frozen dataclass `Load` with all 11 explicit assumptions (`users`, `daily_active_share`, `questions_per_active_user`, `peak_hour_share`, `burst_factor`, `input_tokens`, `output_tokens`, `model_seconds`, `cache_hit_share`, `price_input_per_million`, `price_output_per_million`).
- Implemented pure functions `estimate(load)` (including Little's law: `model_calls_in_flight = burst * (1 - cache_hit_share) * model_seconds`) and `price_per_user(model_month, fixed_month, users, gross_margin)`.
- **Checks passed**:
  - `python -m scripts.lab check 4` → `3 passed in 0.16s`
  - `ruff check .` → `All checks passed!`
  - `ruff format --check .` → `105 files already formatted`
  - `mypy` → `Success: no issues found in 59 source files`
  - `python -m pytest` → `136 passed in 96.12s`

## 2. Capacity Estimates & 100,000-User Drill
| Scenario | Questions/day | Avg RPS | Peak RPS | Burst RPS | In-flight Calls | Model $/day | Model $/month |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Base (`10,000` users, `3000`/`500` tokens, `0%` cache)** | `10,000.00` | `0.12` | `0.42` | `2.08` | `4.17` | `$21.50` | `$645.00` |
| **Short context + `30%` cache (`10,000` users, `900`/`150` tokens)** | `10,000.00` | `0.12` | `0.42` | `2.08` | `2.92` | `$4.51` | `$135.45` |
| **10x scale (`100,000` users, `3000`/`500` tokens, `0%` cache)** | `100,000.00` | `1.16` | `4.17` | `20.83` | `41.67` | `$215.00` | `$6,450.00` |

- **Which number changes the bill most (`tokens`, `cache hits`, or `users`)?**
  - **Users** scales linearly (`10x` users = `10x` model bill, `$645` → `$6,450/mo`), whereas **tokens per call** (`3000/500` → `900/150` cuts model cost by `70%`: `$645` → `$193.50/mo`) and **cache hits** (`0%` → `30%` cuts another `30%` off the remaining calls: `$193.50` → `$135.45/mo`). Together, shorter context (`-70%`) + `30%` cache (`-30%`) multiply to a **`79%` reduction** (`$645.00` → `$135.45`), making **context token size** the largest controllable cost lever per user and **users** the largest absolute scale multiplier.

## 3. Pricing Script (`day4/scripts/pricing.py`)
- Formula: `cost_per_user = (model_month + fixed_month) / users`, `price_per_user = cost_per_user / (1 - gross_margin)`.
- **Default fixed cost (`$600/month`, `10,000` users, `70%` margin)**:
  - `long context, no cache`: `$645.00` model/mo, `$0.1245` cost/user, `$0.4150` price/user
  - `short context`: `$193.50` model/mo, `$0.0794` cost/user, `$0.2645` price/user
  - `short context + 30% cache`: `$135.45` model/mo, `$0.0735` cost/user, `$0.2451` price/user
- **Custom HA fixed cost (`$850/month`: 2 app servers `$200` + managed PostgreSQL `$250` + Redis `$60` + backups `$90` + monitoring `$150` + support tools `$100`)**:
  - `long context, no cache`: `$645.00` model/mo, `$0.1495` cost/user, `$0.4983` price/user
  - `short context`: `$193.50` model/mo, `$0.1043` cost/user, `$0.3478` price/user
  - `short context + 30% cache`: `$135.45` model/mo, `$0.0985` cost/user, `$0.3285` price/user

## 4. Break It on Purpose (`--users 100000`) & Architecture Choice
At `100,000` users (`20.83` burst RPS and `41.67` model calls in flight, `$6,450/mo`), per `docs/architecture.md` (*Ten times the load: change in this order*):
1. First move search from an in-process SQLite scan to **PostgreSQL with pgvector (or Qdrant)** once search exceeds `100 ms` or `5,000` chunks.
2. Second, to run multiple servers cleanly, move shared state to **PostgreSQL** and move the **rate limiter and TTL cache to Redis** (replacing SQLite + per-process memory).
3. Third, because `41.67` concurrent blocking model calls exceed a small sync worker thread pool, switch to an **async model client** and scale out behind a load balancer.

## 5. Defend (Interview Answer & Proof)
> At our `10,000`-user baseline, burst traffic is about `2.08` requests per second with `4.17` model calls in flight (`Little's law`: `2.08 * 1.0 * 2.0s`). One small server easily handles that concurrency, so we start simple, and only move to two servers behind a shared PostgreSQL database and Redis when availability (`99.5%`, ~3.6 hours/month downtime budget) requires zero-single-point-of-failure uptime—then verify the numbers with a real load test rather than guessing.
>
> **Proof from today**: `python -m scripts.capacity` measured `burst_per_second = 2.08` and `model_calls_in_flight = 4.17` (`3` unit tests in `tests/test_capacity.py` and all `136` pytest tests passing).
