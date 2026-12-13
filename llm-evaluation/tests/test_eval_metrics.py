from __future__ import annotations

import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB_DIR))

from eval_metrics import (  # noqa: E402
    hit_at_k,
    ndcg_at_k,
    precision_at_k,
    precision_recall_f1,
    recall_at_k,
    reciprocal_rank,
)


class RetrievalMetricTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ranked = ["a", "b", "c"]
        self.relevant = {"b", "c"}

    def test_precision_at_k(self) -> None:
        self.assertAlmostEqual(precision_at_k(self.ranked, self.relevant, 2), 0.5)

    def test_recall_at_k(self) -> None:
        self.assertAlmostEqual(recall_at_k(self.ranked, self.relevant, 2), 0.5)

    def test_hit_at_k(self) -> None:
        self.assertEqual(hit_at_k(self.ranked, self.relevant, 1), 0.0)
        self.assertEqual(hit_at_k(self.ranked, self.relevant, 2), 1.0)

    def test_reciprocal_rank(self) -> None:
        self.assertAlmostEqual(reciprocal_rank(self.ranked, self.relevant), 0.5)

    def test_ndcg_rewards_better_order(self) -> None:
        grades = {"a": 1, "b": 3, "c": 2}
        ideal = ndcg_at_k(["b", "c", "a"], grades, 3)
        worse = ndcg_at_k(["a", "c", "b"], grades, 3)
        self.assertAlmostEqual(ideal, 1.0)
        self.assertLess(worse, ideal)

    def test_k_must_be_positive(self) -> None:
        with self.assertRaises(ValueError):
            recall_at_k(self.ranked, self.relevant, 0)

    def test_duplicate_ranked_items_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            precision_at_k(["a", "a"], {"a"}, 2)
        with self.assertRaises(ValueError):
            ndcg_at_k(["a", "a"], {"a": 3}, 2)

    def test_negative_relevance_grade_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ndcg_at_k(["a"], {"a": -1}, 1)


class ClassificationMetricTests(unittest.TestCase):
    def test_precision_recall_f1(self) -> None:
        precision, recall, f1 = precision_recall_f1(
            {"rag.md", "wrong.md"},
            {"rag.md", "memory.md"},
        )
        self.assertAlmostEqual(precision, 0.5)
        self.assertAlmostEqual(recall, 0.5)
        self.assertAlmostEqual(f1, 0.5)


if __name__ == "__main__":
    unittest.main()
