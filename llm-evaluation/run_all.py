#!/usr/bin/env python3
"""Run the demos, or verify their checked teaching baseline."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent


def build_commands(check: bool) -> list[list[str]]:
    retrieval = [
        sys.executable,
        str(LAB_DIR / "03-retrieval-evaluation" / "evaluate_retrieval.py"),
        "--k",
        "2",
        "--details",
    ]
    answers = [
        sys.executable,
        str(LAB_DIR / "04-answer-evaluation" / "evaluate_answers.py"),
        "--details",
    ]
    agents = [
        sys.executable,
        str(LAB_DIR / "05-agent-evaluation" / "evaluate_trajectories.py"),
        "--details",
    ]
    commands = [retrieval, answers, agents]
    if check:
        # A score threshold trades some multi-source recall for correct rejection.
        retrieval.extend(
            [
                "--min-score",
                "0.11",
                "--min-recall",
                "0.875",
                "--min-correct-rejection",
                "1.0",
            ]
        )
        answers.append("--verify-expected")
        agents.append("--verify-expected")
        commands.append(
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                "tests",
                "-v",
            ]
        )
    return commands


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="运行全部本地评测实验")
    parser.add_argument(
        "--check",
        action="store_true",
        help="验证带门槛的教学基线、预设 PASS/FAIL 和单元测试",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    commands = build_commands(args.check)
    failures = 0
    for index, command in enumerate(commands, start=1):
        print(f"\n{'=' * 16} 实验 {index}/{len(commands)} {'=' * 16}", flush=True)
        result = subprocess.run(command, cwd=LAB_DIR, check=False)
        failures += result.returncode != 0

    if failures:
        print(f"\n{failures} 个实验或检查失败。", file=sys.stderr)
        return 1
    if args.check:
        print("\n教学基线检查全部通过。")
    else:
        print("\n全部评测演示运行完成；示例中的 FAIL 是故意保留的坏案例。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
