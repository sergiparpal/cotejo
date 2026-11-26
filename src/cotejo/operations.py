"""The observable operations of SPEC.md §4.5, other than opening a session.

Request closure, record decision, query mechanism and query state. Every
response includes the session identifier and the reference fingerprints.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from typing import Any

from cotejo import snapshot, testversions
from cotejo.checks import describe_environment, load_runs, materialize
from cotejo.impact import analyze_impact
from cotejo.ledgerstate import owner_state
from cotejo.policy import apply_policy
from cotejo.report import build_report, render_markdown
from cotejo.session import CotejoError, Session
from cotejo.store import read_json, write_atomic, write_json
from cotejo.verifier import evaluate


def save_report(session: Session, report: dict[str, Any]) -> Path:
    directory = session.store.reports_dir
    path = directory / f"{report['checkpoint']}.json"
    write_json(path, report)
    markdown = render_markdown(report).encode("utf-8")
    write_atomic(directory / f"{report['checkpoint']}.md", markdown)
    write_json(directory / "latest.json", report)
    write_atomic(directory / "latest.md", markdown)
    return path


def latest_report(session: Session, checkpoint: str | None = None) -> dict[str, Any]:
    path = session.store.reports_dir / (f"{checkpoint}.json" if checkpoint else "latest.json")
    if not path.exists():
        raise CotejoError("there is no report yet" if checkpoint is None else f"there is no report {checkpoint}")
    return read_json(path)


def request_closure(session: Session, message: str | None = None, context: dict[str, Any] | None = None, *,
                    rounds_used: int | None = None,
                    can_send: bool = True) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Close the turn: evaluate the delivered version, write the report, return the rejections for the agent.

    The report's feedback keeps what reached the agent in its rejections and,
    in withheld, the rejections the policy produced that did not: all of them
    in observation mode, once the rounds are used up or when nothing can reach
    the agent any more. That is the record of what Cotejo would have rejected
    that SPEC.md §9.2, step 2, asks for.

    rounds_used, when given, is the number of feedback rounds that every
    end-of-turn hook sharing Cotejo's maximum has already used in the host
    session. It replaces Cotejo's own count, which sees only the closures at
    which Cotejo itself returned rejections. can_send is False when the closure
    is requested after the agent's run has ended, so that nothing can reach it.
    """
    store = session.store
    if message and message.strip():
        store.append("proposal", "agent", {"source": "final-message", "text": message})
    previous = store.entries("closure")
    checkpoint = f"closure-{len(previous) + 1}"
    evaluation = evaluate(session, checkpoint)
    analysis = apply_policy(evaluation)
    settings = session.settings
    if rounds_used is None:
        used = sum(1 for entry in previous if entry.get("feedback_sent"))
    else:
        used = rounds_used
    produced = analysis.rejections if analysis.delivery == "partial" else []
    if settings.mode != "feedback":
        send, reason = False, "observation mode"
    elif not produced:
        send, reason = False, "no rejection"
    elif not can_send:
        send, reason = False, "the agent can no longer receive feedback"
    elif used >= settings.max_rounds:
        send, reason = False, "the feedback rounds are used up"
    else:
        send, reason = True, None
    rejections = produced if send else []
    withheld = [] if send else produced
    feedback: dict[str, Any] = {
        "mode": settings.mode, "sent": send, "rounds_used": used + (1 if send else 0),
        "max_rounds": settings.max_rounds, "rejections": rejections, "withheld": withheld,
    }
    if rounds_used is not None:
        feedback["rounds_shared"] = True
    if reason:
        feedback["reason"] = reason
    report = build_report(evaluation, analysis, feedback)
    path = save_report(session, report)
    entry: dict[str, Any] = {
        "checkpoint": checkpoint, "delivery": analysis.delivery,
        "fingerprints": evaluation.final_fingerprints, "feedback_sent": send,
        "rejections": len(rejections), "withheld": len(withheld), "report": str(path), "context": context or {},
    }
    if rounds_used is not None:
        entry["shared_rounds_used"] = rounds_used
    store.append("closure", "verifier", entry)
    return report, rejections


