"""Idempotent document ingestion: validate, chunk, embed outside DB lock, and store."""

import hashlib
import json
import re

from app import repo
from app.chunking import chunk_document
from app.db import Database
from app.domain import Invalid
from app.ports import Embedder

SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")


def parse_front_matter(raw: str) -> tuple[dict[str, str], str]:
    """Parse YAML-like key: value front matter between '---' lines and return (meta, body)."""
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        raise Invalid("Document header is missing.")
    end_idx = next(
        (idx for idx in range(1, len(lines)) if lines[idx].strip() == "---"),
        None,
    )
    if end_idx is None:
        raise Invalid("Document header is not closed.")
    meta: dict[str, str] = {}
    for line in lines[1:end_idx]:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip().lower()] = value.strip()
    if not meta.get("title") or not meta.get("department"):
        raise Invalid("Document header must include title and department.")
    body = "\n".join(lines[end_idx + 1 :]).strip()
    return meta, body


def ingest_document(
    db: Database,
    embedder: Embedder,
    tenant_id: str,
    actor_id: str,
    doc_id: str,
    title: str,
    department: str,
    body: str,
    now: float,
) -> str:
    """Return 'created', 'updated' or 'unchanged'."""
    if not SAFE_ID.match(doc_id) or not title.strip() or not SAFE_ID.match(department):
        raise Invalid("Check the document id, title and department.")
    pieces = chunk_document(body)
    if not pieces:
        raise Invalid("The document has no text.")
    digest = hashlib.sha256(
        json.dumps([title, department, body, embedder.name]).encode("utf-8")
    ).hexdigest()

    with db.session() as conn:
        old = conn.execute(
            "SELECT content_hash, version FROM documents WHERE tenant_id = ? AND id = ?",
            (tenant_id, doc_id),
        ).fetchone()
    if old and old["content_hash"] == digest:
        return "unchanged"

    # Slow work (calling the embedding service) happens outside the transaction.
    vectors = embedder.embed([f"{title}. {s}. {t}" for s, t in pieces], "document")

    with db.session(write=True) as conn:
        conn.execute(
            "DELETE FROM documents WHERE tenant_id = ? AND id = ?",
            (tenant_id, doc_id),
        )  # old chunks go with it (ON DELETE CASCADE)
        conn.execute(
            "INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                tenant_id,
                doc_id,
                title,
                department,
                old["version"] + 1 if old else 1,
                digest,
                now,
            ),
        )
        conn.executemany(
            "INSERT INTO chunks (tenant_id, doc_id, section, text, embedding, embed_model)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            [
                (tenant_id, doc_id, section, text, json.dumps(vector), embedder.name)
                for (section, text), vector in zip(pieces, vectors, strict=True)
            ],
        )
        repo.add_audit(conn, tenant_id, actor_id, "document_saved", doc_id, now)
    return "updated" if old else "created"
