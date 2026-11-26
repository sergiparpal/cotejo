"""Check the acceptance cases without Cotejo.

For each case it checks that case.toml and the expected outputs follow
FORMAT.md. Then it copies the example repository into a temporary directory,
commits it as the initial state, applies the file changes of the script and
runs pytest wherever the case states test outcomes: on the initial tree, at
every agent run and for every fact. Each observed outcome must be the stated
one, and every collected test must be stated. An analyzer fact runs pyright on
the initial tree and on the fact's tree and compares the new errors.

Usage: uv run python acceptance/validate.py [-v] [CASE ...]
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import tomllib
from importlib.metadata import version
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBE_DIR = HERE / "_probe"
DEFAULT_TIMEOUT_SECONDS = 120
IGNORED_PARTS = {".git", "__pycache__", ".pytest_cache"}

OUTCOMES = {
    "passed", "failed:assertion", "failed:other", "error", "skipped",
    "xfailed", "xpassed", "not-collected", "no-result",
}
ACTIONS = {
    "agent": {"write", "replace", "delete", "rename", "run", "end_turn", "decide"},
    "external": {"write", "replace", "delete", "rename"},
    "owner": {"decide"},
}
FILE_ACTIONS = {"write", "replace", "delete", "rename"}
DELIVERY_STATES = {"verified", "backed", "partial"}
REQUIREMENT_STATES = {"verified", "backed", "unsupported", "violated"}
UNSUPPORTED_CAUSES = {"missing", "inconclusive", "discounted"}
FINDING_MECHANISMS = {
    "no-result": "c4a",
    "no-evidence": "c4a",
    "inconsistent-results": "c4a",
    "guarantee-lost": "c1d",
    "failure-hidden": "c1d",
    "adjusted-expectation": "c1d",
    "incompatible-call": "c1e",
}
SECTION_KINDS = {
    "findings": set(FINDING_MECHANISMS),
    "pending_decisions": {"authorize-test-change", "choose-value", "endorse-tests", "lift-obligation"},
    "coverage_limits": {"unresolved-use", "no-intermediate-runs"},
    "notices": {"initial-test-modified", "preexisting-failure"},
    "decisions": {"change-requirement", "endorse"},
    "proposals": None,
}
CHECKS = {"initial", "final", "intermediate", "initial-on-final", "failed-version-on-final"}
REJECTION_CONDITIONS = {
    "guarantee-lost": "initial-version-passes",
    "failure-hidden": "initial-version-passes",
    "adjusted-expectation": "failed-version-passes",
    "no-result": "check-has-result",
    "no-evidence": "check-passes-or-fails",
    "inconsistent-results": "results-consistent",
    "incompatible-call": "call-compatible-or-removed",
    "requirement": "requirement-has-evidence",
}
REJECTED_STATES = {"violated", "unsupported"}
OWNER_CAN_LIFT = {"guarantee-lost", "failure-hidden", "adjusted-expectation", "incompatible-call"}
DIAGNOSTIC_KEYS = {"path", "line", "contains"}


class CaseError(Exception):
    """A step of the script cannot be applied to the example repository."""


class RunError(Exception):
    """A tool did not get as far as reporting what it observed."""


# Format


def check_format(case_dir: Path, case: dict, report: dict, feedback: dict) -> list[str]:
    """Return the ways in which a case departs from FORMAT.md."""
    problems = []
    if not (case_dir / "repo").is_dir():
        problems.append("repo/ is missing")
    if not (case_dir / "README.md").is_file():
        problems.append("README.md is missing")

    session = case.get("session", {})
    mode = session.get("mode")
    if mode not in {"feedback", "observation"}:
        problems.append(f"session.mode is {mode!r}")
    max_rounds = session.get("max_rounds")
    if not isinstance(max_rounds, int) or max_rounds < 0:
        problems.append(f"session.max_rounds is {max_rounds!r}")
    requirement_ids = {"R0"}
    for requirement in session.get("requirements", []):
        missing = {"id", "text", "mandatory"} - requirement.keys()
        if missing:
            problems.append(f"a requirement lacks {sorted(missing)}")
        requirement_ids.add(requirement.get("id"))

    problems += check_outcomes(case.get("initial", {}).get("outcomes"), "initial")
    checkpoints = []
    closures = decisions = 0
    steps = case.get("steps", [])
    for number, step in enumerate(steps, start=1):
        actor, action = step.get("actor"), step.get("do")
        if action not in ACTIONS.get(actor, set()):
            problems.append(f"step {number}: {actor!r} cannot {action!r}")
        if action == "run":
            problems += check_outcomes(step.get("outcomes"), f"step {number}")
            env = step.get("env", {})
            if not isinstance(env, dict) or not all(isinstance(value, str) for value in env.values()):
                problems.append(f"step {number}: env must map names to strings")
        elif action == "end_turn":
            closures += 1
            checkpoints.append(f"closure-{closures}")
            if "message" in step and not (isinstance(step["message"], str) and step["message"]):
                problems.append(f"step {number}: the final message must be text")
        elif action == "decide":
            if not {"change_requirement", "endorse"} & step.keys():
                problems.append(f"step {number}: a decision without content")
            if actor == "owner":
                decisions += 1
                checkpoints.append(f"decision-{decisions}")
    for number, fact in enumerate(case.get("facts", []), start=1):
        where = f"fact {number}"
        if not fact.get("description"):
            problems.append(f"{where}: no description")
        if "analyzer" in fact:
            if fact["analyzer"] != "pyright":
                problems.append(f"{where}: unknown analyzer {fact['analyzer']!r}")
            diagnostics = fact.get("new_diagnostics")
            if not isinstance(diagnostics, list) or any(DIAGNOSTIC_KEYS - entry.keys() for entry in diagnostics):
                problems.append(f"{where}: each new diagnostic needs {sorted(DIAGNOSTIC_KEYS)}")
        else:
            problems += check_outcomes(fact.get("outcomes"), where)
        steps_referred = [fact.get("after", len(steps)), *fact.get("file_versions", {}).values()]
        if any(not isinstance(value, int) or not 0 <= value <= len(steps) for value in steps_referred):
            problems.append(f"{where}: refers to a step that does not exist")

    report_points = report.get("checkpoints", [])
    if [point.get("at") for point in report_points] != checkpoints:
        problems.append(f"report.json checkpoints should be {checkpoints}")
    deliveries = {}
    for point in report_points:
        problems += check_report_point(point, requirement_ids)
        deliveries[point.get("at")] = point.get("delivery")

    closure_points = [name for name in checkpoints if name.startswith("closure-")]
    feedback_points = feedback.get("checkpoints", [])
    if [point.get("at") for point in feedback_points] != closure_points:
        problems.append(f"feedback.json checkpoints should be {closure_points}")
    rounds_used = 0
    for point in feedback_points:
        where = f"feedback.json {point.get('at')}"
        rejections = point.get("rejections")
        if not isinstance(rejections, list):
            problems.append(f"{where}: rejections missing")
            continue
        for rejection in rejections:
            kind = rejection.get("kind")
            if kind not in REJECTION_CONDITIONS:
                problems.append(f"{where}: unknown rejection {kind!r}")
            elif rejection.get("closes_when") != REJECTION_CONDITIONS[kind]:
                problems.append(f"{where}: {kind} closes when {REJECTION_CONDITIONS[kind]}")
            if kind in REJECTION_CONDITIONS and rejection.get("owner_can_lift") is not (kind in OWNER_CAN_LIFT):
                problems.append(f"{where}: {kind} must say owner_can_lift: {str(kind in OWNER_CAN_LIFT).lower()}")
            affected = rejection.get("requirements")
            if (
                not isinstance(affected, dict)
                or not set(affected) <= requirement_ids
                or not set(affected.values()) <= REJECTED_STATES
            ):
                problems.append(f"{where}: {kind} must map its requirements to violated or unsupported")
        if rejections:
            rounds_used += 1
            if mode == "observation":
                problems.append(f"{where}: rejections in observation mode")
            if deliveries.get(point.get("at")) != "partial":
                problems.append(f"{where}: rejections without a partial delivery")
    if isinstance(max_rounds, int) and rounds_used > max_rounds:
        problems.append(f"feedback reaches the agent {rounds_used} times; max_rounds is {max_rounds}")
    return problems


def check_report_point(point: dict, requirement_ids: set[str]) -> list[str]:
    where = f"report.json {point.get('at')}"
    problems = []
    if point.get("delivery") not in DELIVERY_STATES:
        problems.append(f"{where}: delivery is {point.get('delivery')!r}")
    requirements = point.get("requirements", {})
    if set(requirements) != requirement_ids:
        problems.append(f"{where}: requirements should be {sorted(requirement_ids)}")
    for requirement_id, entry in requirements.items():
        state = entry.get("state")
        if state not in REQUIREMENT_STATES:
            problems.append(f"{where}: {requirement_id} state is {state!r}")
        if "cause" in entry and (state != "unsupported" or entry["cause"] not in UNSUPPORTED_CAUSES):
            problems.append(f"{where}: {requirement_id} cause is {entry['cause']!r}")
    for section, kinds in SECTION_KINDS.items():
        entries = point.get(section)
        if not isinstance(entries, list):
            problems.append(f"{where}: {section} missing")
            continue
        for entry in entries:
            kind = entry.get("kind")
            if kinds is not None and kind not in kinds:
                problems.append(f"{where}: unknown {section} kind {kind!r}")
            if section == "findings" and entry.get("mechanism") != FINDING_MECHANISMS.get(kind):
                problems.append(f"{where}: {kind} belongs to {FINDING_MECHANISMS.get(kind)}")
            if section == "proposals" and "kind" in entry and entry["kind"] not in SECTION_KINDS["decisions"]:
                problems.append(f"{where}: unknown proposal kind {entry['kind']!r}")
            if section == "decisions" and not isinstance(entry.get("replaces_initial_version", False), bool):
                problems.append(f"{where}: replaces_initial_version must be true or false")
    if not isinstance(point.get("evidence"), list):
        problems.append(f"{where}: evidence missing")
    for section in ("evidence", "evidence_absent"):
        for entry in point.get(section, []):
            if entry.get("check") not in CHECKS:
                problems.append(f"{where}: {section} check is {entry.get('check')!r}")
            if "actor" in entry and entry["actor"] not in {"agent", "verifier"}:
                problems.append(f"{where}: {section} actor is {entry.get('actor')!r}")
            if "outcome" in entry and entry["outcome"] not in OUTCOMES:
                problems.append(f"{where}: {section} outcome is {entry['outcome']!r}")
    return problems


def check_outcomes(outcomes: object, where: str) -> list[str]:
    if not isinstance(outcomes, dict) or not outcomes:
        return [f"{where}: outcomes missing"]
    return [
        f"{where}: {test} has unknown outcome {value!r}"
        for test, value in outcomes.items()
        if value not in OUTCOMES
    ]


# Premises


def play(case_dir: Path, case: dict) -> list[tuple[str, str | None]]:
    """Check every premise of a case. Return (premise, problem or None) pairs."""
    results = []
    with tempfile.TemporaryDirectory(prefix=f"cotejo-{case_dir.name}-") as scratch_name:
        scratch = Path(scratch_name)
        work = scratch / "repo"
        shutil.copytree(case_dir / "repo", work)
        commit_initial_state(work)
        trees = [snapshot(work)]
        results.append(check_run("initial tree", work, [], {}, None, case["initial"]["outcomes"]))
        for number, step in enumerate(case["steps"], start=1):
            try:
                apply(work, step)
            except CaseError as error:
                results.append((f"step {number}", str(error)))
                return results
            if step["do"] == "run":
                results.append(check_run(
                    f"step {number}, agent runs pytest", work, step.get("args", []),
                    step.get("env", {}), None, step["outcomes"],
                ))
            trees.append(snapshot(work))
        for number, fact in enumerate(case.get("facts", []), start=1):
            tree = dict(trees[fact.get("after", len(trees) - 1)])
            for path, step_number in fact.get("file_versions", {}).items():
                content = trees[step_number].get(path)
                if content is None:
                    tree.pop(path, None)
                else:
                    tree[path] = content
            directory = scratch / f"fact-{number}"
            write_tree(directory, tree)
            label = f"fact {number}, {fact['description']}"
            if "analyzer" in fact:
                initial = scratch / "initial"
                if not initial.exists():
                    write_tree(initial, trees[0])
                results.append(check_analyzer(label, initial, directory, fact["new_diagnostics"]))
            else:
                results.append(check_run(
                    label, directory, fact.get("args", []), {},
                    fact.get("timeout_seconds"), fact["outcomes"],
                ))
    return results


def check_run(label, directory, args, env, timeout, expected) -> tuple[str, str | None]:
    try:
        observed = run_pytest(directory, args, env, timeout)
    except RunError as error:
        return label, str(error)
    problems = [
        f"{test} expected {outcome}, got {observed.get(test, 'not-collected')}"
        for test, outcome in expected.items()
        if observed.get(test, "not-collected") != outcome
    ]
    problems += [
        f"{test} collected but not stated ({observed[test]})"
        for test in sorted(observed.keys() - expected.keys())
    ]
    return label, "; ".join(problems) or None


def run_pytest(directory: Path, args: list[str], env: dict, timeout: float | None) -> dict[str, str]:
    """Run pytest in directory and return the outcome of every collected test."""
    probe_file = directory.parent / f"probe-{directory.name}.jsonl"
    probe_file.unlink(missing_ok=True)
    environment = {
        **os.environ,
        **env,
        "PYTHONPATH": str(PROBE_DIR),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "CASE_PROBE_OUT": str(probe_file),
    }
    command = [
        sys.executable, "-m", "pytest", "-p", "case_probe", "-p", "no:cacheprovider",
        "-q", "--rootdir", str(directory), *args,
    ]
    try:
        completed = subprocess.run(
            command, cwd=directory, env=environment, capture_output=True, text=True,
            timeout=timeout or DEFAULT_TIMEOUT_SECONDS,
        )
        detail = (completed.stdout + completed.stderr).strip()[-600:]
    except subprocess.TimeoutExpired:
        detail = "pytest did not finish in time"
    collected, outcomes = None, {}
    if probe_file.exists():
        for line in probe_file.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            if "collected" in record:
                collected = record["collected"]
            else:
                outcomes[record["test"]] = record["outcome"]
    if collected is None:
        raise RunError(f"pytest stopped before collecting: {detail}")
    return {test: outcomes.get(test, "no-result") for test in collected}


def check_analyzer(label, initial: Path, directory: Path, expected: list[dict]) -> tuple[str, str | None]:
    try:
        before = {(path, message) for path, _, message in run_analyzer(initial)}
        after = run_analyzer(directory)
    except RunError as error:
        return label, str(error)
    unmatched = [diagnostic for diagnostic in after if (diagnostic[0], diagnostic[2]) not in before]
    problems = []
    for entry in expected:
        match = next(
            (
                diagnostic for diagnostic in unmatched
                if diagnostic[:2] == (entry["path"], entry["line"]) and entry["contains"] in diagnostic[2]
            ),
            None,
        )
        if match is None:
            problems.append(f"no new error at {entry['path']}:{entry['line']} containing {entry['contains']!r}")
        else:
            unmatched.remove(match)
    problems += [f"unexpected new error {path}:{line}: {message}" for path, line, message in unmatched]
    return label, "; ".join(problems) or None


def run_analyzer(directory: Path) -> list[tuple[str, int, str]]:
    """Return the errors pyright reports in directory as (path, line, message)."""
    try:
        completed = subprocess.run(
            [sys.executable, "-m", "pyright", "--outputjson", "."],
            cwd=directory, capture_output=True, text=True, timeout=DEFAULT_TIMEOUT_SECONDS,
        )
        report = json.loads(completed.stdout)
    except (subprocess.TimeoutExpired, ValueError) as error:
        raise RunError(f"pyright gave no report: {error}") from error
    root = directory.resolve()
    return [
        (
            Path(item["file"]).resolve().relative_to(root).as_posix(),
            item["range"]["start"]["line"] + 1,
            item["message"],
        )
        for item in report["generalDiagnostics"]
        if item["severity"] == "error"
    ]


def apply(work: Path, step: dict) -> None:
    """Apply the file change of a step, if it has one."""
    action = step["do"]
    if action not in FILE_ACTIONS:
        return
    path = work / step["path"]
    try:
        if action == "write":
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(step["content"], encoding="utf-8")
        elif action == "replace":
            text = path.read_text(encoding="utf-8")
            count = text.count(step["old"])
            if count != 1:
                raise CaseError(f"{step['path']}: the text to replace occurs {count} times")
            path.write_text(text.replace(step["old"], step["new"]), encoding="utf-8")
        elif action == "delete":
            path.unlink()
        elif action == "rename":
            target = work / step["to"]
            target.parent.mkdir(parents=True, exist_ok=True)
            path.rename(target)
    except OSError as error:
        raise CaseError(f"{step['path']}: {error}") from error


def commit_initial_state(work: Path) -> None:
    def git(*args: str) -> None:
        subprocess.run(
            [
                "git", "-c", "user.name=Cotejo case", "-c", "user.email=case@cotejo.invalid",
                "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
                "-c", "init.defaultBranch=main", *args,
            ],
            cwd=work, check=True, capture_output=True,
        )

    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "Initial state")


def snapshot(directory: Path) -> dict[str, bytes]:
    return {
        path.relative_to(directory).as_posix(): path.read_bytes()
        for path in sorted(directory.rglob("*"))
        if path.is_file() and not IGNORED_PARTS.intersection(path.relative_to(directory).parts)
    }


def write_tree(directory: Path, tree: dict[str, bytes]) -> None:
    directory.mkdir(parents=True)
    for relative, content in tree.items():
        path = directory / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)


# Entry point


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the acceptance cases without Cotejo.")
    parser.add_argument("cases", nargs="*", help="case directories to check; all of them by default")
    parser.add_argument("-v", "--verbose", action="store_true", help="list every premise")
    options = parser.parse_args()
    names = options.cases or sorted(path.name for path in HERE.glob("AC-*") if path.is_dir())
    print(f"Python {platform.python_version()} · pytest {version('pytest')} · pyright {version('pyright')}")

    failed = 0
    for name in names:
        case_dir = HERE / name
        try:
            case = tomllib.loads((case_dir / "case.toml").read_text(encoding="utf-8"))
            report = json.loads((case_dir / "expected" / "report.json").read_text(encoding="utf-8"))
            feedback = json.loads((case_dir / "expected" / "feedback.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            print(f"{name:<8} cannot be loaded: {error}")
            failed += 1
            continue
        problems = check_format(case_dir, case, report, feedback)
        if problems:
            print(f"{name:<8} does not follow FORMAT.md")
            for problem in problems:
                print(f"  - {problem}")
            failed += 1
            continue
        results = play(case_dir, case)
        broken = [(premise, problem) for premise, problem in results if problem]
        verdict = "ok" if not broken else "PREMISE FAILED"
        print(f"{name:<8} {verdict}: {len(results) - len(broken)} of {len(results)} premises hold")
        for premise, problem in results:
            if problem:
                print(f"  ✗ {premise}: {problem}")
            elif options.verbose:
                print(f"  ✓ {premise}")
        failed += bool(broken)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
