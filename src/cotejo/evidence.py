"""The evidence section of a report: which runs each result depends on.

Every run that has a result for a required test gives one entry, labelled by
the tree it ran on compared with the checkpoint's final tree, taking the first
label that fits: final, initial, initial-on-final, failed-version-on-final,
intermediate (acceptance/FORMAT.md, "Evidence").

The checks the verifier evaluated at the checkpoint give one more entry for
each run that has their inputs, labelled by what the check checks: the initial
oracle and the task owner's versions of a test on the final code are
initial-on-final, and the recorded failed versions are failed-version-on-final.
When the code did not change, the tree of the initial oracle on the final code
is also the initial tree, so the same run can appear both as initial and, for
the check that the closure evaluated with it, as initial-on-final.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from cotejo import testversions
from cotejo.checks import PASSED, Run

if TYPE_CHECKING:
    from cotejo.verifier import Evaluation


def evidence_entries(evaluation: Evaluation, discounted_by_r0: set[str], adjusted: set[str]) -> list[dict[str, Any]]:
    store = evaluation.session.store
    final = evaluation.final_fingerprints
    initial = evaluation.initial_fingerprints
    initial_tests = set(evaluation.initial_tests)
    tests = evaluation.tests

    endorsed_versions: dict[str, set[str]] = {}
    for test in evaluation.initial_tests:
        version = tests[test].oracle_version
        if version is not None:
            endorsed_versions.setdefault(test, set()).add(version)
    for checks in evaluation.endorsed.values():
        for check in checks:
            if check.version is not None:
                endorsed_versions.setdefault(check.test, set()).add(check.version)

    versions: dict[tuple[str, str], str | None] = {}

    def version_in(run: Run, test: str) -> str | None:
        digest = run.files.get(tests[test].file)
        if digest is None:
            return None
        key = (digest, test)
        if key not in versions:
            text = store.blob(digest).decode("utf-8", "replace") if store.has_blob(digest) else None
            versions[key] = testversions.version_of(text, test)
        return versions[key]

    def content_label(run: Run, test: str) -> str:
        fingerprints = run.fingerprints
        if fingerprints == final:
            return "final"
        if fingerprints == initial:
            return "initial"
        rest_is_final = all(fingerprints.get(kind) == final.get(kind) for kind in ("code", "config", "env"))
        digest = run.files.get(tests[test].file)
        if rest_is_final and test in initial_tests and digest == evaluation.initial_files.get(tests[test].file):
            return "initial-on-final"
        if rest_is_final and digest in evaluation.failed_versions.get(test, set()):
            return "failed-version-on-final"
        return "intermediate"

    entries: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()

    def add(run: Run, test: str, label: str, outcome: str, counts: bool) -> None:
        key = (test, label, run.id)
        if key in seen:
            return
        seen.add(key)
        entries.append({
            "test": test,
            "check": label,
            "outcome": outcome,
            "actor": run.actor,
            "run": run.id,
            "purpose": run.purpose,
            "endorsed": version_in(run, test) in endorsed_versions.get(test, set()),
            "counts_as_backing": counts,
            "fingerprints": run.fingerprints,
        })

    for run in evaluation.runs:
        for test in tests:
            outcome = run.result(test)
            if outcome is None:
                continue
            label = content_label(run, test)
            counts = (label == "final" and outcome == PASSED and tests[test].final.passed
                      and test not in discounted_by_r0 and test not in adjusted)
            add(run, test, label, outcome, counts)

    for check in evaluation.checks:
        if check.role == "final" or check.fingerprints == final:
            continue
        for run in check.runs:
            for test in check.tests:
                outcome = run.result(test)
                if outcome is None or test not in tests:
                    continue
                if check.role == "initial-oracle":
                    status = tests[test].r0
                    counts = outcome == PASSED and status is not None and status.passed
                elif check.role == "endorsed":
                    counts = outcome == PASSED and any(
                        item.test == test and item.status.passed
                        for items in evaluation.endorsed.values() for item in items)
                else:
                    counts = False
                add(run, test, check.label, outcome, counts)
    return entries
