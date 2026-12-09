# Day 7 Summary — Data Model, Tenant Isolation & Tamper-Evident Audit (`Lab 7`)

## 1. Rebuilt `app/db.py` and `app/repo.py` (`scripts.lab start 7`)
- **`day7/app/db.py`**:
  - Implemented `Database(path)` with `MIGRATIONS = Path(__file__).parent / "migrations"`.
  - Explicit transaction management in `session(write=False)`: `BEGIN IMMEDIATE` for writes, `BEGIN` for reads, `COMMIT` on success, `ROLLBACK` on exception, and `close()` in `finally`.
  - Idempotent `migrate()` tracking applied `*.sql` scripts in `schema_version`, executing each migration atomically inside a write session so running twice returns `[]`.
- **`day7/app/repo.py`**:
  - Implemented `add_tenant`, `add_user`, `get_user`, `get_login_row`, `set_login_state`, `list_documents`, `readable_chunks`, `corpus_version`, `add_audit`, and `verify_audit_chain`.
  - Parameterized SQL (`?` placeholders only) everywhere; `_access_filter(user)` filters by `tenant_id` (and `department IN (...)` for non-admins) **in SQL before any ranking**.
  - Tamper-evident `audit_log` hash chain (`SHA-256` linking `prev_hash` + row fields, starting from `"start"`).

## 2. Verification Results
- `python -m scripts.lab check 7` (`tests/test_repo.py`) → **`5 passed in 3.77s`**
- Live DB compatibility on existing `var/policydesk.db` → `migrate() == []`, `verify_audit_chain() == True`
- `ruff check .` → **`All checks passed!`**
- `ruff format --check .` → **`105 files already formatted`**
- `mypy` → **`Success: no issues found in 59 source files`**
- `python -m pytest` → **`136 passed in 69.54s`** on the final rebuilt files before restoring `day1/`
- **PostgreSQL RLS (`db/postgres/`)**: Neither `psql` nor `docker` is installed on this Windows machine, so `db/postgres/schema_rls.sql` and `db/postgres/rls_test.sql` were reviewed rather than executed locally. Together they enable `FORCE ROW LEVEL SECURITY` on `documents`, require `current_setting('app.tenant_id', true)` as non-owner role `policydesk_app` (fail-closed `0` rows when unset), and block cross-tenant `UPDATE`/`INSERT`.

## 3. Drill: Multi-College Learning Platform Isolation Comparison
| Model | One Reason to Choose |
| --- | --- |
| **Shared tables (`tenant_id` + RLS)** | Lowest operational overhead and cost when onboarding many small colleges (`1` migration, `1` pool, easy cross-college analytics where permitted). |
| **One schema per college** | Clean logical namespace separation in a single PostgreSQL cluster, letting you drop/migrate/inspect a college's tables without cross-tenant row mixing. |
| **One database per college** | Hard physical isolation (independent backups, restores, encryption keys, or residency/compliance boundaries for large enterprise colleges). |
