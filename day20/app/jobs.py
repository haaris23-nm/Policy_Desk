"""SQLite-backed background job queue with deduplication, backoff, and stale recovery."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.db import Database

STALE_SECONDS = 300


@dataclass(frozen=True)
class Job:
    id: int
    tenant_id: str
    kind: str
    payload: dict[str, Any]
    attempts: int


class JobQueue:
    """Coordinate background work safely across workers via DB transactions."""

    def __init__(self, db: Database, clock: Callable[[], float]) -> None:
        self.db = db
        self.clock = clock

    def enqueue(self, tenant_id: str, kind: str, payload: dict[str, Any]) -> tuple[int, bool]:
        """Queue a job once per tenant and canonical payload; return (job_id, is_new)."""
        payload_json = json.dumps(payload, sort_keys=True)
        dedupe_key = hashlib.sha256(f"{kind}:{payload_json}".encode()).hexdigest()
        with self.db.session(write=True) as conn:
            inserted = conn.execute(
                "INSERT INTO jobs (tenant_id, kind, payload, run_after, dedupe_key) "
                "VALUES (?, ?, ?, 0, ?) "
                "ON CONFLICT (tenant_id, dedupe_key) DO NOTHING",
                (tenant_id, kind, payload_json, dedupe_key),
            ).rowcount
            # A finished or dead job with the same content may run again.
            conn.execute(
                "UPDATE jobs SET status = 'queued', attempts = 0, run_after = 0 "
                "WHERE tenant_id = ? AND dedupe_key = ? AND status IN ('done', 'dead')",
                (tenant_id, dedupe_key),
            )
            row = conn.execute(
                "SELECT id FROM jobs WHERE tenant_id = ? AND dedupe_key = ?",
                (tenant_id, dedupe_key),
            ).fetchone()
        assert row is not None
        return int(row["id"]), bool(inserted)

    def claim(self) -> Job | None:
        """Take one ready job. The write lock stops two workers taking the same one."""
        now = self.clock()
        with self.db.session(write=True) as conn:
            conn.execute(  # a crashed worker's job goes back, or dies if out of attempts
                "UPDATE jobs SET status = CASE WHEN attempts >= max_attempts THEN 'dead' "
                "ELSE 'queued' END WHERE status = 'running' AND locked_at < ?",
                (now - STALE_SECONDS,),
            )
            row = conn.execute(
                "SELECT * FROM jobs WHERE status = 'queued' AND run_after <= ? "
                "ORDER BY id LIMIT 1",
                (now,),
            ).fetchone()
            if row is None:
                return None
            conn.execute(
                "UPDATE jobs SET status = 'running', attempts = attempts + 1, locked_at = ? "
                "WHERE id = ?",
                (now, row["id"]),
            )
        return Job(
            int(row["id"]),
            str(row["tenant_id"]),
            str(row["kind"]),
            json.loads(row["payload"]),
            int(row["attempts"]) + 1,
        )

    def complete(self, job_id: int) -> None:
        """Mark a claimed job as done."""
        with self.db.session(write=True) as conn:
            conn.execute(
                "UPDATE jobs SET status = 'done', last_error = '' WHERE id = ?",
                (job_id,),
            )

    def fail(self, job_id: int, error: str) -> str:
        """Record failure, apply exponential backoff, or mark dead after max attempts."""
        now = self.clock()
        with self.db.session(write=True) as conn:
            row = conn.execute(
                "SELECT attempts, max_attempts FROM jobs WHERE id = ?",
                (job_id,),
            ).fetchone()
            if row is None:
                return "missing"
            attempts = int(row["attempts"])
            max_attempts = int(row["max_attempts"])
            if attempts >= max_attempts:
                new_status = "dead"
                run_after = now
            else:
                new_status = "queued"
                delay = min(300, 10 * (2 ** max(0, attempts - 1)))
                run_after = now + delay
            conn.execute(
                "UPDATE jobs SET status = ?, run_after = ?, last_error = ? WHERE id = ?",
                (new_status, run_after, error[:500], job_id),
            )
        return new_status
