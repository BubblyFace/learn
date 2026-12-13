#!/usr/bin/env python3
"""Evaluate the mini RAG retriever from the neighboring agent-memory project."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

THIS_DIR = Path(__file__).resolve().parent
LAB_DIR = THIS_DIR.parent
LEARNING_ROOT = LAB_DIR.parent
DEFAULT_CASES = THIS_DIR / "cases.jsonl"
RETRIEVER_PATH = LEARNING_ROOT / "agent-memory" / "02-rag" / "mini_rag.py"

sys.path.insert(0, str(LAB_DIR))
from eval_metrics import (  # noqa: E402
    hit_at_k,
    mean,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)


def load_module(path: Path) -> ModuleType:
    if not path.exists():
        raise FileNotFoundError(f"找不到被测检索器：{path}")
    spec = importlib.util.spec_from_file_location("mini_rag_under_test", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"无法加载：{path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_cases(path: Path) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                case = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number} 不是合法 JSON") from exc
            required = {"id", "query", "relevant_sources"}
            missing = required - case.keys()
            if missing:
                raise ValueError(
                    f"{path}:{line_number} 缺少字段：{', '.join(sorted(missing))}"
                )
            cases.append(case)
    if not cases:
        raise ValueError(f"评测集为空：{path}")
    return cases


def unique_source_scores(
    ranked_chunks: list[tuple[float, dict[str, str]]],
) -> list[tuple[str, float]]:
    """Collapse chunks to each source's highest-scoring occurrence."""
    ranked_sources: list[tuple[str, float]] = []
    seen: set[str] = set()
    for score, chunk in ranked_chunks:
        source = chunk["source"]
        if source not in seen:
            ranked_sources.append((source, score))
            seen.add(source)
    return ranked_sources


def evaluate(
    cases: list[dict[str, Any]],
    retriever: ModuleType,
    k: int,
    min_score: float,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for case in cases:
        # Ask for many chunks, then deduplicate to evaluate at source-document level.
        ranked_chunks = retriever.retrieve(case["query"], top_k=100)
        source_scores = unique_source_scores(ranked_chunks)
        ranked_sources = [
            source for source, score in source_scores if score > min_score
        ]
        relevant = set(case["relevant_sources"])
        answerable = case["answerable"]
        grades = case.get(
            "relevance_grades",
            {source: 1 for source in case["relevant_sources"]},
        )
        result = {
            "id": case["id"],
            "query": case["query"],
            "answerable": answerable,
            "ranked_sources": ranked_sources,
            "source_scores": source_scores,
            "correct_rejection": None,
            f"hit@{k}": None,
            f"precision@{k}": None,
            f"recall@{k}": None,
            "reciprocal_rank": None,
            f"ndcg@{k}": None,
        }
        if answerable:
            result.update(
                {
                    f"hit@{k}": hit_at_k(ranked_sources, relevant, k),
                    f"precision@{k}": precision_at_k(
                        ranked_sources, relevant, k
                    ),
                    f"recall@{k}": recall_at_k(ranked_sources, relevant, k),
                    "reciprocal_rank": reciprocal_rank(
                        ranked_sources, relevant
                    ),
                    f"ndcg@{k}": ndcg_at_k(ranked_sources, grades, k),
                }
            )
        else:
            result["correct_rejection"] = float(not ranked_sources)
        results.append(result)
    return results


def print_report(results: list[dict[str, Any]], k: int, details: bool) -> None:
    answerable_results = [result for result in results if result["answerable"]]
    unanswerable_results = [
        result for result in results if not result["answerable"]
    ]
    metric_names = [
        f"hit@{k}",
        f"precision@{k}",
        f"recall@{k}",
        f"ndcg@{k}",
    ]
    print(f"评测样本数：{len(results)}")
    print(f"可回答 / 无答案：{len(answerable_results)} / {len(unanswerable_results)}")
    for name in metric_names:
        print(
            f"{name:>22}: "
            f"{mean(result[name] for result in answerable_results):.3f}"
        )
    print(
        f"{'mrr':>22}: "
        f"{mean(result['reciprocal_rank'] for result in answerable_results):.3f}"
    )
    if unanswerable_results:
        print(
            f"{'correct_rejection':>22}: "
            f"{mean(result['correct_rejection'] for result in unanswerable_results):.3f}"
        )

    if details:
        print("\n逐条结果：")
        for result in results:
            scores = [
                f"{source}:{score:.3f}"
                for source, score in result["source_scores"]
            ]
            if result["answerable"]:
                print(
                    f"- {result['id']}: "
                    f"ranked={result['ranked_sources']} "
                    f"recall@{k}={result[f'recall@{k}']:.3f} "
                    f"rr={result['reciprocal_rank']:.3f} "
                    f"scores={scores}"
                )
            else:
                print(
                    f"- {result['id']} [无答案]: "
                    f"ranked={result['ranked_sources']} "
                    f"correct_rejection={result['correct_rejection']:.0f} "
                    f"scores={scores}"
                )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="评测 agent-memory/02-rag/mini_rag.py 的检索质量"
    )
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--k", type=int, default=2)
    parser.add_argument(
        "--min-score",
        type=float,
        default=0.0,
        help="仅保留分数严格大于此阈值的来源；用于学习拒答权衡",
    )
    parser.add_argument("--details", action="store_true")
    parser.add_argument(
        "--min-recall",
        type=float,
        help="设置回归门槛；平均 Recall@K 低于该值时退出码为 1",
    )
    parser.add_argument(
        "--min-correct-rejection",
        type=float,
        help="设置无答案正确拒绝率门槛",
    )
    return parser.parse_args()


def validate_rate(name: str, value: float | None) -> None:
    if value is not None and not 0.0 <= value <= 1.0:
        raise SystemExit(f"{name} 必须在 0 到 1 之间")


def main() -> int:
    args = parse_args()
    if args.k <= 0:
        raise SystemExit("--k 必须大于 0")
    validate_rate("--min-recall", args.min_recall)
    validate_rate("--min-correct-rejection", args.min_correct_rejection)
    cases = load_cases(args.cases)
    retriever = load_module(RETRIEVER_PATH)
    results = evaluate(cases, retriever, args.k, args.min_score)
    print_report(results, args.k, args.details)

    answerable_results = [result for result in results if result["answerable"]]
    unanswerable_results = [
        result for result in results if not result["answerable"]
    ]
    average_recall = mean(
        result[f"recall@{args.k}"] for result in answerable_results
    )
    correct_rejection = mean(
        result["correct_rejection"] for result in unanswerable_results
    )
    failures: list[str] = []
    if args.min_recall is not None and average_recall < args.min_recall:
        failures.append(
            f"Recall@{args.k}={average_recall:.3f} < {args.min_recall:.3f}"
        )
    if (
        args.min_correct_rejection is not None
        and correct_rejection < args.min_correct_rejection
    ):
        failures.append(
            "correct_rejection="
            f"{correct_rejection:.3f} < {args.min_correct_rejection:.3f}"
        )
    if failures:
        sys.stdout.flush()
        print(f"\n未达到门槛：{'; '.join(failures)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
