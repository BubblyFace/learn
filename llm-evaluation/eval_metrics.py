#!/usr/bin/env python3
"""Small, dependency-free evaluation metrics used by the learning examples."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence


def _validate_k(k: int) -> None:
    if k <= 0:
        raise ValueError("k must be greater than 0")


def _validate_unique_ranking(ranked_items: Sequence[str]) -> None:
    if len(ranked_items) != len(set(ranked_items)):
        raise ValueError("ranked_items must not contain duplicate item IDs")


def precision_at_k(
    ranked_items: Sequence[str],
    relevant_items: set[str],
    k: int,
) -> float:
    """Return the fraction of the first k positions that are relevant."""
    _validate_k(k)
    _validate_unique_ranking(ranked_items)
    hits = sum(item in relevant_items for item in ranked_items[:k])
    return hits / k


def recall_at_k(
    ranked_items: Sequence[str],
    relevant_items: set[str],
    k: int,
) -> float:
    """Return the fraction of all relevant items found in the first k positions."""
    _validate_k(k)
    _validate_unique_ranking(ranked_items)
    if not relevant_items:
        return 0.0
    hits = len(set(ranked_items[:k]) & relevant_items)
    return hits / len(relevant_items)


def hit_at_k(
    ranked_items: Sequence[str],
    relevant_items: set[str],
    k: int,
) -> float:
    """Return 1 when at least one relevant item appears in the first k positions."""
    return float(recall_at_k(ranked_items, relevant_items, k) > 0)


def reciprocal_rank(
    ranked_items: Sequence[str],
    relevant_items: set[str],
) -> float:
    """Return the reciprocal rank of the first relevant item."""
    _validate_unique_ranking(ranked_items)
    for rank, item in enumerate(ranked_items, start=1):
        if item in relevant_items:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(
    ranked_items: Sequence[str],
    relevance_grades: Mapping[str, float],
    k: int,
) -> float:
    """Compute normalized discounted cumulative gain for graded relevance."""
    _validate_k(k)
    _validate_unique_ranking(ranked_items)
    if any(grade < 0 for grade in relevance_grades.values()):
        raise ValueError("relevance grades must be non-negative")

    def dcg(grades: Iterable[float]) -> float:
        return sum(
            (2**grade - 1) / math.log2(rank + 1)
            for rank, grade in enumerate(grades, start=1)
        )

    actual = dcg(relevance_grades.get(item, 0.0) for item in ranked_items[:k])
    ideal_grades = sorted(relevance_grades.values(), reverse=True)[:k]
    ideal = dcg(ideal_grades)
    return actual / ideal if ideal else 0.0


def precision_recall_f1(
    predicted_items: set[str],
    expected_items: set[str],
) -> tuple[float, float, float]:
    """Compute set-based precision, recall and F1."""
    true_positives = len(predicted_items & expected_items)
    precision = true_positives / len(predicted_items) if predicted_items else 0.0
    recall = true_positives / len(expected_items) if expected_items else 0.0
    if precision + recall == 0:
        return precision, recall, 0.0
    return precision, recall, 2 * precision * recall / (precision + recall)


def mean(values: Iterable[float]) -> float:
    """Return an arithmetic mean, or 0 for an empty iterable."""
    items = list(values)
    return sum(items) / len(items) if items else 0.0