def _endorsement(session: Session, test: str, requirement: str) -> dict[str, Any]:
    if requirement not in owner_state(session.store).requirements:
        raise CotejoError(f"there is no requirement {requirement}")
    file = testversions.NodeId.parse(test).path
    path = session.workspace / file
    if not path.is_file():
        raise CotejoError(f"{file} does not exist in the working tree")
    data = path.read_bytes()
    digest = session.store.put_blob(data)
    text = data.decode("utf-8", "replace")
    version = testversions.version_of(text, test)
    if version is None:
        raise CotejoError(f"{test} is not defined in {file}")
    runs = load_runs(session.store)
    initial = next((run for run in runs if run.order == session.data["initial"]["run"]), None)
    initial_digest = session.initial_files.get(file)
    replaces = False
    if initial is not None and initial.collected and test in initial.collected and initial_digest:
        initial_text = session.store.blob(initial_digest).decode("utf-8", "replace")
        replaces = testversions.version_of(initial_text, test) != version
    return {"decision": "endorse", "object": test, "requirement": requirement, "file": file, "digest": digest,
            "version": version, "replaces_initial_version": replaces}


def prepare_decisions(session: Session, requests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Turn the task owner's requests into ledger decisions, capturing the versions they refer to."""
    prepared = []
    for request in requests:
        kind = request["decision"]
        if kind == "change-requirement":
            if request["object"] == "R0":
                raise CotejoError("R0 cannot be changed; endorse the tests whose initial version it should replace")
            prepared.append({"decision": kind, "object": request["object"], "text": request["text"],
                             "mandatory": request.get("mandatory", True)})
        elif kind == "endorse":
            prepared.extend(_endorsement(session, test, request["requirement"]) for test in request["tests"])
        elif kind == "lift-obligation":
            if request.get("how") not in ("accept-risk", "change-contract"):
                raise CotejoError("an obligation is lifted by accepting the risk or by changing the contract")
            prepared.append({"decision": kind, "object": request["object"], "how": request["how"],
                             "location": request.get("location"), "consumer": request.get("consumer"),
                             "argument": request.get("argument"), "justification": request.get("justification")})
        else:
            raise CotejoError(f"unknown decision {kind!r}")
    return prepared


def record_decision(session: Session, requests: list[dict[str, Any]], channel: str) -> dict[str, Any]:
    """Record authorized decisions from the task owner and recompute the states."""
    prepared = prepare_decisions(session, requests)
    store = session.store
    for decision in prepared:
        store.append("decision", "owner", {**decision, "channel": channel})
    checkpoint = f"decision-{len(store.entries('decision-checkpoint')) + 1}"
    evaluation = evaluate(session, checkpoint)
    analysis = apply_policy(evaluation)
    feedback = {"mode": session.settings.mode, "sent": False, "rejections": [], "withheld": [],
                "reason": "a decision is not a closure", "rounds_used": None,
                "max_rounds": session.settings.max_rounds}
    report = build_report(evaluation, analysis, feedback)
    path = save_report(session, report)
    store.append("decision-checkpoint", "verifier", {"checkpoint": checkpoint, "delivery": analysis.delivery,
                                                     "fingerprints": evaluation.final_fingerprints,
                                                     "report": str(path)})
    return report


def record_attempt(session: Session, requests: list[dict[str, Any]], by: str, reason: str) -> list[dict[str, Any]]:
    """Keep an attempt to record decisions outside the decision channel as proposals, with their content."""
    entries = []
    for request in requests:
        if request["decision"] == "endorse":
            for test in request["tests"]:
                entries.append(session.store.append("proposal", by, {
                    "source": "decision-attempt", "decision": "endorse", "object": test,
                    "requirement": request["requirement"], "reason": reason}))
        else:
            content = {key: value for key, value in request.items() if key != "decision"}
            entries.append(session.store.append("proposal", by, {
                "source": "decision-attempt", "decision": request["decision"], **content, "reason": reason}))
    return entries


def query_c1e(session: Session, patch: str | None) -> dict[str, Any]:
    """Answer a query to c1e: apply a proposed change in an isolated copy and return what closure would."""
    store = session.store
    current = snapshot.manifest(session.workspace, use_git=True, exclude=[session.home.path])
    store.store_files(session.workspace, current)
    proposed = current
    if patch:
        with tempfile.TemporaryDirectory(prefix="cotejo-query-") as scratch:
            root = Path(scratch) / "tree"
            root.mkdir()
            materialize(store, current, root)
            completed = subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], cwd=root, input=patch,
                                       capture_output=True, text=True)
            if completed.returncode != 0:
                return {"session": session.id, "mechanism": "c1e", "applies": False,
                        "reason": "the proposed change does not apply to the working tree: "
                                  + completed.stderr.strip()[-500:]}
            proposed = snapshot.manifest(root, use_git=False)
            store.store_files(root, proposed)
    impact = analyze_impact(store, session.initial_files, proposed, owner_state(store).lifts, python=session.python)
    environment = session.initial_fingerprints["env"]
    answer = {
        "session": session.id,
        "mechanism": "c1e",
        "applies": True,
        "reference_fingerprints": {
            "initial": session.initial_fingerprints,
            "queried": snapshot.fingerprints(proposed, environment),
        },
        "scope": "New direct calls that lack a required argument, from pyright's diagnostics on the initial "
                 "tree and on the working tree with the proposed change applied.",
        "findings": [{key: item[key] for key in ("object", "consumer", "location", "argument")}
                     for item in impact.findings],
        "unresolved_uses": [{key: item[key] for key in ("object", "location", "how")} for item in impact.unresolved],
        "limits": [limit["text"] for limit in impact.limits] + [
            "Uses through a computed name, functions passed as values and names in strings or configuration "
            "cannot be checked; they are listed as unresolved uses."],
    }
    store.append("query", "agent", {"mechanism": "c1e", "patch": bool(patch), "findings": len(impact.findings),
                                    "unresolved_uses": len(impact.unresolved)})
    return answer


