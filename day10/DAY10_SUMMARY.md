# Day 10 Summary — Retrieval: Hybrid Search & Evaluation (`Lab 10`)

## 1. Rebuilt `app/retrieval.py` and `app/evaluation.py` (`scripts.lab start 10`)
- **`day10/app/retrieval.py`**:
  - Implemented `bm25_scores(query, documents)` (`K1=1.5`, `B=0.75`), `reciprocal_rank_fusion(rankings, k=60)`, and `search(...)`.
  - Documented the **relevance gate** (`needed = min(2, len(set(query)))`): a chunk only passes if `overlap >= needed` OR `similar[index] >= min_similarity`, returning `[]` for unrelated questions so the model is never called.
- **`day10/app/evaluation.py`**:
  - Implemented `recall_at_k`, `mean_reciprocal_rank`, `precision_recall_f1`, and nearest-rank `percentile`.
- **Added 3 custom retrieval questions** in [day10/tests/test_retrieval.py](tests/test_retrieval.py):
  - `("asha", "What are the office hours on working days?", "workplace-policy")`
  - `("asha", "How many days per week can I work remotely?", "workplace-policy")`
  - `("asha", "Within how many days must I submit expense claims?", "travel-policy")`

## 2. Verification & Benchmark Results
- `python -m scripts.lab check 10` (`tests/test_retrieval.py`) → **`6 passed in 1.75s`**
- `tests/test_retrieval.py` with all `9` cases → **`6 passed in 1.45s`**
- `python -m pytest` (full suite with rebuilt `retrieval.py` & `evaluation.py`) → **`136 passed in 53.89s`**
- `ruff check .` → **`All checks passed!`**
- `ruff format --check .` → **`105 files already formatted`**
- `mypy` → **`Success: no issues found in 59 source files`**
- **`python -m scripts.bench_retrieval`** (linear full scan slows linearly as chunks grow):
  | `chunks` | `search ms` |
  | ---: | ---: |
  | `100` | `19.6` |
  | `1,000` | `205.3` |
  | `10,000` | `1913.3` |

## 3. Break It on Purpose (`tests/test_retrieval.py`)
Changed `needed = min(2, len(set(query)))` to `needed = 0` in `app/retrieval.py` and ran `python -m pytest tests/test_retrieval.py`:
- Exit code `1`: **`1 failed, 5 passed in 2.32s`** (`FAILED tests/test_retrieval.py::test_unrelated_questions_find_nothing`).
- Restored `day1/app/retrieval.py` and `day1/app/evaluation.py` cleanly via `python -m scripts.lab restore 10`.

## 4. Drill Answers
1. **E-commerce recommender — exact signals vs meaning signals**:
   - *Exact signals*: product ID/SKU, category, brand, price range, in-stock/shipping region filter, exact size/color, and co-purchase/cart-event IDs.
   - *Meaning signals*: product title/description embeddings, review sentiment/topics, visual style similarity, and natural-language search queries ("waterproof trail running shoes").
2. **Finding the top `10` nearest vectors among `10` million without reading all**:
   - Build an Approximate Nearest Neighbor (ANN) index such as **HNSW** (Hierarchical Navigable Small World graph) or **IVF-PQ** (Inverted File with Product Quantization, e.g. in `pgvector` or `Qdrant`).
   - Optionally pre-filter by coarse metadata (tenant/category/stock) and/or compress vectors with PQ/scalar quantization so candidate search visits only a tiny graph neighborhood (`O(log N)` hops) instead of scanning all `10,000,000` vectors, then re-score the top ~`100` candidates with exact vectors to return the top `10`.
