# Day 15 — Classic ML: Ticket Routing You Can Trust

## Objectives Completed
1. **Drill Analysis**:
   - **Resume screening (which measure matters, who is harmed, what a person must review)**:
     - **Recall** (sensitivity for qualified candidates) and subgroup fairness parity matter most alongside precision. False positives (low precision) cost a recruiter extra minutes; false negatives (low recall) silently reject qualified applicants—harming candidates unfairly (especially those using non-standard wording, non-traditional backgrounds, or career gaps) and exposing the employer to legal/compliance risk.
     - Humans must review every borderline/low-confidence candidate, all near-cutoff rejections, any flagged proxy features, and periodic random audits of auto-rejected resumes before final rejection decisions.
   - **Noticing when new tickets differ from training tickets (data/concept drift)**:
     - Monitor the **`needs_review` escalation rate** (rising share of tickets with max probability `< REVIEW_BELOW = 0.4`) and shifts in the confidence histogram.
     - Track **out-of-vocabulary / unseen n-gram density** (falling TF-IDF non-zero counts or norms), **predicted class mix drift** (`facilities` / `finance` / `hr` / `it` shares shifting away from baseline), and periodic **labeled audits on genuinely fresh unseen tickets** rather than synthetic splits.

2. **Lab 15 (`python -m scripts.lab start 15`) & Rebuilt `app/ml/triage.py`**:
   - Rebuilt [`app/ml/triage.py`](app/ml/triage.py) with all required exports (`MIN_MACRO_F1 = 0.75`, `REVIEW_BELOW = 0.4`, `load_rows`, `build_pipeline`, `train`, `Triage`, `load_triage` with `@lru_cache(maxsize=4)`).
   - **Pipeline**: character n-gram TF-IDF (`analyzer="char_wb"`, `ngram_range=(3, 5)`, `sublinear_tf=True`) + `LogisticRegression(C=5, max_iter=2000)`.
   - **Quality Gate & Model Card**:
     - Computes stratified 25% random-split metrics (`60` rows -> `accuracy 1.0`) vs. unseen holdout metrics (`40` rows -> `accuracy 0.775`, `macro F1 0.771`, vs. majority-class `baseline_accuracy 0.25`).
     - Promotes and saves `triage.joblib` + `model_card.json` only when `macro_f1 >= 0.75` and `accuracy > baseline_accuracy`.
     - Records `data_sha256`, `holdout_sha256`, `model_sha256`, `seed`, `sklearn` version, and split/holdout metrics.
   - **Safe Loading & Human Review**:
     - `Triage.__init__` checks `triage.joblib` SHA-256 against `model_card.json["model_sha256"]` before calling `joblib.load()`, raising `RuntimeError` on mismatch or missing file.
     - `Triage.predict` returns `("needs_review", confidence)` whenever `confidence < 0.4`.

3. **20 Fresh Test Tickets (`day15/data/fresh_tickets.csv`)**:
   - Created 20 unseen, balanced tickets (5 per class across `it`, `hr`, `finance`, `facilities`) with `0` overlap against `tickets.csv` or `tickets_holdout.csv`.
   - Measured with [`scripts/evaluate_fresh.py`](scripts/evaluate_fresh.py) against the unchanged model:
     - **Raw metrics**: `accuracy 0.45`, `macro F1 0.42` (`facilities` P `0.0` / R `0.0`, `finance` P `0.667` / R `0.8`, `hr` P `0.75` / R `0.6`, `it` P `0.222` / R `0.4`).
     - **Confidence gate (`REVIEW_BELOW = 0.4`)**: `7` of `20` tickets (`35%`) fell below `0.4` and were routed to `needs_review`, intercepting 6 of 11 misclassified rows (`8/13 = 61.5%` accurate among non-review predictions).
     - Confirms why synthetic `1.0` random splits and tuned `40`-row holdouts (`0.775`) look stronger than genuinely new everyday vocabulary (e.g., `"Soap dispenser"`, `"Overhead sprinkler"`, `"Swipe reader"` vs. training templates `"coffee machine"` / `"water cooler"`).

4. **Verification & Break-It Test**:
   - `python -m scripts.lab check 15`: `6 passed in 4.33s`.
   - `python -m ruff check app/ml/triage.py ..\day15\scripts\evaluate_fresh.py`: `All checks passed!`.
   - `python -m mypy app/ml/triage.py`: `Success: no issues found in 1 source file`.
   - Full suite `python -m pytest` (with rebuilt `app/ml/triage.py`): `136 passed in 157.13s`.
   - **Break-it-on-purpose** (`REVIEW_BELOW = 0.0`): `python -m pytest tests/test_triage.py` -> `1 failed, 5 passed in 5.64s` (`test_unclear_text_goes_to_a_person` failed asserting `'it' == 'needs_review'`); reverted `REVIEW_BELOW = 0.4`.
   - Restored `day01` via `python -m scripts.lab restore 15` and refreshed `var/model` (`PROMOTED to var/model`).
