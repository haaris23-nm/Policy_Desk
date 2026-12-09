"""SQLite connection, explicit transactions, and idempotent SQL migrations."""

import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations"


class Database:
    """Thread-safe SQLite wrapper with explicit BEGIN / COMMIT / ROLLBACK sessions."""

    def __init__(self, path: str):
        self.path = path
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            self.path, timeout=30, isolation_level=None, check_same_thread=False
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 5000")
        conn.execute("PRAGMA journal_mode = WAL")
        return conn

    @contextmanager
    def session(self, write: bool = False) -> Iterator[sqlite3.Connection]:
        """Commit if the block succeeds, roll back if it raises."""
        conn = self._connect()
        try:
            # IMMEDIATE takes the write lock now, so two writers cannot deadlock.
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    def migrate(self) -> list[str]:
        """Apply any unapplied *.sql migrations once, returning applied filenames."""
        applied_now: list[str] = []
        with self.session(write=True) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS schema_version (name TEXT PRIMARY KEY)"
            )
            done = {
                row["name"]
                for row in conn.execute("SELECT name FROM schema_version").fetchall()
            }
            for path in sorted(MIGRATIONS.glob("*.sql")):
                if path.name in done:
                    continue
                sql = re.sub(r"--[^\n]*", "", path.read_text(encoding="utf-8"))
                for statement in sql.split(";"):
                    stmt = statement.strip()
                    if stmt:
                        conn.execute(stmt)
                conn.execute(
                    "INSERT INTO schema_version (name) VALUES (?)", (path.name,)
                )
                applied_now.append(path.name)
        return applied_now
