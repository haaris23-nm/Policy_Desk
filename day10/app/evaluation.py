"""Offline retrieval, classification, and latency evaluation metrics."""

import math


def recall_at_k(expected: list[str], results: list[list[str]], k: int) -> float:
    """Fraction of queries whose expected doc_id appears in the top k results."""
    if not expected:
        return 0.0
    hits = sum(
        1 for target, got in zip(expected, results, strict=True) if target in got[:k]
    )
    return hits / len(expected)


def mean_reciprocal_rank(expected: list[str], results: list[list[str]]) -> float:
    """Mean of 1 / rank for the first matching doc_id in each result list."""
    if not expected:
        return 0.0
    total = 0.0
    for target, got in zip(expected, results, strict=True):
        if target in got:
            total += 1.0 / (got.index(target) + 1)
    return total / len(expected)


def precision_recall_f1(
    truth: list[str], guess: list[str], label: str
) -> tuple[float, float, float]:
    """Compute (precision, recall, f1) for a single target class label."""
    tp = sum(1 for t, g in zip(truth, guess, strict=True) if t == label and g == label)
    fp = sum(1 for t, g in zip(truth, guess, strict=True) if t != label and g == label)
    fn = sum(1 for t, g in zip(truth, guess, strict=True) if t == label and g != label)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (
        (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    )
    return precision, recall, f1


def percentile(values: list[float], percent: float) -> float:
    """Nearest-rank percentile: p95 is the value 95% of requests stay under."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = min(len(ordered), max(1, math.ceil(percent / 100 * len(ordered))))
    return ordered[rank - 1]
