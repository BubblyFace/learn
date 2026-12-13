from __future__ import annotations

import json
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parents[1]
LEARNING_ROOT = LAB_DIR.parent


def load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


class FixtureTests(unittest.TestCase):
    def test_all_jsonl_files_have_unique_ids(self) -> None:
        for path in LAB_DIR.rglob("*.jsonl"):
            with self.subTest(path=path):
                cases = load_jsonl(path)
                ids = [case["id"] for case in cases]
                self.assertTrue(ids)
                self.assertEqual(len(ids), len(set(ids)))

    def test_retrieval_gold_sources_exist(self) -> None:
        corpus_dir = LEARNING_ROOT / "agent-memory" / "02-rag" / "corpus"
        available_sources = {path.name for path in corpus_dir.glob("*.md")}
        cases = load_jsonl(
            LAB_DIR / "03-retrieval-evaluation" / "cases.jsonl"
        )
        for case in cases:
            with self.subTest(case=case["id"]):
                self.assertTrue(set(case["relevant_sources"]) <= available_sources)

    def test_answer_facts_have_sources_and_keywords(self) -> None:
        cases = load_jsonl(
            LAB_DIR / "04-answer-evaluation" / "answer_cases.jsonl"
        )
        for case in cases:
            for fact in case["required_facts"]:
                with self.subTest(case=case["id"], fact=fact["label"]):
                    self.assertTrue(fact["source"])
                    self.assertTrue(fact["keywords"])


if __name__ == "__main__":
    unittest.main()
