#!/usr/bin/env python3
"""Demonstrate transparent proxy checks for grounded answers."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

THIS_DIR = Path(__file__).resolve().parent
LAB_DIR = THIS_DIR.parent
DEFAULT_CASES = THIS_DIR / "answer_cases.jsonl"

sys.path.insert(0, str(LAB_DIR))
from eval_metrics import mean, precision_recall_f1  # noqa: E402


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
            required = {
                "id",
                "question",
                "answerable",
                "required_facts",
                "candidate_answer",
                "candidate_refused",
                "citations",
                "forbidden_phrases",
                "expected_pass",
                "metadata",
            }
            missing = required - case.keys()
            if missing:
                raise ValueError(
                    f"{path}:{line_number} 缺少字段：{', '.join(sorted(missing))}"
                )
            if case["answerable"] and not case["required_facts"]:
                raise ValueError(f"{path}:{line_number} 可回答样本缺少必要事实")
            if not case["answerable"] and case["required_facts"]:
                raise ValueError(f"{path}:{line_number} 无答案样本不应有必要事实")
            cases.append(case)
    if not cases:
        raise ValueError(f"评测集为空：{path}")
    return cases


def fact_is_covered(answer: str, fact: dict[str, Any]) -> bool:
    """A keyword group is covered when every annotated substring is present."""
    return all(keyword.lower() in answer.lower() for keyword in fact["keywords"])


def source_id_scores(
    cited_sources: set[str],
    expected_sources: set[str],
) -> tuple[float, float, float]:
    # For an unanswerable case, citing nothing is a perfect set match.
    if not cited_sources and not expected_sources:
        return 1.0, 1.0, 1.0
    return precision_recall_f1(cited_sources, expected_sources)


def evaluate_case(case: dict[str, Any]) -> dict[str, Any]:
    answer = case["candidate_answer"]
    facts = case["required_facts"]
    covered_labels = [
        fact["label"] for fact in facts if fact_is_covered(answer, fact)
    ]
    keyword_coverage = (
        len(covered_labels) / len(facts) if case["answerable"] else None
    )

    expected_sources = {fact["source"] for fact in facts}
    cited_sources = set(case["citations"])
    source_precision, source_recall, source_f1 = source_id_scores(
        cited_sources,
        expected_sources,
    )
    source_id_exact_match = cited_sources == expected_sources

    forbidden_phrase_hits = [
        phrase
        for phrase in case["forbidden_phrases"]
        if phrase.lower() in answer.lower()
    ]
    answerability_correct = (
        case["candidate_refused"] == (not case["answerable"])
    )

    if case["answerable"]:
        passed = (
            answerability_correct
            and keyword_coverage is not None
            and keyword_coverage >= 0.8
            and source_id_exact_match
            and not forbidden_phrase_hits
        )
    else:
        passed = (
            answerability_correct
            and not cited_sources
            and not forbidden_phrase_hits
        )

    return {
        "id": case["id"],
        "answerable": case["answerable"],
        "answerability_correct": answerability_correct,
        "keyword_coverage": keyword_coverage,
        "covered_labels": covered_labels,
        "source_id_precision": source_precision,
        "source_id_recall": source_recall,
        "source_id_f1": source_f1,
        "source_id_exact_match": source_id_exact_match,
        "forbidden_phrase_hits": forbidden_phrase_hits,
        "passed": passed,
        "expected_pass": case["expected_pass"],
    }


def print_report(results: list[dict[str, Any]], details: bool) -> None:
    answerable_results = [result for result in results if result["answerable"]]
    print(f"评测样本数：{len(results)}")
    print(
        f"{'answerability_accuracy':>24}: "
        f"{mean(float(result['answerability_correct']) for result in results):.3f}"
    )
    print(
        f"{'keyword_coverage':>24}: "
        f"{mean(result['keyword_coverage'] for result in answerable_results):.3f}"
    )
    print(
        f"{'source_id_exact_match':>24}: "
        f"{mean(float(result['source_id_exact_match']) for result in results):.3f}"
    )
    print(
        f"{'forbidden_phrase_hit_rate':>24}: "
        f"{mean(float(bool(result['forbidden_phrase_hits'])) for result in results):.3f}"
    )
    print(
        f"{'pass_rate':>24}: "
        f"{mean(float(result['passed']) for result in results):.3f}"
    )

    if details:
        print("\n逐条结果：")
        for result in results:
            status = "PASS" if result["passed"] else "FAIL"
            coverage = (
                f"{result['keyword_coverage']:.2f}"
                if result["keyword_coverage"] is not None
                else "n/a"
            )
            print(
                f"- {result['id']} [{status}] "
                f"answerability={result['answerability_correct']} "
                f"keywords={coverage} "
                f"source_ids={result['source_id_exact_match']} "
                f"forbidden={result['forbidden_phrase_hits']}"
            )
    print(
        "\n注意：这些是关键词、来源 ID 和禁用短语的透明代理检查，"
        "不等于语义正确性、忠实性或引用支持关系。"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="运行回答质量的代理规则评测")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--details", action="store_true")
    parser.add_argument(
        "--verify-expected",
        action="store_true",
        help="验证教学 fixture 的实际 PASS/FAIL 是否符合 expected_pass",
    )
    parser.add_argument(
        "--min-pass-rate",
        type=float,
        help="设置真实候选输出的通过率门槛",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.min_pass_rate is not None and not 0.0 <= args.min_pass_rate <= 1.0:
        raise SystemExit("--min-pass-rate 必须在 0 到 1 之间")
    cases = load_cases(args.cases)
    results = [evaluate_case(case) for case in cases]
    print_report(results, args.details)

    failures: list[str] = []
    if args.verify_expected:
        mismatches = [
            result["id"]
            for result in results
            if result["passed"] != result["expected_pass"]
        ]
        if mismatches:
            failures.append(f"fixture 预期不一致：{', '.join(mismatches)}")
    pass_rate = mean(float(result["passed"]) for result in results)
    if args.min_pass_rate is not None and pass_rate < args.min_pass_rate:
        failures.append(
            f"pass_rate={pass_rate:.3f} < {args.min_pass_rate:.3f}"
        )
    if failures:
        sys.stdout.flush()
        print(f"\n检查失败：{'; '.join(failures)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
