"""Measure the trained triage model on 20 fresh hand-written test tickets."""

from __future__ import annotations

import json
import sys
from pathlib import Path

DAY15_DIR = Path(__file__).resolve().parent.parent
DAY01_DIR = DAY15_DIR.parent / "day01"
sys.path.insert(0, str(DAY01_DIR))

from app.ml.triage import REVIEW_BELOW, Triage, _evaluate_predictions, load_rows  # noqa: E402


def main() -> None:
    train_texts, _ = load_rows(DAY01_DIR / "data" / "tickets.csv")
    holdout_texts, _ = load_rows(DAY01_DIR / "data" / "tickets_holdout.csv")
    fresh_texts, fresh_truth = load_rows(DAY15_DIR / "data" / "fresh_tickets.csv")

    overlap = (set(train_texts) | set(holdout_texts)) & set(fresh_texts)
    if overlap:
        raise SystemExit(f"Unexpected overlap with existing tickets: {sorted(overlap)}")

    triage = Triage(DAY01_DIR / "var" / "model")
    classes = sorted(str(c) for c in triage.model.classes_)

    raw_guesses: list[str] = []
    routed_rows: list[dict[str, object]] = []
    needs_review_count = 0

    for text, truth in zip(fresh_texts, fresh_truth, strict=True):
        probs = triage.model.predict_proba([text])[0]
        raw_idx = int(probs.argmax())
        raw_label = str(triage.model.classes_[raw_idx])
        routed_label, confidence = triage.predict(text)
        raw_guesses.append(raw_label)
        if routed_label == "needs_review":
            needs_review_count += 1
        routed_rows.append(
            {
                "text": text,
                "truth": truth,
                "raw_pred": raw_label,
                "routed_pred": routed_label,
                "confidence": round(confidence, 3),
                "correct_raw": raw_label == truth,
            }
        )

    metrics = _evaluate_predictions(fresh_truth, raw_guesses, classes)
    summary = {
        "rows": len(fresh_texts),
        "overlap_with_train_or_holdout": 0,
        "review_threshold": REVIEW_BELOW,
        "needs_review_count": needs_review_count,
        "raw_metrics": metrics,
        "predictions": routed_rows,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
