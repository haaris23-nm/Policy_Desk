# Day 17 — MCP: Let AI Tools Use Your System

## Objectives Completed
1. **Drill Analysis**:
   - **Serving 500 staff from one shared MCP server (what must change)**:
     1. *Transport & hosting*: Move from local `stdio` subprocesses (`MCP_USER_EMAIL` env var) to a remote network transport (Streamable HTTP / SSE) behind TLS.
     2. *Real per-user authentication & identity*: Replace the static configured `MCP_USER_EMAIL` with per-request bearer/OAuth tokens validated on every call so the server derives the caller `User` (`tenant_id`, `role`, `departments`) from verified auth rather than an editable config file.
     3. *Concurrency, pooling & rate limits*: Make the server stateless/multi-worker friendly, use PostgreSQL (`FOR UPDATE` / pooled connections instead of local SQLite), add per-user rate limits, structured request/audit logging (still keeping stdout untouched if supporting stdio), and isolate/per-request cache keys by `tenant_id` + readable departments.
   - **Which tool would be dangerous if document text could trigger it?**:
     - Any **write or state-changing tool** (e.g., `create_ticket`, or a deletion/approval tool if exposed) would be dangerous if indirect prompt injection inside a document triggered it automatically—creating spam tickets, exfiltrating private context into ticket fields, or altering state without user intent. Even on read-only tools, `search_documents` is safer only because `rag.find()` enforces department/tenant ACLs and filters `looks_like_injection(...)`, and `list_my_tickets` exposes only tickets visible to that single authenticated user without accepting arbitrary parameters.

2. **Lab 17 (`python -m scripts.lab start 17`) & Rebuilt `app/mcp_server.py`**:
   - Rebuilt [`app/mcp_server.py`](app/mcp_server.py) for `mcp` `2.3.0` (`mcp.server.mcpserver.MCPServer`).
   - `build_server(services, user)` registers two read-only `@server.tool()` handlers:
     - `search_documents(query: str) -> str`: searches via `services.rag.find(user, query[:500])` preserving `user`'s tenant/department rights.
     - `list_my_tickets() -> str`: lists tickets via `TicketService(services.db, services.clock).list_for(user)`.
   - `main()` loads `.env`, builds `Services`, resolves `MCP_USER_EMAIL` via `repo.get_login_row(conn, email)` (exiting if missing), and runs `stdio` transport without writing logs to `stdout`.

3. **Verification & Break-It Test**:
   - `python -m scripts.lab check 17`: `2 passed in 10.86s`.
   - `python -m ruff check app/mcp_server.py`: `All checks passed!`.
   - `python -m mypy app/mcp_server.py`: `Success: no issues found in 1 source file`.
   - `python -m scripts.mcp_check`:
     - `tools: search_documents, list_my_tickets`
     - `Leave Policy / Annual leave: Every employee gets 24 days of paid annual leave in a calendar year. Annual leave is added`
   - Full suite `python -m pytest` (with rebuilt `app/mcp_server.py`): `136 passed in 58.58s`.
   - **Break-it-on-purpose** (renamed `list_my_tickets` -> `delete_all_tickets`): `pytest tests/test_mcp.py` -> `1 failed, 1 passed in 6.30s` (`test_only_read_tools_are_offered` failed).
   - Restored [`day01/`](../day01/) cleanly via `python -m scripts.lab restore 17`.
