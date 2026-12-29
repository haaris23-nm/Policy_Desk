"""User data export, erasure, and retention purging."""

from __future__ import annotations

from app import repo
from app.db import Database
from app.domain import User

ERASED = "[erased]"


def export_user_data(db: Database, user: User) -> dict[str, object]:
    """Return all personal data PolicyDesk holds for this user, excluding credentials."""
    with db.session() as conn:
        questions = conn.execute(
            "SELECT id, question_masked, status, created_at FROM interactions "
            "WHERE tenant_id = ? AND user_id = ? ORDER BY created_at",
            (user.tenant_id, user.id),
        ).fetchall()
        tickets = conn.execute(
            "SELECT id, title, body, category, status, created_at FROM tickets "
            "WHERE tenant_id = ? AND user_id = ? ORDER BY created_at",
            (user.tenant_id, user.id),
        ).fetchall()
        feedback = conn.execute(
            "SELECT interaction_id, rating, created_at FROM feedback "
            "WHERE user_id = ? ORDER BY created_at",
            (user.id,),
        ).fetchall()
    return {
        "profile": {
            "id": user.id,
            "tenant_id": user.tenant_id,
            "email": user.email,
            "role": user.role,
            "departments": sorted(user.departments),
        },
        "questions": [dict(row) for row in questions],
        "tickets": [dict(row) for row in tickets],
        "feedback": [dict(row) for row in feedback],
    }


def erase_user_data(db: Database, user: User, now: float) -> dict[str, int]:
    """Remove the person's text. Token counts stay, so budgets cannot be reset."""
    with db.session(write=True) as conn:
        feedback = conn.execute(
            "DELETE FROM feedback WHERE user_id = ?",
            (user.id,),
        ).rowcount
        questions = conn.execute(
            "UPDATE interactions SET question_masked = ?, user_id = ? "
            "WHERE tenant_id = ? AND user_id = ?",
            (ERASED, ERASED, user.tenant_id, user.id),
        ).rowcount
        tickets = conn.execute(
            "UPDATE tickets SET title = ?, body = ? "
            "WHERE tenant_id = ? AND user_id = ? AND (title != ? OR body != ?)",
            (ERASED, ERASED, user.tenant_id, user.id, ERASED, ERASED),
        ).rowcount
        conn.execute(
            "DELETE FROM pending_actions WHERE tenant_id = ? AND user_id = ?",
            (user.tenant_id, user.id),
        )
        # The audit log keeps ids and actions only, never the erased text.
        repo.add_audit(conn, user.tenant_id, user.id, "data_erased", "", now)
    return {"questions": questions, "feedback": feedback, "tickets": tickets}


def purge_old_text(db: Database, keep_days: int, now: float) -> int:
    """Erase question text older than the retention window while preserving token counts."""
    cutoff = now - keep_days * 86_400
    with db.session(write=True) as conn:
        updated = conn.execute(
            "UPDATE interactions SET question_masked = ? "
            "WHERE created_at < ? AND question_masked != ?",
            (ERASED, cutoff, ERASED),
        ).rowcount
    return int(updated)