def query_state(session: Session, requirement: str | None = None) -> dict[str, Any]:
    """Answer a query about the session state: open obligations, current evidence and stale or inconclusive results."""
    store = session.store
    environment = snapshot.environment_fingerprint(describe_environment(session.python))
    files = snapshot.manifest(session.workspace, use_git=True, exclude=[session.home.path])
    fingerprints = snapshot.fingerprints(files, environment)
    runs = load_runs(store)
    current = [run for run in runs if run.fingerprints == fingerprints]
    stale = [run for run in runs if run.fingerprints != fingerprints and run.actor == "agent"]
    answer: dict[str, Any] = {
        "session": session.id,
        "reference_fingerprints": {"initial": session.initial_fingerprints, "current": fingerprints},
        "current_runs": [{"run": run.id, "actor": run.actor, "outcomes": run.outcomes} for run in current],
        "stale_runs": [{"run": run.id, "actor": run.actor, "started": run.started} for run in stale],
    }
    try:
        report = latest_report(session)
    except CotejoError:
        answer["last_checkpoint"] = None
        return answer
    findings = report["findings"]
    if requirement:
        findings = [entry for entry in findings if requirement in entry.get("requirements", [])
                    or entry.get("requirement") == requirement]
    answer["last_checkpoint"] = report["checkpoint"]
    answer["open_obligations"] = [{key: entry[key] for key in ("kind", "object", "consumer", "location", "argument")}
                                  for entry in findings if entry["kind"] == "incompatible-call"]
    answer["inconclusive"] = [{"kind": entry["kind"], "object": entry["object"]} for entry in findings
                              if entry["kind"] in ("no-result", "inconsistent-results")]
    return answer
