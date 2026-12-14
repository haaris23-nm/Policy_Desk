# Day 5 Summary — Architecture, C4 Diagrams & ADRs

## 1. Drill: Exam Results Portal (Huge Read Traffic for 1 Hour)
### C4 Context (Level 1)
```mermaid
flowchart LR
  S[Students] -->|Check results| P[Exam Results Portal]
  E[Exam Office] -->|Publish & verify scores| P
  P --> M[Monitoring / Alerts]
```

### C4 Containers (Level 2)
```mermaid
flowchart LR
  B[Browser] -->|HTTPS| CDN[CDN / Edge Cache]
  CDN -->|Cache miss| API[Stateless Read API Cluster]
  API --> RC[(Read Cache: Redis)]
  API --> RO[(Read Replicas)]
  ADMIN[Admin Publish Service] --> PW[(Primary DB)]
  PW -->|Replication| RO
```

### Two Options & Trade-Offs
| Option | Trade-Off |
| --- | --- |
| **1. Pre-rendered static JSON/HTML on CDN (object storage + signed/short-TTL lookup)** | Handles massive 1-hour read spikes at very low cost with near-zero DB load, **but** requires pre-computing/invalidating per-student artifacts carefully and enforcing strict auth/signed tokens at the edge so one student cannot guess another's URL. |
| **2. Auto-scaled stateless API + Redis cache + DB read replicas** | Supports dynamic auth checks, audit logging, and real-time score corrections easily, **but** costs more for peak provisioning, risks cold-cache stampedes at minute 0, and requires load-testing connection pools before release hour. |

---

## 2. ADR 8 & 2-Minute Defense
- Added [day5/docs/adr/0008-shared-database-with-tenant-isolation.md](docs/adr/0008-shared-database-with-tenant-isolation.md) (**Shared database with tenant isolation, not one database per customer**).
- **Strongest counter-argument ("Why not one database per customer for hard isolation and easier delete/backup?")**:
  - ADR 8 explicitly addresses blast radius and isolation: instead of multiplying migration, backup, and connection-pool overhead across dozens of small pilot tenants (`<= 50` users), all SQL is centralized in `app/repo.py` with mandatory `tenant_id` filtering, covered by automated leak tests (`NFR-SEC-02`, `NFR-AI-07`), and backed by PostgreSQL Row Level Security (`db/postgres/schema_rls.sql`) when moving off SQLite—while defining clear revisit triggers (contractual physical isolation, noisy-neighbor latency, or per-tenant restore SLAs).

---

## 3. Redrawn C4 Diagrams vs `docs/architecture.md`
### Redrawn C4 Context (Level 1) & Containers (Level 2)
```mermaid
flowchart LR
  E[Employee] --> P[PolicyDesk]
  S[Support agent] --> P
  A[Administrator] --> P
  T[AI assistant via MCP] --> P
  P --> M[Model API: Gemini or OpenAI-compatible]
  O[Prometheus Monitoring] --> P
```

```mermaid
flowchart LR
  B[Browser: React] -->|HTTPS JSON| API[Web app: Starlette]
  API --> DB[(SQLite: users, docs, chunks, tickets, logs)]
  W[Worker] --> DB
  API -->|masked question + allowed passages| LLM[Model API]
  API --> ML[Ticket model file]
  PR[Prometheus] -->|/metrics| API
```

### Comparison Notes
- Both Context and Containers match `day1/docs/architecture.md` cleanly: actors (`Employee`, `Support agent`, `Administrator`, `AI assistant using MCP`, `Monitoring`), external `Model API`, and the 5 containers (`Browser: React`, `Web app: Starlette`, `Worker`, `SQLite`, `Ticket model file`) plus `Prometheus`.

---

## 4. Three Architectures for `docs/PRD.md` (No Code Changed)

### Architecture A — Simplest (Single-Box Modular Monolith)
```mermaid
flowchart LR
  B[Browser: React] -->|HTTPS JSON| APP[Starlette + Worker thread/process]
  APP --> SQLITE[(SQLite DB + Local Disk)]
  APP --> ML[Local scikit-learn Triage Model]
  APP -->|HTTPS| LLM[External LLM + Embedding API]
```
- **Cost drivers**: Single small VM + external LLM/embedding tokens.
- **Main failure**: Single server or disk loss takes the whole app down (RPO/RTO depend on snapshot frequency); SQLite write lock contention under concurrent ingest + requests.
- **Security boundary**: Browser ↔ Starlette (cookie JWT + CSRF header); Starlette ↔ external LLM (PII-masked prompts + untrusted doc text).
- **Team skills needed**: Python/Starlette, SQLite, React basics, single-host deployment.

