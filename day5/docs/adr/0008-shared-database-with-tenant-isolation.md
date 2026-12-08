# ADR 8: Shared database with tenant isolation, not one database per customer
Status: accepted

## Context
PolicyDesk serves multiple organisations (`acme`, `globex`, and future customers) on a small team budget (`NFR-SEC-02`, `NFR-COST-02`). Data must never cross organisations, while schema migrations (`NFR-MNT-02`), backups (`NFR-REL-06`), and operational cost must stay manageable for a single team.

## Options
One SQLite/PostgreSQL database per customer; one shared database with `tenant_id` filtering in every query (and PostgreSQL Row Level Security at scale); separate physical clusters per customer.

## Decision
Use one shared database where every business table carries `tenant_id`, every repository query filters by `tenant_id`, automated cross-tenant tests enforce isolation (`NFR-SEC-02`), and `db/postgres/schema_rls.sql` adds database-level Row Level Security when moving to PostgreSQL.

## Consequences
One schema migration, one backup schedule, one connection pool, and low per-customer fixed cost—making small pilot organisations (`<= 50` users) economically viable. The strongest risk of rejecting per-customer databases is blast radius: a missing `WHERE tenant_id = ?` filter could expose another customer's rows. We mitigate this by centralizing all SQL in `app/repo.py`, enforcing `AGENTS.md` query rules, running automated cross-tenant tests (`test_one_organisation_never_sees_another`, `test_the_gate_blocks_a_leak`), and enabling PostgreSQL RLS before multi-server production.

## Revisit when
An enterprise customer contract legally requires physical database or key-per-tenant isolation, noisy-neighbor traffic from one large tenant hurts others' p95 latency, or per-tenant export/purge/restore SLAs require independent backup lifecycles.
