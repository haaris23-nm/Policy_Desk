# Day 9 Summary — Chunking, Embeddings & Ingestion (`Lab 9`)

## 1. Rebuilt `app/chunking.py` and `app/ingest.py` (`scripts.lab start 9`)
- **`day9/app/chunking.py`**:
  - `split_sections(markdown)` splits Markdown at `## ` headings (preserving body text cleanly and skipping an initial `# ` title header).
  - `split_words(text, max_words=120, overlap=20)` creates overlapping sliding-window chunks and rejects `overlap >= max_words`.
  - `chunk_document(markdown, max_words=120)` combines both into `(section, chunk_text)` tuples.
- **`day9/app/ingest.py`**:
  - `parse_front_matter(raw)` validates `---` header blocks and required `title`/`department` metadata.
  - `ingest_document(...)` validates `SAFE_ID` (`^[a-z0-9][a-z0-9-]{1,60}$`), hashes `[title, department, body, embedder.name]` to return `"unchanged"` early when nothing changed, calls `embedder.embed(..., "document")` **outside** any database transaction, and atomically replaces the document + cascaded chunks + `document_saved` audit row in one write transaction.
- **Custom policy document**: Added [day9/data/docs/acme/remote-work-policy.md](data/docs/acme/remote-work-policy.md).

## 2. Verification Results
- `python -m scripts.lab check 9` (`tests/test_ingest.py`) → **`6 passed in 1.37s`**
- `python -m pytest` (full suite with rebuilt `chunking.py` & `ingest.py`) → **`136 passed in 55.94s`**
- `ruff check .` → **`All checks passed!`**
- `ruff format --check .` → **`105 files already formatted`**
- `mypy` → **`Success: no issues found in 59 source files`**
- **Idempotent seeding (`python -m scripts.seed` run twice with `remote-work-policy.md`)**:
  - Run 1: `Added 5 users and saved 9 documents.`
  - Run 2: `Added 0 users and saved 0 documents.`

## 3. Break It on Purpose (`tests/test_ingest.py`)
Replaced `if old and old["content_hash"] == digest:` with `if False:` in `app/ingest.py` and ran `python -m pytest tests/test_ingest.py`:
- Exit code `1`: **`1 failed, 5 passed in 2.02s`** (`FAILED tests/test_ingest.py::test_saving_twice_changes_nothing - AssertionError: assert 'updated' == 'unchanged'`).
- Restored `day1/app/chunking.py` and `day1/app/ingest.py` cleanly via `python -m scripts.lab restore 9`.

## 4. Drill Answers
1. **Invoice processing — exact extraction vs search**:
   - **Exact extraction** (deterministic parsing/schema validation, never fuzzy similarity): invoice number, vendor ID/tax ID (GST/PAN/EIN), PO number, invoice date, due date, currency, line-item quantities, unit prices, tax rates, and total amount.
   - **Semantic/keyword search** (embedding + retrieval): matching an invoice description against contract clauses, approved vendor policies, expense categories, or historical dispute notes/reasons.
2. **What breaks if two embedding models are mixed in one index?**
   - Vectors from different models live in completely different coordinate spaces (and often different dimensions, e.g., `256` vs `768`).
   - Mixing them causes `cosine(a, b)` to either return `0.0` on length mismatch or produce meaningless random angles—breaking similarity ranking and invalidating `min_similarity` gates. That is why PolicyDesk stores `embed_model` per chunk row and filters `WHERE c.embed_model = ?`.