### Architecture B — Balanced (Recommended: 2 Stateless App Instances + Managed PostgreSQL/pgvector + Redis + Worker)
```mermaid
flowchart LR
  B[Browser: React] -->|HTTPS JSON| LB[Load Balancer]
  LB --> API1[Starlette Instance 1]
  LB --> API2[Starlette Instance 2]
  API1 & API2 --> REDIS[(Redis: Cache + Rate Limiter)]
  API1 & API2 --> PG[(Managed PostgreSQL + pgvector + RLS)]
  W[Background Worker] --> PG
  API1 & API2 --> ML[Signed Triage Model Artifact]
  API1 & API2 -->|HTTPS| LLM[External LLM + Embedding API]
  PROM[Prometheus] -->|/metrics| LB
```
- **Cost drivers**: LLM tokens (dominant at scale), 2 small app containers, managed PostgreSQL, Redis, monitoring/backups.
- **Main failure**: Upstream LLM outage/latency spike (mitigated by `CircuitBreaker`, retries, and `_degraded` passage fallback) or Redis unavailability degrading cache/rate limits.
- **Security boundary**: Browser ↔ LB/API (TLS, JWT, CSRF); API ↔ Postgres (parameterized SQL + RLS per `tenant_id`); API ↔ LLM (PII masking, prompt-injection guards, output citation checks).
- **Team skills needed**: Python/Starlette, PostgreSQL + RLS + pgvector indexing, Redis, basic container ops & Prometheus.

### Architecture C — Most Scalable (Multi-Instance Async Services + Dedicated Vector Store + Queue + Object Storage)
```mermaid
flowchart LR
  B[Browser: React] -->|HTTPS| GW[API Gateway / WAF]
  GW --> QAS[Async Query & Agent Service]
  GW --> ADM[Admin & Privacy Service]
  QAS --> REDIS[(Redis Cluster)]
  QAS --> VEC[(Dedicated Vector DB: Qdrant)]
  QAS & ADM --> PG[(PostgreSQL Primary + Read Replicas)]
  ADM --> OBJ[(Object Storage)]
  ADM --> MQ[Managed Queue]
  MQ --> WRK[Autoscaled Ingest Workers]
  WRK --> OBJ & VEC & PG
  QAS -->|Async HTTPS| LLM[Multi-Provider LLM Router]
```
- **Cost drivers**: Dedicated vector cluster, multi-AZ Postgres + replicas, managed queue/gateway, multiple autoscaled compute pools, LLM tokens.
- **Main failure**: Distributed partial failures across queue/vector/DB sync (stale or missing chunks after document updates) and higher operational/debugging complexity.
- **Security boundary**: WAF ↔ Gateway; service-to-service mTLS/IAM; tenant isolation duplicated across Postgres RLS, Qdrant payload filters, and object prefixes; Gateway ↔ external LLMs.
- **Team skills needed**: Distributed systems, async Python, Kubernetes/cloud networking, Qdrant/pgvector tuning, SRE/observability.

### Recommendation & Evidence That Would Change My Mind
- **Recommendation**: Start with **Architecture A** during single-org student/pilot validation (`NFR-PERF-03` baseline: `2.08` burst RPS, `4.17` in-flight calls) and move to **Architecture B** for multi-tenant production (`99.5%` availability target in `NFR-AVL-01`, `RPO 1h / RTO 4h` in `NFR-REL-06`, and multi-server scaling).
- **Evidence that would change my mind to Architecture C**: Vector search exceeds `100 ms` above `5,000` chunks even with `pgvector` HNSW indexes (`NFR-PERF-04`), document ingestion volume saturates worker memory requiring object storage + managed queues, or multiple independent engineering teams block each other in one deployable (`ADR 1`).

---

## 5. Break It on Purpose: Data Must Stay Inside the Company Network
If a new constraint requires **all policy text, questions, embeddings, and logs to stay strictly inside the company network**, these decisions change:
1. **Model & Embedding Providers (`app/providers.py`, `app/embeddings.py`, `docs/architecture.md`)**: Replace external `GeminiModel` / `OpenAICompatibleModel` / `GeminiEmbedder` cloud calls with an internal self-hosted LLM and embedding endpoint (e.g., vLLM / Ollama / internal OpenAI-compatible VPC gateway), or `HashingEmbedder` + local extractive fallback if GPU hosting is unavailable.
2. **Trust Boundaries (`docs/architecture.md`, `docs/threat-model.md`)**: Remove the external `Server -> Model Provider` internet boundary; keep all inference inside the private VPC/on-prem subnet and block outbound internet egress from app/worker containers.
3. **Authentication & Deployment (`docs/PRD.md` scope, `render.yaml`)**: External public PaaS hosting (`render.yaml`) cannot hold internal-only data—deploy on internal company servers/private cloud behind corporate VPN/SSO (moving SSO into scope sooner than v2).
4. **Pricing & Capacity Assumptions (`app/capacity.py`, `scripts/pricing.py`, `docs/PRD.md`)**: Per-token API pricing (`$0.30/$2.50` per million) is replaced by fixed GPU/compute capacity planning (`model_calls_in_flight` and GPU VRAM/throughput become the primary cost driver instead of variable API token bills).
5. **Privacy & Data-Residency Checks (`docs/PRD.md` Open Questions, `app/privacy.py`)**: PII masking (`mask_pii`) remains good defense-in-depth for storage/logs, while external-provider data-processing disclaimers (`docs/privacy-policy-template.md`) no longer apply to third-party LLM APIs.
