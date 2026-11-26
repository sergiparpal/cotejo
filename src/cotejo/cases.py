"""Case runner: plays every frozen acceptance case with the test agent and compares the outcome.

For each case it compares the report at every checkpoint with
expected/report.json and the rejections the agent received at every closure
with expected/feedback.json, following the comparison rules of
acceptance/FORMAT.md. A case that does not match is reported as not passed;
the cases are never adjusted.

Usage: uv run python -m cotejo.cases [-j N] [--keep DIR] [--markdown FILE] [CASE ...]
"""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import sys
import tempfile
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from importlib.metadata import version
from pathlib import Path
from typing import Any

from cotejo.testagent import Checkpoint, TestAgent

ACCEPTANCE = Path(__file__).resolve().parents[2] / "acceptance"
EXACT_SECTIONS = ("findings", "pending_decisions", "coverage_limits", "notices", "proposals", "decisions")


# Matching rules of FORMAT.md


def matches(expected: dict[str, Any], actual: dict[str, Any]) -> bool:
    """Every key the expected entry lists is equal; a key ending in _contains is a substring."""
    for key, value in expected.items():
        if key.endswith("_contains"):
            field_name = key[: -len("_contains")]
            if not isinstance(actual.get(field_name), str) or value not in actual[field_name]:
                return False
        elif key not in actual or actual[key] != value:
            return False
    return True


def exact(expected: list[dict[str, Any]], actual: list[dict[str, Any]]) -> list[str]:
    """Every expected entry matches a different actual entry and no actual entry is left over."""
    candidates = [[index for index, item in enumerate(actual) if matches(entry, item)] for entry in expected]
    assignment: dict[int, int] = {}

    def assign(position: int, seen: set[int]) -> bool:
        for index in candidates[position]:
            if index in seen:
                continue
            seen.add(index)
            if index not in assignment or assign(assignment[index], seen):
                assignment[index] = position
                return True
        return False

    problems = []
    for position, entry in enumerate(expected):
        if not assign(position, set()):
            problems.append(f"expected {json.dumps(entry, ensure_ascii=False)} has no matching entry")
    for index, item in enumerate(actual):
        if index not in assignment:
            problems.append(f"unexpected {json.dumps(_brief(item), ensure_ascii=False)}")
    return problems


def _brief(item: dict[str, Any]) -> dict[str, Any]:
    keys = ("kind", "object", "requirement", "requirements", "cause", "location", "by", "text", "tests",
            "consumer", "argument", "closes_when", "owner_can_lift")
    return {key: item[key] for key in keys if key in item}


def compare_report(expected: dict[str, Any], report: dict[str, Any]) -> list[str]:
    problems = []
    if report.get("delivery") != expected["delivery"]:
        problems.append(f"delivery is {report.get('delivery')}, expected {expected['delivery']}")
    actual_requirements = report.get("requirements", {})
    if set(actual_requirements) != set(expected["requirements"]):
        problems.append(f"requirements are {sorted(actual_requirements)}, expected {sorted(expected['requirements'])}")
    for requirement_id, wanted in expected["requirements"].items():
        actual = actual_requirements.get(requirement_id)
        if actual is not None and not matches(wanted, actual):
            shown = {key: actual.get(key) for key in ("state", "cause", "version", "replaces")}
            problems.append(f"{requirement_id} is {json.dumps(shown)}, expected {json.dumps(wanted)}")
    for section in EXACT_SECTIONS:
        problems += [f"{section}: {problem}" for problem in exact(expected[section], report.get(section, []))]
    evidence = report.get("evidence", [])
    for entry in expected["evidence"]:
        if not any(matches(entry, item) for item in evidence):
            problems.append(f"evidence: no entry matches {json.dumps(entry)}")
    for entry in expected.get("evidence_absent", []):
        if any(matches(entry, item) for item in evidence):
            problems.append(f"evidence_absent: an entry matches {json.dumps(entry)}")
    return problems


# Running the cases


