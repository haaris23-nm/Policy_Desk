"""Ticket triage: predict which team should handle a ticket."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, make_pipeline

from app.evaluation import precision_recall_f1

MIN_MACRO_F1 = 0.75
REVIEW_BELOW = 0.4


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_rows(path: Path) -> tuple[list[str], list[str]]:
    """Read ticket texts and category labels from a CSV file."""
    texts: list[str] = []
    labels: list[str] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            text = (row.get("text") or "").strip()
            label = (row.get("category") or "").strip()
            if text and label:
                texts.append(text)
                labels.append(label)
    return texts, labels


def build_pipeline() -> Pipeline:
    """Build the character n-gram TF-IDF + logistic regression classifier."""
    # Letter groups (3 to 5) cope with new wording better than whole words here.
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True),
        LogisticRegression(C=5, max_iter=2000),
    )


def _evaluate_predictions(
    truth: list[str], guess: list[str], classes: list[str]
) -> dict[str, Any]:
    """Compute accuracy, macro F1, per-class metrics, and confusion matrix."""
    pairs = list(zip(truth, guess, strict=True))
    accuracy = sum(t == g for t, g in pairs) / len(pairs) if pairs else 0.0
    per_class: dict[str, dict[str, float]] = {}
    f1_scores: list[float] = []
    for label in classes:
        precision, recall, f1 = precision_recall_f1(truth, guess, label)
        f1_scores.append(f1)
        per_class[label] = {
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1": round(f1, 3),
        }
    macro_f1 = sum(f1_scores) / len(f1_scores) if f1_scores else 0.0
    confusion = [[sum(t == r and g == c for t, g in pairs) for c in classes] for r in classes]
    return {
        "rows": len(pairs),
        "accuracy": round(accuracy, 3),
        "macro_f1": round(macro_f1, 3),
        "per_class": per_class,
        "classes": classes,
        "confusion": confusion,
    }


def train(data: Path, holdout: Path, out: Path, seed: int = 42) -> dict[str, Any]:
    """Train the triage classifier, gate on holdout performance, and save artifacts."""
    x_train, y_train = load_rows(data)
    x_hold, y_hold = load_rows(holdout)
    classes = sorted(set(y_train) | set(y_hold))

    x_tr, x_val, y_tr, y_val = train_test_split(
        x_train, y_train, test_size=0.25, stratify=y_train, random_state=seed
    )
    split_model = build_pipeline()
    split_model.fit(x_tr, y_tr)
    split_report = _evaluate_predictions(y_val, list(split_model.predict(x_val)), classes)

    model = build_pipeline()
    model.fit(x_train, y_train)
    holdout_report = _evaluate_predictions(y_hold, list(model.predict(x_hold)), classes)

    majority_class = Counter(y_train).most_common(1)[0][0]
    baseline_accuracy = round(
        sum(label == majority_class for label in y_hold) / len(y_hold) if y_hold else 0.0, 3
    )
    promoted = bool(
        holdout_report["macro_f1"] >= MIN_MACRO_F1
        and holdout_report["accuracy"] > baseline_accuracy
    )

    report: dict[str, Any] = {
        "training_rows": len(x_train),
        "seed": seed,
        "data_sha256": _sha256(data),
        "holdout_sha256": _sha256(holdout),
        "sklearn": sklearn.__version__,
        "random_split": split_report,
        "holdout": holdout_report,
        "baseline_accuracy": baseline_accuracy,
        "promoted": promoted,
    }

    out.mkdir(parents=True, exist_ok=True)
    if promoted:
        model_path = out / "triage.joblib"
        joblib.dump(model, model_path)
        report["model_sha256"] = _sha256(model_path)
    (out / "model_card.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


class Triage:
    """Integrity-checked wrapper around the saved ticket triage classifier."""

    def __init__(self, folder: Path) -> None:
        card = json.loads((folder / "model_card.json").read_text(encoding="utf-8"))
        file = folder / "triage.joblib"
        # joblib files can run code when loaded: load only your own, unchanged model.
        if not file.exists() or _sha256(file) != card.get("model_sha256"):
            raise RuntimeError("The model file does not match its model card.")
        self.model = joblib.load(file)

    def predict(self, text: str) -> tuple[str, float]:
        """Predict the owning team or route low-confidence tickets to human review."""
        scores = self.model.predict_proba([text])[0]
        best = int(scores.argmax())
        confidence = float(scores[best])
        if confidence < REVIEW_BELOW:
            return "needs_review", confidence  # a person decides
        return str(self.model.classes_[best]), confidence


@lru_cache(maxsize=4)
def load_triage(folder: str = "var/model") -> Triage | None:
    """Load the saved triage model when a promoted model artifact is present."""
    path = Path(folder)
    if (path / "model_card.json").exists() and (path / "triage.joblib").exists():
        return Triage(path)
    return None
