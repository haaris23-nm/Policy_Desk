"""Support tickets with idempotency, triage categorization, and tenant isolation."""

from __future__ import annotations

import json
import secrets
import sqlite3
from collections.abc import Callable

from app import repo
from app.db import Database
from app.domain import Invalid, User
from app.privacy import mask_pii

Classifier = Callable[[str], tuple[str, float]]


class TicketService:
    """Create and list support tickets inside a tenant boundary."""

    def __init__(
        self,
        db: Database,
        clock: Callable[[], float],
        classify: Classifier | None = None,
    ) -> None:
        self.db = db
        self.clock = clock
        self.classify = classify

    def create(self, user: User, title: str, body: str, key: str) -> dict[str, object]:
        """Validate, deduplicate by idempotency key, and store a ticket."""
        with self.db.session(write=True) as conn:
            return self.create_in(conn, user, title, body, key)

    def create_in(
        self,
        conn: sqlite3.Connection,
        user: User,
        title: str,
        body: str,
        key: str,
    ) -> dict[str, object]:
        """Create a ticket inside an existing database transaction."""
        clean_title = mask_pii(title.strip())[0]
        clean_body = mask_pii(body.strip())[0]
        if not (5 <= len(clean_title) <= 80):
            raise Invalid("Ticket title must be between 5 and 80 characters.")
        if not (10 <= len(clean_body) <= 1000):
            raise Invalid("Ticket details must be between 10 and 1000 characters.")

        idempotency_key = key.strip() or secrets.token_hex(12)
        category = "needs_review"
        if self.classify is not None:
            predicted, _ = self.classify(f"{clean_title}\n{clean_body}")
            category = predicted

        ticket_id = "T-" + secrets.token_hex(4)
        now = self.clock()
        inserted = conn.execute(
            "INSERT INTO tickets "
            "(id, tenant_id, user_id, title, body, category, "
            "status, idempotency_key, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, 'open', ?, ?) "
            "ON CONFLICT (tenant_id, user_id, idempotency_key) DO NOTHING",
            (
                ticket_id,
                user.tenant_id,
                user.id,
                clean_title,
                clean_body,
                category,
                idempotency_key,
                now,
            ),
        ).rowcount
        row = conn.execute(
            "SELECT id, title, category, status FROM tickets "
            "WHERE tenant_id = ? AND user_id = ? AND idempotency_key = ?",
            (user.tenant_id, user.id, idempotency_key),
        ).fetchone()
        assert row is not None
        if inserted:
            repo.add_audit(
                conn,
                user.tenant_id,
                user.id,
                "ticket_created",
                json.dumps({"ticket_id": str(row["id"]), "category": str(row["category"])}),
                now,
            )
        return {
            "id": str(row["id"]),
            "title": str(row["title"]),
            "category": str(row["category"]),
            "status": str(row["status"]),
            "created": bool(inserted),
        }

    def list_for(self, user: User) -> list[dict[str, object]]:
        """List tickets visible to this user within their tenant."""
        with self.db.session() as conn:
            if user.role in ("support", "admin"):
                rows = conn.execute(
                    "SELECT id, title, body, category, status, created_at FROM tickets "
                    "WHERE tenant_id = ? ORDER BY created_at DESC",
                    (user.tenant_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, title, body, category, status, created_at FROM tickets "
                    "WHERE tenant_id = ? AND user_id = ? ORDER BY created_at DESC",
                    (user.tenant_id, user.id),
                ).fetchall()
        return [
            {
                "id": str(row["id"]),
                "title": str(row["title"]),
                "body": str(row["body"]),
                "category": str(row["category"]),
                "status": str(row["status"]),
                "created_at": float(row["created_at"]),
            }
            for row in rows
        ]