@dataclass
class CaseResult:
    name: str
    passed: bool
    checkpoints: list[str] = field(default_factory=list)
    observed: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    seconds: float = 0.0


def run_case(case_dir: Path, keep: Path | None = None) -> CaseResult:
    name = case_dir.name
    started = time.monotonic()
    expected_report = json.loads((case_dir / "expected" / "report.json").read_text(encoding="utf-8"))
    expected_feedback = json.loads((case_dir / "expected" / "feedback.json").read_text(encoding="utf-8"))
    expected_points = {point["at"]: point for point in expected_report["checkpoints"]}
    expected_rejections = {point["at"]: point["rejections"] for point in expected_feedback["checkpoints"]}
    result = CaseResult(name, False, checkpoints=list(expected_points))
    scratch_context = tempfile.TemporaryDirectory(prefix=f"cotejo-case-{name}-")
    scratch = Path(scratch_context.name)
    try:
        checkpoints: list[Checkpoint] = TestAgent(case_dir, scratch).play()
    except Exception as error:
        result.problems.append(f"the case could not be played: {error}")
        result.problems += traceback.format_exc().strip().splitlines()[-6:]
        checkpoints = []
    finally:
        if keep is not None:
            target = keep / name
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(scratch, target, symlinks=True)
        scratch_context.cleanup()
    played = [checkpoint.name for checkpoint in checkpoints]
    if checkpoints and played != list(expected_points):
        result.problems.append(f"checkpoints are {played}, expected {list(expected_points)}")
    for checkpoint in checkpoints:
        rejections = checkpoint.rejections
        result.observed.append(f"{checkpoint.name}: {checkpoint.report.get('delivery')}"
                               + (f", {len(rejections)} rejection(s)" if rejections is not None else ""))
        expected = expected_points.get(checkpoint.name)
        if expected is None:
            continue
        result.problems += [f"{checkpoint.name} report: {problem}"
                            for problem in compare_report(expected, checkpoint.report)]
        if rejections is not None:
            result.problems += [f"{checkpoint.name} feedback: {problem}"
                                for problem in exact(expected_rejections.get(checkpoint.name, []), rejections)]
    result.passed = bool(checkpoints) and not result.problems
    result.seconds = round(time.monotonic() - started, 1)
    return result


def markdown_table(results: list[CaseResult]) -> str:
    lines = ["| Case | Observed at each checkpoint | Result |", "|---|---|---|"]
    for result in results:
        observed = "; ".join(result.observed) or "not played"
        lines.append(f"| {result.name} | {observed} | {'passed' if result.passed else 'NOT PASSED'} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Play the frozen acceptance cases and compare with what they expect.")
    parser.add_argument("cases", nargs="*", help="case directories to play; all of them by default")
    parser.add_argument("-j", "--jobs", type=int, default=4, help="cases played at the same time (default 4)")
    parser.add_argument("--keep", type=Path, help="keep each case's workspace and ledger under this directory")
    parser.add_argument("--markdown", type=Path, help="also write the table of results to this file")
    options = parser.parse_args(argv)
    names = options.cases or sorted(path.name for path in ACCEPTANCE.glob("AC-*") if path.is_dir())
    print(f"Python {platform.python_version()} · pytest {version('pytest')} · pyright {version('pyright')} · "
          f"cotejo {version('cotejo')}")
    if options.keep:
        options.keep.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=max(1, options.jobs)) as pool:
        results = list(pool.map(lambda name: run_case(ACCEPTANCE / name, options.keep), names))
    for result in results:
        verdict = "passed" if result.passed else "NOT PASSED"
        print(f"{result.name:<8} {verdict:<10} {result.seconds:>5.1f}s  {'; '.join(result.observed)}")
        for problem in result.problems:
            print(f"    ✗ {problem}")
    passed = sum(result.passed for result in results)
    print(f"\n{passed} of {len(results)} cases passed.")
    if options.markdown:
        options.markdown.write_text(markdown_table(results), encoding="utf-8")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
