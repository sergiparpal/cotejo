"""The two outputs of a checkpoint: the report for the task owner and the feedback for the agent.

The report carries everything (SPEC.md §6): the delivery state, the state and
evidence of each requirement with its fingerprints, the open findings, the
pending decisions, the coverage limits, the notices, the proposals, the
decisions and the checks executed, distinguishing what the agent ran from what
the verifier ran. The feedback carries only the rejections (§4.2). The report
also keeps the rejections that did not reach the agent, in observation mode or
once the rounds are used up, as the record of what Cotejo would have rejected
(§9.2, step 2).
"""

from __future__ import annotations

import json
from typing import Any

from cotejo import __version__
from cotejo.ledgerstate import OwnerState
from cotejo.policy import Analysis
from cotejo.store import now
from cotejo.verifier import Evaluation

FEEDBACK_HEADER = (
    "Cotejo did not accept this delivery as verified. Each rejection below names what it rejects, the "
    "evidence and the condition that closes it. Where owner_can_lift is true, the task owner can also accept "
    "the change, so you may leave it to them instead of undoing it."
)


def proposals_of(owner: OwnerState) -> list[dict[str, Any]]:
    result = []
    for entry in owner.proposals:
        item: dict[str, Any] = {"by": entry["actor"], "order": entry["order"], "source": entry["source"]}
        if entry["source"] == "final-message":
            item["text"] = entry["text"]
        else:
            item["kind"] = entry["decision"]
            item["object"] = entry["object"]
            for key in ("requirement", "text", "reason"):
                if key in entry:
                    item[key] = entry[key]
        result.append(item)
    return result


def decisions_of(owner: OwnerState) -> list[dict[str, Any]]:
    result = []
    for entry in owner.decisions:
        item: dict[str, Any] = {"by": entry["actor"], "order": entry["order"], "kind": entry["decision"],
                                "object": entry["object"], "channel": entry.get("channel")}
        for key in ("requirement", "replaces_initial_version", "text", "version", "how", "location", "consumer"):
            if key in entry:
                item[key] = entry[key]
        result.append(item)
    return result


def run_summary(run: Any) -> dict[str, Any]:
    outcomes: dict[str, int] = {}
    for outcome in run.outcomes.values():
        outcomes[outcome] = outcomes.get(outcome, 0) + 1
    summary = {
        "run": run.id, "actor": run.actor, "purpose": run.purpose, "checkpoint": run.checkpoint,
        "selection": run.selection, "args": run.args, "fingerprints": run.fingerprints,
        "collected": len(run.collected) if run.collected is not None else None,
        "outcomes": outcomes, "finished": run.finished, "started": run.started,
    }
    if run.cause:
        summary["cause"] = run.cause
    if run.duration is not None:
        summary["duration_seconds"] = run.duration
    if run.collection_errors:
        summary["collection_errors"] = [error["collection_error"] for error in run.collection_errors]
    return summary


def build_report(evaluation: Evaluation, analysis: Analysis, feedback: dict[str, Any]) -> dict[str, Any]:
    session = evaluation.session
    return {
        "cotejo": __version__,
        "session": session.id,
        "checkpoint": evaluation.checkpoint,
        "at": now(),
        "workspace": str(session.workspace),
        "mode": session.settings.mode,
        "fingerprints": {"initial": evaluation.initial_fingerprints, "final": evaluation.final_fingerprints},
        "delivery": analysis.delivery,
        "requirements": analysis.requirements,
        "findings": analysis.findings,
        "pending_decisions": analysis.pending_decisions,
        "coverage_limits": analysis.coverage_limits,
        "notices": analysis.notices,
        "proposals": proposals_of(evaluation.owner),
        "decisions": decisions_of(evaluation.owner),
        "lifted_obligations": analysis.lifted,
        "evidence": analysis.evidence,
        "checks_executed": [run_summary(run) for run in evaluation.executed],
        "runs": [run_summary(run) for run in evaluation.runs],
        "analyzer": evaluation.impact.counts,
        "feedback": feedback,
    }


def feedback_text(rejections: list[dict[str, Any]]) -> str:
    return FEEDBACK_HEADER + "\n" + json.dumps({"rejections": rejections}, indent=1, ensure_ascii=False)


def parse_feedback_text(text: str) -> list[dict[str, Any]]:
    """Read back the rejections from the feedback text, as the case runner does."""
    start = text.find("{")
    if start < 0:
        return []
    return json.loads(text[start:])["rejections"]


# Markdown for the task owner


