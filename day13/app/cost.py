"""Token pricing and monthly per-tenant budget tracking."""

import sqlite3
from datetime import UTC, datetime

from app.config import Settings


def cost_usd(input_tokens: int, output_tokens: int, settings: Settings) -> float:
    """Calculate estimated USD spend from token counts and configured per-million rates."""
    return (
        input_tokens * settings.price_input_per_million
        + output_tokens * settings.price_output_per_million
    ) / 1_000_000


def month_start(now: float) -> float:
    """Return the UTC Unix timestamp for the first second of the current month."""
    dt = datetime.fromtimestamp(now, tz=UTC)
    return dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0).timestamp()


def tokens_this_month(conn: sqlite3.Connection, tenant_id: str, now: float) -> int:
    """Sum input and output tokens recorded for tenant_id since the start of the month."""
    row = conn.execute(
        "SELECT COALESCE(SUM(input_tokens + output_tokens), 0) "
        "FROM interactions WHERE tenant_id = ? AND created_at >= ?",
        (tenant_id, month_start(now)),
    ).fetchone()
    return int(row[0])
