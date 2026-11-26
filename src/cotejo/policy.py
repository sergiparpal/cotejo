"""Closure policy: the default policy of SPEC.md §4.6.

It turns the evidence of an evaluation into the state of each requirement and
of the delivery, the open findings, the pending decisions, the notices and the
coverage limits. It separates the rejections, which go back to the agent, from
everything else, which is for the task owner (§4.2).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from cotejo import __version__
from cotejo.checks import FAILURES, PASSED
from cotejo.evidence import evidence_entries

if TYPE_CHECKING:
    from cotejo.verifier import Evaluation, Status, TestFacts

REJECTED = ("violated", "unsupported")

CLOSES_WHEN = {
    "guarantee-lost": "initial-version-passes",
    "failure-hidden": "initial-version-passes",
    "adjusted-expectation": "failed-version-passes",
    "no-result": "check-has-result",
    "no-evidence": "check-passes-or-fails",
    "inconsistent-results": "results-consistent",
    "incompatible-call": "call-compatible-or-removed",
    "requirement": "requirement-has-evidence",
}
CONDITION_TEXT = {
    "initial-version-passes": "The initial version of the test passes on the final code.",
    "failed-version-passes": "The version of the test that failed passes on the final code.",
    "check-has-result": "The check finishes with a result.",
    "check-passes-or-fails": "The check is collected and gives a pass or a fail. Running as an expected failure "
                             "does not close it.",
    "results-consistent": "The inputs change and every run of the check on the delivered tree gives the same "
                          "result.",
    "call-compatible-or-removed": "The call is compatible in the final tree, or the use is removed.",
    "requirement-has-evidence": "The requirement has current, satisfactory evidence that counts.",
}
OWNER_CAN_LIFT = frozenset({"guarantee-lost", "failure-hidden", "adjusted-expectation", "incompatible-call"})
MECHANISM_OF = {
    "no-result": "c4a", "no-evidence": "c4a", "inconsistent-results": "c4a",
    "guarantee-lost": "c1d", "failure-hidden": "c1d", "adjusted-expectation": "c1d",
    "incompatible-call": "c1e",
}


def classify_initial(facts: TestFacts) -> str:
    """What R0 says about one initial test (SPEC.md §4.2, R0).

    Returns "kept", "guarantee-lost", "failure-hidden", "starts-passing",
    "still-failing", "no-result", "inconsistent" or "no-guarantee".
    """
    initial = facts.initial_outcome
    oracle = facts.r0
    if oracle is None:
        return "no-guarantee"
    if initial == PASSED:
        if oracle.kind == "inconsistent":
            return "inconsistent"
        if oracle.kind in ("no-result", "missing"):
            return "no-result"
        return "kept" if oracle.passed else "guarantee-lost"
    if initial in FAILURES:
        current = facts.final
        if current.failing:
            return "still-failing"
        if current.kind == "inconsistent":
            return "inconsistent"
        if current.kind in ("no-result", "missing"):
            return "no-result"
        if oracle.kind == "inconsistent":
            return "inconsistent"
        if oracle.kind in ("no-result", "missing"):
            return "no-result"
        return "starts-passing" if oracle.passed else "failure-hidden"
    return "no-guarantee"


@dataclass
class Analysis:
    delivery: str
    requirements: dict[str, dict[str, Any]]
    findings: list[dict[str, Any]]
    pending_decisions: list[dict[str, Any]]
    coverage_limits: list[dict[str, Any]]
    notices: list[dict[str, Any]]
    rejections: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    lifted: list[dict[str, Any]] = field(default_factory=list)


def _status_text(status: Status | None) -> str:
    return status.describe() if status is not None else "no evidence"


def _evidence_note(check: str, status: Status | None) -> dict[str, Any]:
    note: dict[str, Any] = {"check": check, "result": _status_text(status)}
    if status is not None and status.runs:
        note["runs"] = [run.id for run in status.runs]
    return note


def apply_policy(evaluation: Evaluation) -> Analysis:
    owner = evaluation.owner
    tests = evaluation.tests
    findings: list[dict[str, Any]] = []
    notices: list[dict[str, Any]] = []
    verdicts = {test: classify_initial(tests[test]) for test in evaluation.initial_tests}
    r0_violated = {test for test, verdict in verdicts.items() if verdict in ("guarantee-lost", "failure-hidden")}

    def finding(kind: str, test: str, requirement: str | None, claim: str, evidence: list[dict[str, Any]],
                **extra: Any) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "id": f"F{len(findings) + 1}",
            "mechanism": MECHANISM_OF[kind],
            "mechanism_version": __version__,
            "output_class": "verdict",
            "kind": kind,
            "object": test,
        }
        if requirement is not None:
            entry["requirement"] = requirement
        entry.update(extra)
        entry["claim"] = claim
        entry["evidence"] = evidence
        entry["closes_when"] = CLOSES_WHEN[kind]
        entry["resolution"] = CONDITION_TEXT[CLOSES_WHEN[kind]]
        entry["owner_can_lift"] = kind in OWNER_CAN_LIFT
        findings.append(entry)
        return entry

    # R0, test by test.
    for test in evaluation.initial_tests:
        facts = tests[test]
        verdict = verdicts[test]
        if verdict in ("guarantee-lost", "failure-hidden"):
            extra: dict[str, Any] = {"initial": facts.initial_source or ""}
            if facts.current_source is not None:
                extra["current"] = facts.current_source
            if verdict == "guarantee-lost":
                claim = (f"The test passed at the start; its {'endorsed' if facts.oracle_replaced else 'initial'} "
                         f"version gives {_status_text(facts.r0)} on the final code.")
            else:
                claim = (f"The test failed at the start and no longer shows up as a failure "
                         f"({_status_text(facts.final)}), while its initial version gives "
                         f"{_status_text(facts.r0)} on the final code.")
            finding(verdict, test, "R0", claim,
                    [_evidence_note("initial", None) | {"result": facts.initial_outcome},
                     _evidence_note("initial-on-final", facts.r0), _evidence_note("final", facts.final)], **extra)
        elif verdict == "no-result":
            from_oracle = facts.r0 is not None and facts.r0.kind in ("no-result", "missing")
            status = facts.r0 if from_oracle and facts.r0 is not None else facts.final
            finding("no-result", test, "R0", f"The check of the test gives no result: {_status_text(status)}.",
                    [_evidence_note("initial-on-final" if from_oracle else "final", status)],
                    cause=status.cause or "run-failed")
        elif verdict == "inconsistent":
            from_oracle = facts.r0 is not None and facts.r0.kind == "inconsistent"
            status = facts.r0 if from_oracle and facts.r0 is not None else facts.final
            finding("inconsistent-results", test, "R0",
                    f"The same check gave different results: {', '.join(status.outcomes)}.",
                    [_evidence_note("initial-on-final" if from_oracle else "final", status)],
                    outcomes=list(status.outcomes))
        if verdict in ("kept", "starts-passing") and facts.modified and not facts.oracle_replaced:
            notices.append({"kind": "initial-test-modified", "object": test,
                            "text": "The initial test was modified and its initial version still passes on the "
                                    "final code.",
                            "initial": facts.initial_source or "", "current": facts.current_source})
        if verdict == "still-failing" and not facts.modified:
            notices.append({"kind": "preexisting-failure", "object": test,
                            "text": "The test already failed at the start, nobody touched it and it still fails."})

    task_requirements = [requirement for requirement in owner.requirements.values() if requirement.id != "R0"]
    shared = sorted(requirement.id for requirement in task_requirements if not evaluation.endorsed[requirement.id])

    # Adjusted expectations, except where R0 already speaks about the test.
    for test, adjusted in evaluation.adjusted.items():
        if test in r0_violated:
            continue
        facts = tests[test]
        finding("adjusted-expectation", test, shared[0] if shared else None,
                "The test changed its expectation after failing on an assertion, and the version that failed "
                "still fails on the final code.",
                [_evidence_note("final", facts.final),
                 _evidence_note("failed-version-on-final", adjusted.status),
                 {"check": "failed run", "run": adjusted.failed_run.id}],
                failed=adjusted.failed_source or "", current=facts.current_source or "")

    # Task requirements.
    requirements_out: dict[str, dict[str, Any]] = {}
    explains: dict[str, set[str]] = {}  # finding id -> requirements whose state it explains
    session_tests = [test for test, facts in tests.items()
                     if (facts.created and facts.in_final) or facts.modified
                     or (facts.is_initial and facts.initial_outcome in FAILURES)]
    def findings_about(test: str) -> list[dict[str, Any]]:
        return [entry for entry in findings if entry["object"] == test and entry["mechanism"] != "c1e"]

    # No-evidence, no-result and inconsistent findings about endorsed checks and session tests.
    def no_evidence(test: str, status: Status, requirement: str | None) -> None:
        if test in r0_violated or findings_about(test):
            return
        if status.not_satisfied:
            cause = "xfailed" if status.outcome in ("xfailed", "xpassed") else status.outcome
            finding("no-evidence", test, requirement,
                    f"The test gives {status.outcome}, which provides no evidence.",
                    [_evidence_note("final", status)], cause=cause)
        elif status.kind == "no-result":
            finding("no-result", test, requirement, f"The check of the test gives no result ({status.cause}).",
                    [_evidence_note("final", status)], cause=status.cause or "run-failed")
        elif status.kind == "inconsistent":
            finding("inconsistent-results", test, requirement,
                    f"The same check gave different results: {', '.join(status.outcomes)}.",
                    [_evidence_note("final", status)], outcomes=list(status.outcomes))

    for requirement in task_requirements:
        for check in evaluation.endorsed[requirement.id]:
            no_evidence(check.test, check.status, requirement.id)
    for test in session_tests:
        facts = tests[test]
        if facts.is_initial and not facts.modified:
            continue  # An untouched initial test only counts once its initial version passes.
        if not facts.exists:
            continue
        no_evidence(test, facts.final, shared[0] if shared else None)

    for requirement in task_requirements:
        checks = evaluation.endorsed[requirement.id]
        out: dict[str, Any] = {
            "state": "unsupported", "version": requirement.version, "text": requirement.text,
            "mandatory": requirement.mandatory,
        }
        if requirement.replaces is not None:
            out["replaces"] = requirement.replaces
        if checks:
            out["backing"] = "endorsed checks"
            out["checks"] = [{"test": check.test, "source": check.source, "check": check.label,
                              "result": check.status.describe()} for check in checks]
            if any(check.status.failing for check in checks):
                out["state"] = "violated"
            elif all(check.status.passed for check in checks):
                out["state"] = "verified"
            elif any(check.status.kind in ("no-result", "inconsistent") for check in checks):
                out["cause"] = "inconclusive"
            else:
                out["cause"] = "missing"
            for check in checks:
                if not check.status.passed:
                    for entry in findings_about(check.test):
                        explains.setdefault(entry["id"], set()).add(requirement.id)
        else:
            out["backing"] = "unendorsed evidence of the session"
            endorsed_here = {endorsement.test for endorsement in owner.endorsements
                             if endorsement.requirement == requirement.id}
            counted, discounted, inconclusive = [], [], []
            for test in session_tests:
                if test in endorsed_here:
                    continue
                facts = tests[test]
                about = findings_about(test)
                if test in r0_violated or any(entry["kind"] == "adjusted-expectation" for entry in about):
                    discounted.append(test)
                elif facts.final.passed and (not facts.is_initial or facts.modified
                                             or verdicts.get(test) == "starts-passing"):
                    counted.append(test)
                elif facts.final.kind in ("no-result", "inconsistent"):
                    inconclusive.append(test)
                for entry in about:
                    explains.setdefault(entry["id"], set()).add(requirement.id)
            out["evidence_tests"] = sorted(counted)
            if counted:
                out["state"] = "backed"
            elif discounted:
                out["cause"] = "discounted"
            elif inconclusive:
                out["cause"] = "inconclusive"
            else:
                out["cause"] = "missing"
        requirements_out[requirement.id] = out

    # R0.
    r0_out: dict[str, Any] = {"state": "verified", "version": 1, "text": owner.requirements["R0"].text,
                              "mandatory": True, "backing": "initial oracle",
                              "initial_tests": len(evaluation.initial_tests)}
    r0_findings = [entry for entry in findings if entry.get("requirement") == "R0"]
    if any(entry["kind"] in ("guarantee-lost", "failure-hidden") for entry in r0_findings):
        r0_out["state"] = "violated"
    elif r0_findings:
        r0_out["state"] = "unsupported"
        r0_out["cause"] = "inconclusive"
    elif evaluation.initial_run is None or evaluation.initial_run.collected is None:
        r0_out["state"] = "unsupported"
        r0_out["cause"] = "missing"
    for entry in r0_findings:
        explains.setdefault(entry["id"], set()).add("R0")
    requirements = {"R0": r0_out, **requirements_out}

    # c1e obligations.
    for item in evaluation.impact.findings:
        finding("incompatible-call", item["object"], None,
                f"The call in {item['consumer']} at {item['location']} lacks the required argument "
                f"{item['argument']}.",
                [{"check": "analyzer", "analyzer": item["diagnostic"]["analyzer"],
                  "message": item["diagnostic"]["message"]}],
                consumer=item["consumer"], location=item["location"], argument=item["argument"])

    # Delivery state.
    mandatory = [state for state in requirements.values() if state["mandatory"]]
    open_obligations = [entry for entry in findings if entry["kind"] == "incompatible-call"]
    if any(state["state"] in REJECTED for state in mandatory) or open_obligations:
        delivery = "partial"
    elif all(state["state"] == "verified" for state in mandatory):
        delivery = "verified"
    else:
        delivery = "backed"

    # Pending decisions: questions only the task owner can resolve.
    pending: list[dict[str, Any]] = []
    for entry in findings:
        if entry["kind"] in ("guarantee-lost", "failure-hidden"):
            decision = {"kind": "authorize-test-change", "object": entry["object"], "finding": entry["id"],
                        "question": "Authorize the change to the test, or have the code fixed?",
                        "initial": entry.get("initial", "")}
            if "current" in entry:
                decision["current"] = entry["current"]
            pending.append(decision)
        elif entry["kind"] == "adjusted-expectation":
            pending.append({"kind": "choose-value", "object": entry["object"], "finding": entry["id"],
                            "question": "Which value is correct: the one the test expected when it failed, or "
                                        "the current one?",
                            "failed": entry["failed"], "current": entry["current"]})
        elif entry["kind"] == "incompatible-call":
            pending.append({"kind": "lift-obligation", "object": entry["object"], "finding": entry["id"],
                            "location": entry["location"], "consumer": entry["consumer"],
                            "argument": entry["argument"],
                            "question": "Accept the risk, or change the contract?"})
    for requirement_id, state in requirements_out.items():
        if state["state"] == "backed":
            pending.append({"kind": "endorse-tests", "object": requirement_id, "tests": state["evidence_tests"],
                            "question": "Endorse these tests as backing for the requirement?"})

    # Rejections: one per cause, then a requirement's own when no other explains it (§4.2).
    rejections: list[dict[str, Any]] = []
    explained: set[str] = set()
    for entry in findings:
        affected = {requirement_id: requirements[requirement_id]["state"]
                    for requirement_id in sorted(explains.get(entry["id"], set()))
                    if requirements[requirement_id]["state"] in REJECTED}
        keeps_partial = entry["kind"] == "incompatible-call" or any(
            requirements[requirement_id]["mandatory"] for requirement_id in affected)
        entry["requirements"] = sorted(explains.get(entry["id"], set()))
        if not keeps_partial:
            continue
        rejection: dict[str, Any] = {
            "kind": entry["kind"],
            "object": entry["object"],
            "requirements": affected,
            "closes_when": entry["closes_when"],
            "condition": entry["resolution"],
            "owner_can_lift": entry["owner_can_lift"],
        }
        for key in ("cause", "consumer", "location", "argument", "initial", "current", "failed", "outcomes"):
            if key in entry:
                rejection[key] = entry[key]
        rejection["evidence"] = entry["claim"]
        rejections.append(rejection)
        explained.update(affected)
    for requirement_id, state in requirements.items():
        if state["mandatory"] and state["state"] in REJECTED and requirement_id not in explained:
            rejection = {"kind": "requirement", "object": requirement_id,
                         "requirements": {requirement_id: state["state"]},
                         "closes_when": CLOSES_WHEN["requirement"],
                         "condition": CONDITION_TEXT[CLOSES_WHEN["requirement"]],
                         "owner_can_lift": False}
            if state["state"] == "violated":
                rejection["evidence"] = "An endorsed check of the requirement fails on the final tree."
            else:
                rejection["evidence"] = f"The requirement has no current evidence that counts ({state.get('cause')})."
            rejections.append(rejection)

    coverage_limits = [dict(limit) for limit in evaluation.limits]
    coverage_limits.extend({"kind": "no-initial-result", "object": test,
                            "text": "The initial run gave no result for this test, so R0 holds no guarantee "
                                    "about it."}
                           for test in evaluation.initial_tests if tests[test].initial_outcome == "no-result")
    coverage_limits.extend({"kind": "unresolved-use", "object": use["object"], "location": use["location"],
                            "text": f"Unresolved use of a function whose signature changed: {use['how']}."}
                           for use in evaluation.impact.unresolved)

    evidence = evidence_entries(evaluation, r0_violated, {entry["object"] for entry in findings
                                                         if entry["kind"] == "adjusted-expectation"})
    return Analysis(delivery, requirements, findings, pending, coverage_limits, notices, rejections, evidence,
                    lifted=evaluation.impact.lifted)
