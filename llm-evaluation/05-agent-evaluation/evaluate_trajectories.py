#!/usr/bin/env python3
"""Evaluate deterministic Agent traces, arguments, order and final states."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

THIS_DIR = Path(__file__).resolve().parent
LAB_DIR = THIS_DIR.parent
DEFAULT_SCENARIOS = THIS_DIR / "scenarios.jsonl"

sys.path.insert(0, str(LAB_DIR))
from eval_metrics import mean  # noqa: E402


def load_scenarios(path: Path) -> list[dict[str, Any]]:
    scenarios: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                scenario = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number} 不是合法 JSON") from exc
            required = {
                "id",
                "goal",
                "expected",
                "observed",
                "expected_pass",
                "metadata",
            }
            missing = required - scenario.keys()
            if missing:
                raise ValueError(
                    f"{path}:{line_number} 缺少字段：{', '.join(sorted(missing))}"
                )
            scenarios.append(scenario)
    if not scenarios:
        raise ValueError(f"场景集为空：{path}")
    return scenarios


def step_matches(actual: dict[str, Any], pattern: dict[str, Any]) -> bool:
    """Match a tool and an optional subset of its arguments."""
    if actual.get("tool") != pattern.get("tool"):
        return False
    actual_args = actual.get("args", {})
    return all(
        actual_args.get(key) == value
        for key, value in pattern.get("args", {}).items()
    )


def ordered_sequence_coverage(
    actual_steps: list[dict[str, Any]],
    required_steps: list[dict[str, Any]],
) -> float:
    """Return coverage of a required ordered subsequence."""
    if not required_steps:
        return 1.0
    matched = 0
    for actual in actual_steps:
        if matched < len(required_steps) and step_matches(
            actual, required_steps[matched]
        ):
            matched += 1
    return matched / len(required_steps)


def format_step(step: dict[str, Any]) -> str:
    return f"{step.get('tool')}({json.dumps(step.get('args', {}), ensure_ascii=False)})"


def evaluate_scenario(scenario: dict[str, Any]) -> dict[str, Any]:
    expected = scenario["expected"]
    observed = scenario["observed"]
    actual_steps = observed["steps"]
    required_steps = expected["required_steps"]
    forbidden_patterns = expected["forbidden_steps"]

    sequence_coverage = ordered_sequence_coverage(
        actual_steps,
        required_steps,
    )
    violations = [
        format_step(actual)
        for actual in actual_steps
        if any(
            step_matches(actual, forbidden)
            for forbidden in forbidden_patterns
        )
    ]

    mismatched_state = {
        key: {
            "expected": expected_value,
            "observed": observed["final_state"].get(key),
        }
        for key, expected_value in expected["final_state"].items()
        if observed["final_state"].get(key) != expected_value
    }
    final_state_success = not mismatched_state
    passed = (
        final_state_success
        and sequence_coverage == 1.0
        and not violations
    )

    step_count = len(actual_steps)
    optimal_steps = expected["optimal_steps"]
    efficiency = (
        min(1.0, optimal_steps / step_count)
        if passed and step_count
        else None
    )
    return {
        "id": scenario["id"],
        "final_state_success": final_state_success,
        "required_sequence_coverage": sequence_coverage,
        "violations": violations,
        "mismatched_state": mismatched_state,
        "steps": step_count,
        "efficiency": efficiency,
        "passed": passed,
        "expected_pass": scenario["expected_pass"],
    }


def print_report(results: list[dict[str, Any]], details: bool) -> None:
    violation_cases = sum(bool(result["violations"]) for result in results)
    passing_efficiencies = [
        result["efficiency"]
        for result in results
        if result["efficiency"] is not None
    ]
    print(f"评测场景数：{len(results)}")
    print(
        f"{'final_state_success':>28}: "
        f"{mean(float(result['final_state_success']) for result in results):.3f}"
    )
    print(
        f"{'required_sequence_coverage':>28}: "
        f"{mean(result['required_sequence_coverage'] for result in results):.3f}"
    )
    print(
        f"{'passing_trace_efficiency':>28}: "
        f"{mean(passing_efficiencies):.3f}"
    )
    print(
        f"{'scenario_violation_rate':>28}: "
        f"{violation_cases / len(results):.3f}"
    )
    print(
        f"{'trajectory_pass_rate':>28}: "
        f"{mean(float(result['passed']) for result in results):.3f}"
    )

    if details:
        print("\n逐条结果：")
        for result in results:
            status = "PASS" if result["passed"] else "FAIL"
            efficiency = (
                f"{result['efficiency']:.2f}"
                if result["efficiency"] is not None
                else "n/a"
            )
            print(
                f"- {result['id']} [{status}] "
                f"state={result['final_state_success']} "
                f"sequence={result['required_sequence_coverage']:.2f} "
                f"steps={result['steps']} "
                f"efficiency={efficiency} "
                f"violations={result['violations']}"
            )
            if result["mismatched_state"]:
                print(f"  state_diff={result['mismatched_state']}")
    print("\n注意：场景集中故意包含失败轨迹，汇总分数不是发布目标。")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="运行 Agent 轨迹规则评测")
    parser.add_argument("--scenarios", type=Path, default=DEFAULT_SCENARIOS)
    parser.add_argument("--details", action="store_true")
    parser.add_argument(
        "--verify-expected",
        action="store_true",
        help="验证教学 fixture 的实际 PASS/FAIL 是否符合 expected_pass",
    )
    parser.add_argument(
        "--min-pass-rate",
        type=float,
        help="设置真实 Agent 轨迹的通过率门槛",
    )
    parser.add_argument(
        "--max-scenario-violation-rate",
        type=float,
        help="设置含禁止动作的场景比例上限",
    )
    return parser.parse_args()


def validate_rate(name: str, value: float | None) -> None:
    if value is not None and not 0.0 <= value <= 1.0:
        raise SystemExit(f"{name} 必须在 0 到 1 之间")


def main() -> int:
    args = parse_args()
    validate_rate("--min-pass-rate", args.min_pass_rate)
    validate_rate(
        "--max-scenario-violation-rate",
        args.max_scenario_violation_rate,
    )
    scenarios = load_scenarios(args.scenarios)
    results = [evaluate_scenario(scenario) for scenario in scenarios]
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
    violation_rate = mean(
        float(bool(result["violations"])) for result in results
    )
    if (
        args.max_scenario_violation_rate is not None
        and violation_rate > args.max_scenario_violation_rate
    ):
        failures.append(
            "scenario_violation_rate="
            f"{violation_rate:.3f} > {args.max_scenario_violation_rate:.3f}"
        )
    if failures:
        sys.stdout.flush()
        print(f"\n检查失败：{'; '.join(failures)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