def _list(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items) if items else "- None."


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# Cotejo report · {report['checkpoint']}",
        "",
        f"Session `{report['session']}` · workspace `{report['workspace']}` · {report['mode']} mode · {report['at']}",
        "",
        f"**Delivery: {report['delivery']}.**",
        "",
        "## Requirements",
        "",
        "| Requirement | Version | Mandatory | State | Backing |",
        "|---|---|---|---|---|",
    ]
    for requirement_id, state in report["requirements"].items():
        label = state["state"] + (f" ({state['cause']})" if "cause" in state else "")
        lines.append(f"| {requirement_id} · {state['text']} | {state['version']} | "
                     f"{'yes' if state['mandatory'] else 'no'} | {label} | {state.get('backing', '')} |")
    lines += ["", "## Open findings", ""]
    lines.append(_list([f"**{entry['id']} · {entry['mechanism']} {entry['kind']}** on `{entry['object']}`"
                        + (f" ({entry['requirement']})" if "requirement" in entry else "")
                        + f": {entry['claim']} Closes when: {entry['resolution']}"
                        for entry in report["findings"]]))
    lines += ["", "## Pending decisions", ""]
    lines.append(_list([f"**{entry['kind']}** on `{entry['object']}`: {entry['question']}"
                        + (f" Location: {entry['location']}." if "location" in entry else "")
                        + (f" Tests: {', '.join(entry['tests'])}." if "tests" in entry else "")
                        for entry in report["pending_decisions"]]))
    for entry in report["pending_decisions"]:
        for key in ("initial", "failed", "current"):
            if entry.get(key):
                lines += ["", f"`{entry['object']}`, {key} version:", "", "```python", entry[key].rstrip(), "```"]
    lines += ["", "## Coverage limits", ""]
    lines.append(_list([f"**{entry['kind']}**" + (f" `{entry['object']}`" if "object" in entry else "")
                        + (f" at {entry['location']}" if "location" in entry else "") + f": {entry['text']}"
                        for entry in report["coverage_limits"]]))
    lines += ["", "## Notices", ""]
    lines.append(_list([f"**{entry['kind']}** `{entry['object']}`: {entry['text']}" for entry in report["notices"]]))
    lines += ["", "## Proposals", ""]
    lines.append(_list([f"From the {entry['by']} ({entry['source']}): "
                        + (repr(entry["text"]) if "text" in entry and entry["source"] == "final-message"
                           else f"{entry.get('kind')} on `{entry.get('object')}`")
                        for entry in report["proposals"]]))
    lines += ["", "## Decisions", ""]
    lines.append(_list([f"{entry['kind']} on `{entry['object']}` by the {entry['by']}"
                        + (f" for {entry['requirement']}" if "requirement" in entry else "")
                        + (" (replaces the initial version)" if entry.get("replaces_initial_version") else "")
                        for entry in report["decisions"]]))
    lines += ["", "## Evidence", "", "| Test | Check | Run | Actor | Outcome | Endorsed | Counts |",
              "|---|---|---|---|---|---|---|"]
    for entry in report["evidence"]:
        lines.append(f"| `{entry['test']}` | {entry['check']} | {entry['run']} | {entry['actor']} | "
                     f"{entry['outcome']} | {'yes' if entry['endorsed'] else 'no'} | "
                     f"{'yes' if entry['counts_as_backing'] else 'no'} |")
    lines += ["", "## Checks executed by the verifier at this checkpoint", ""]
    lines.append(_list([f"{run['run']} · {run['purpose']} · {run['outcomes']}"
                        + (f" · {run['cause']}" if run.get("cause") else "")
                        for run in report["checks_executed"]]))
    feedback = report["feedback"]
    lines += ["", "## What reached the agent", ""]
    if feedback.get("sent"):
        lines.append(f"{len(feedback['rejections'])} rejection(s), round {feedback['rounds_used']} of "
                     f"{feedback['max_rounds']}.")
    else:
        lines.append(f"Nothing ({feedback.get('reason', 'no rejection')}).")
    withheld = feedback.get("withheld", [])
    if withheld:
        lines += ["", f"Withheld from the agent: {len(withheld)} rejection(s) that Cotejo would have returned.", ""]
        lines.append(_list([f"**{entry['kind']}** on `{entry['object']}`. Closes when: {entry['condition']}"
                            for entry in withheld]))
    lines += ["", "## Fingerprints", "", "| Tree | Code | Tests | Configuration | Environment |",
              "|---|---|---|---|---|"]
    for name, fingerprints in report["fingerprints"].items():
        lines.append(f"| {name} | {fingerprints['code']} | {fingerprints['tests']} | {fingerprints['config']} | "
                     f"{fingerprints['env']} |")
    return "\n".join(lines) + "\n"
