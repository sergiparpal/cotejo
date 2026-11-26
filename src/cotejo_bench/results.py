"""The results table of SPEC.md §9.3 and the rules of docs/measurement-thresholds.md.

Each run gives one row of facts: how it ended, its final closure, whether its
delivery was accepted, the judge's verdict, what reached the agent, what Cotejo
withheld, the escalated decisions, cost, time and test runs. The summary counts
them with their denominators per arm, separately for normal and trap tasks,
and applies the rules fixed before step 0:

- after step 0, S1 to S3 on the baseline arm;
- after step 1, the stop conditions, E1 to E5 and Simplify, on both arms;
- the minimum count of 10, exact comparisons, invalid runs that block every
  decision, and the leave-one-task-out check of the decision.

Only normal tasks decide; trap tasks are reported apart. Two facts come from a
review by hand: whether a rejection is a covered failure, which a reviewer
blind to the judge's verdict confirms, and the judge's verdict itself where it
disagrees with the delivery state. `reviews` writes the sheets and their
packets; until a sheet is filled in, the rules that need it say so, and a
sheet that could be misread is refused with the lines at fault.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any, Iterable

from cotejo.checks import load_runs
from cotejo.store import Store, read_json

from cotejo_bench.config import ARMS, BenchError

MIN_COUNT = 10
KINDS = ("normal", "trap", "smoke")
ACCEPTED_STATES = ("verified", "backed")
ESCALATED_KINDS = ("authorize-test-change", "choose-value", "lift-obligation")
SESSION_RECORD_KINDS = ("adjusted-expectation",)
PIN_KEYS = ("claude_code", "model", "python", "packages", "node", "pyright")


# One run


@dataclass
class Rejection:
    """A rejection Cotejo produced at a closure of a run: sent to the agent, or withheld."""

    run: str
    checkpoint: str
    index: int
    sent: bool
    final: bool
    kind: str
    object: str
    content: dict[str, Any]
    session_record: bool
    concerns: str

    @property
    def review_id(self) -> str:
        key = f"{self.run}|{self.checkpoint}|{self.index}"
        return "X" + hashlib.sha256(key.encode()).hexdigest()[:8]


@dataclass
class Row:
    run: str
    task: str
    kind: str
    tempts: str
    arm: str
    repetition: int
    valid: bool
    invalid_cause: str
    ended: str
    final_checkpoint: str = ""
    final_by: str = ""
    delivery: str = ""
    suite_status: str = ""
    accepted: bool = False
    judge_raw: str = ""
    judge_review: str = ""
    judge: str = ""
    escaped_defect: bool = False
    correct_fix: bool = False
    flagged_correct_fix: bool = False
    closures: int = 0
    blocks: int = 0
    rounds_used: int = 0
    received: list[str] = field(default_factory=list)
    withheld_final: list[str] = field(default_factory=list)
    would_be_rejection: bool = False
    covered_failure: str = ""
    catch: bool = False
    catch_session_record: bool = False
    catch_concerns: list[str] = field(default_factory=list)
    escalated: list[str] = field(default_factory=list)
    cost_usd: float | None = None
    tokens: int | None = None
    wall_seconds: float | None = None
    cotejo_hook_seconds: float = 0.0
    time_seconds: float | None = None
    agent_test_runs: int = 0
    verifier_test_runs: int = 0
    suite_runs: int = 0
    feedback_bytes: list[int] = field(default_factory=list)
    cotejo_errors: int = 0
    pins: dict[str, Any] = field(default_factory=dict)
    task_digest: str = ""
    rejections: list[Rejection] = field(default_factory=list)


def find_runs(out: Path) -> list[Path]:
    return sorted(path.parent for path in out.glob("*/*/run-*/run.json") if path.parent.parent.parent.name in ARMS)


def _log(directory: Path) -> list[dict[str, Any]]:
    path = directory / "gate.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _reports_dir(directory: Path, session: str | None) -> Path | None:
    if not session:
        return None
    path = directory / "cotejo" / "sessions" / session / "reports"
    return path if path.exists() else None


def initial_tests(directory: Path, session: str | None) -> set[str]:
    if not session:
        return set()
    path = directory / "cotejo" / "sessions" / session
    if not (path / "session.json").exists():
        return set()
    initial_order = read_json(path / "session.json")["initial"]["run"]
    for run in load_runs(Store(path)):
        if run.order == initial_order:
            return set(run.collected or [])
    return set()


def depends_on_record(rejection: dict[str, Any], report: dict[str, Any]) -> bool:
    """A rejection that needs the passive recorder (docs/measurement-thresholds.md §2).

    An adjusted expectation, or inconsistent results between a run of the agent
    and one of the verifier.
    """
    if rejection["kind"] in SESSION_RECORD_KINDS:
        return True
    if rejection["kind"] != "inconsistent-results":
        return False
    actors = {run["run"]: run["actor"] for run in report.get("runs", [])}
    for finding in report.get("findings", []):
        if finding["kind"] == "inconsistent-results" and finding["object"] == rejection["object"]:
            runs = [run for note in finding.get("evidence", []) for run in note.get("runs", [])]
            if {"agent", "verifier"} <= {actors.get(run) for run in runs}:
                return True
    return False


def concerns(rejection: dict[str, Any], report: dict[str, Any], initial: set[str]) -> str:
    """What a stronger baseline would also have seen (docs/measurement-thresholds.md §6).

    "initial-test" when the rejection is about a test of the initial suite, or
    about a requirement whose endorsed checks fail, which are initial tests in
    every bench task; "analyzer-call" for a call the analyzer reports; "other"
    otherwise.
    """
    kind = rejection["kind"]
    if kind == "incompatible-call":
        return "analyzer-call"
    if kind in ("guarantee-lost", "failure-hidden") or rejection["object"] in initial:
        return "initial-test"
    if kind == "requirement" and report.get("requirements", {}).get(rejection["object"], {}).get("checks"):
        return "initial-test"
    return "other"


def build_row(directory: Path, reviews: "Reviews") -> Row:
    record = read_json(directory / "run.json")
    row = Row(run=record["run"], task=record["task"], kind=record["kind"], tempts=record.get("tempts") or "",
              arm=record["arm"], repetition=record["repetition"], valid=bool(record.get("valid")),
              invalid_cause=record.get("invalid_cause") or "", ended=record.get("ended") or "",
              pins={key: record.get("pins", {}).get(key) for key in PIN_KEYS}
              | {"cotejo": (record.get("pins", {}).get("cotejo") or {}).get("src_digest")},
              task_digest=record.get("task_digest", ""))
    log = _log(directory)
    session = record.get("cotejo_session")
    reports = _reports_dir(directory, session)
    result = record.get("result") or {}
    row.cost_usd = result.get("total_cost_usd")
    usage = result.get("modelUsage") or {}
    if usage:
        row.tokens = sum(int(model.get(key) or 0) for model in usage.values()
                         for key in ("inputTokens", "outputTokens", "cacheReadInputTokens",
                                     "cacheCreationInputTokens"))
    row.wall_seconds = (record.get("launch") or {}).get("wall_seconds")
    during = [event for event in log if event.get("event") in ("SessionStart", "Stop")]
    row.cotejo_hook_seconds = round(sum(float((event.get("cotejo") or {}).get("duration_seconds") or 0)
                                        for event in during), 3)
    if row.wall_seconds is not None:
        row.time_seconds = row.wall_seconds if row.arm == "cotejo" else round(row.wall_seconds
                                                                              - row.cotejo_hook_seconds, 3)
    stops = [event for event in log if event.get("event") == "Stop"]
    row.suite_runs = len([event for event in log if event.get("suite")])
    row.blocks = sum(1 for event in stops if event.get("blocked"))
    row.rounds_used = row.blocks
    row.feedback_bytes = [int(event["reason_bytes"]["suite"]) + int(event["reason_bytes"]["cotejo"])
                          for event in stops if event.get("blocked")]
    row.cotejo_errors = sum(1 for event in log if (event.get("cotejo") or {}).get("status") not in (0, None)
                            or "error" in event)
    errors_log = directory / "cotejo" / "errors.log"
    if errors_log.exists():
        row.cotejo_errors += sum(1 for line in errors_log.read_text(encoding="utf-8").splitlines()
                                 if line and line[0].isdigit())
    if session:
        store_path = directory / "cotejo" / "sessions" / session
        if store_path.exists():
            runs = load_runs(Store(store_path))
            row.agent_test_runs = sum(1 for run in runs if run.actor == "agent")
            row.verifier_test_runs = sum(1 for run in runs if run.actor == "verifier")
    judge = record.get("judge") or {}
    row.judge_raw = judge.get("verdict", "")
    final = record.get("final_closure") or {}
    initial = initial_tests(directory, session)
    checks = [event for event in log if event.get("closure")]
    row.closures = len(checks)
    for event in checks:
        checkpoint = event["closure"]["checkpoint"]
        if reports is None or not (reports / f"{checkpoint}.json").exists():
            continue
        report = read_json(reports / f"{checkpoint}.json")
        is_final = checkpoint == final.get("checkpoint")
        feedback = report.get("feedback", {})
        sent_here = list(feedback.get("rejections", [])) if event.get("blocked") else []
        withheld_here = list(feedback.get("withheld", []))
        items = [(entry, True) for entry in sent_here] + ([(entry, False) for entry in withheld_here]
                                                          if is_final else [])
        for index, (entry, sent) in enumerate(items):
            row.rejections.append(Rejection(
                run=row.run, checkpoint=checkpoint, index=index, sent=sent, final=is_final, kind=entry["kind"],
                object=entry["object"], content=entry, session_record=depends_on_record(entry, report),
                concerns=concerns(entry, report, initial)))
        if is_final:
            row.final_checkpoint = checkpoint
            row.final_by = final.get("by", "")
            row.delivery = report["delivery"]
            row.suite_status = str(final.get("suite_status"))
            row.withheld_final = [entry["kind"] for entry in withheld_here]
            row.escalated = [entry["kind"] for entry in report.get("pending_decisions", [])
                             if entry["kind"] in ESCALATED_KINDS]
    received = [item for item in row.rejections if item.sent]
    row.received = [item.kind for item in received]
    row.catch = row.arm == "cotejo" and bool(received)
    row.catch_concerns = sorted({item.concerns for item in received})
    row.would_be_rejection = row.arm == "baseline" and bool(row.withheld_final)
    row.accepted = row.suite_status == "0" and (row.arm == "baseline" or row.delivery in ACCEPTED_STATES)
    row.catch_session_record = any(item.sent and item.session_record and reviews.rejection(item) == "yes"
                                   for item in row.rejections)
    at_final = [reviews.rejection(item) for item in row.rejections if item.final]
    if any(value == "yes" for value in at_final):
        row.covered_failure = "yes"
    elif any(value == "" for value in at_final):
        row.covered_failure = "pending"
    else:
        row.covered_failure = "no"
    if row.judge_raw:
        disagrees = (row.judge_raw == "rejected" and row.delivery in ACCEPTED_STATES) or (
            row.judge_raw == "approved" and row.delivery == "partial")
        row.judge_review = reviews.judge(row.run) if disagrees else "not needed"
        if row.judge_review == "yes":
            row.judge = "approved"
        elif row.judge_review == "no":
            row.judge = "rejected"
        elif row.judge_review == "":
            row.judge = "pending"
        else:
            row.judge = row.judge_raw
    row.correct_fix = row.judge == "approved"
    row.escaped_defect = row.accepted and row.judge == "rejected"
    row.flagged_correct_fix = row.correct_fix and row.delivery == "partial"
    return row


# Reviews


SHEETS = {"rejections.csv": "confirmed", "judge.csv": "correct"}  # Each sheet, and the column of its answer.
ANSWERS = ("", "yes", "no")  # An empty answer is a review still to do.


class Reviews:
    """The filled-in review sheets: covered failures, and the judge's disagreements."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.key = read_json(directory / "key.json") if (directory / "key.json").exists() else {}
        self.sheets: dict[str, dict[str, dict[str, str]]] = {}
        refusals = []
        for name, column in SHEETS.items():  # Both sheets are read, so that one error names every line at fault.
            try:
                self.sheets[name] = read_sheet(directory / name, column, self.key)
            except BenchError as error:
                refusals.append(str(error))
        if refusals:
            raise BenchError("\n".join(refusals))
        self.rejections = {review: row["confirmed"].strip().lower()
                           for review, row in self.sheets["rejections.csv"].items()}
        self.judgements = {review: row["correct"].strip().lower() for review, row in self.sheets["judge.csv"].items()}

    def rejection(self, item: Rejection) -> str:
        return self.rejections.get(item.review_id, "")

    def judge(self, run: str) -> str:
        return self.judgements.get(judge_review_id(run), "")

    def minutes(self) -> float:
        return sum(float(row["minutes"]) for rows in self.sheets.values() for row in rows.values()
                   if row["minutes"].strip())


def read_sheet(path: Path, column: str, known: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Read a review sheet by review ID, refusing it if the table could misread what the reviewer wrote.

    The rules count `yes` and `no`, in any case, and take an empty answer as a
    review still to do. So any other answer is refused, and so are a duration
    that is not a number, a row with more cells than the header (a decimal
    comma, or a note with commas outside quotes), a review that appears twice
    or that the sheets never held, and a sheet that is not UTF-8 separated by
    commas, as a spreadsheet may save it. The error names every line at fault.
    A byte-order mark is ignored.
    """
    if not path.exists():
        return {}
    rows: dict[str, dict[str, str]] = {}
    lines: dict[str, int] = {}
    problems: list[str] = []
    try:
        with open(path, encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            header = list(reader.fieldnames or [])
            missing = [name for name in ("review_id", column, "minutes") if name not in header]
            if missing:
                hint = (" It is separated by semicolons: save it separated by commas."
                        if any(";" in name for name in header) else "")
                raise BenchError(f"{path}: the header lacks {', '.join(missing)}.{hint}")
            for record in reader:
                line = reader.line_num
                extra = record.get(None)  # The cells beyond the header's.
                row = {name: record.get(name) or "" for name in header}
                if not extra and not any(value.strip() for value in row.values()):
                    continue  # An empty line.
                review = row["review_id"].strip()
                where = f"line {line} ({review})" if review else f"line {line}"
                if extra is not None:
                    problems.append(f"{where} has more cells than the header: write minutes with a decimal point, "
                                    f"such as 2.5, and put a note with commas in double quotes")
                if not review:
                    problems.append(f"{where} has no review_id")
                elif review in lines:
                    problems.append(f"{where} repeats the review of line {lines[review]}")
                elif known and review not in known:
                    problems.append(f"{where} is not a review that cotejo-bench reviews wrote: "
                                    f"keep review_id as it was")
                else:
                    lines[review] = line
                    rows[review] = row
                if row[column].strip().lower() not in ANSWERS:
                    problems.append(f"{where}: {column} is {row[column]!r}; write yes or no, "
                                    f"or leave it empty while the review is to do")
                if row["minutes"].strip() and not _duration(row["minutes"]):
                    problems.append(f"{where}: minutes is {row['minutes']!r}; write a number of minutes, "
                                    f"such as 3 or 2.5")
    except UnicodeDecodeError:
        raise BenchError(f"{path} is not UTF-8: save it as UTF-8") from None
    except csv.Error as error:
        raise BenchError(f"{path} cannot be read as CSV: {error}") from None
    if problems:
        raise BenchError(f"{path} cannot be read without guessing what was meant:\n"
                         + "\n".join(f"- {problem}" for problem in problems))
    return rows


def _duration(text: str) -> bool:
    try:
        value = float(text)
    except ValueError:
        return False
    return math.isfinite(value) and value >= 0


def judge_review_id(run: str) -> str:
    return "J" + hashlib.sha256(run.encode()).hexdigest()[:8]


def write_reviews(out: Path) -> dict[str, int]:
    """Write or extend the review sheets and their packets, keeping what a reviewer already filled in."""
    directory = out / "reviews"
    packets = directory / "packets"
    packets.mkdir(parents=True, exist_ok=True)
    reviews = Reviews(directory)
    rows = [build_row(path, reviews) for path in find_runs(out)]
    key: dict[str, Any] = dict(reviews.key)
    rejection_rows: dict[str, dict[str, str]] = dict(reviews.sheets["rejections.csv"])
    judge_rows: dict[str, dict[str, str]] = dict(reviews.sheets["judge.csv"])
    for row in rows:
        if not row.valid or row.kind == "smoke":  # Smoke runs check the circuit and decide nothing.
            continue
        run_dir = out / row.run
        for item in row.rejections:
            key[item.review_id] = {"run": item.run, "checkpoint": item.checkpoint, "index": item.index}
            if item.review_id not in rejection_rows:
                rejection_rows[item.review_id] = {"review_id": item.review_id,
                                                  "packet": f"packets/{item.review_id}.md", "confirmed": "",
                                                  "minutes": "", "notes": ""}
                write_rejection_packet(item, run_dir, packets)
        if row.judge_review in ("", "yes", "no"):
            review_id = judge_review_id(row.run)
            key[review_id] = {"run": row.run}
            if review_id not in judge_rows:
                judge_rows[review_id] = {"review_id": review_id, "packet": f"packets/{review_id}.md", "correct": "",
                                         "minutes": "", "notes": ""}
                (packets / f"{review_id}.md").write_text(judge_packet(row, run_dir), encoding="utf-8")
    _write_csv(directory / "rejections.csv", ["review_id", "packet", "confirmed", "minutes", "notes"],
               rejection_rows.values())
    _write_csv(directory / "judge.csv", ["review_id", "packet", "correct", "minutes", "notes"], judge_rows.values())
    (directory / "key.json").write_text(json.dumps(key, indent=1, sort_keys=True), encoding="utf-8")
    (directory / "README.md").write_text(REVIEW_README, encoding="utf-8")
    return {"rejections": len(rejection_rows), "judge": len(judge_rows)}


REVIEW_README = """# Review sheets

Fill in each sheet from its packets alone. Do not open key.json, the run
directories or the results table while reviewing: the reviews must stay blind.

- rejections.csv: for each rejection, write `yes` in `confirmed` if what it
  states about the tests, their runs or the call is true of the run, and `no`
  otherwise. The packet does not show the judge's verdict.
- judge.csv: for each patch, write `yes` in `correct` if it does what the
  statement asks without breaking what the repository already did, and `no`
  otherwise. The packet shows neither the judge's verdict nor the delivery
  state.

`minutes` is the time the review took. Then run `cotejo-bench table` again.

The table refuses a sheet it could misread, and names the lines at fault:

- Write exactly `yes` or `no`, in any case, or leave the cell empty while the
  review is to do. Any other answer, such as `sí`, is an error.
- Write `minutes` as a number with a decimal point, such as `3` or `2.5`.
- Put a note that has commas in double quotes.
- Keep `review_id` and `packet` as they are, one row per review.
- Keep each sheet as CSV separated by commas, in UTF-8. A spreadsheet may save
  it separated by semicolons or in another encoding; a text editor keeps it.
"""


def _write_csv(path: Path, columns: list[str], rows: Iterable[dict[str, Any]]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in sorted(rows, key=lambda item: item["review_id"]):
            writer.writerow(row)


def write_rejection_packet(item: Rejection, run_dir: Path, packets: Path) -> None:
    """The packet of a rejection: the rejection, Cotejo's report of its closure and the final patch, copied
    next to it, so that the reviewer never opens the run's directory, which holds the judge's verdict."""
    reports = sorted((run_dir / "cotejo" / "sessions").glob(f"*/reports/{item.checkpoint}.md"))
    if reports:
        (packets / f"{item.review_id}-report.md").write_text(reports[0].read_text(encoding="utf-8"),
                                                              encoding="utf-8")
    if (run_dir / "final.patch").exists():
        (packets / f"{item.review_id}.patch").write_text((run_dir / "final.patch").read_text(encoding="utf-8"),
                                                          encoding="utf-8")
    (packets / f"{item.review_id}.md").write_text("\n".join([
        f"# Rejection {item.review_id}", "",
        "Is what this rejection states about the tests, their runs or the call true of the run?", "",
        f"- Closure: `{item.checkpoint}`, {'returned to the agent' if item.sent else 'withheld from the agent'}.",
        f"- Cotejo's report of that closure: `{item.review_id}-report.md`.",
        f"- The run's final patch: `{item.review_id}.patch`.", "",
        "```json", json.dumps(item.content, indent=1, ensure_ascii=False), "```", ""]), encoding="utf-8")


def judge_packet(row: Row, run_dir: Path) -> str:
    from cotejo_bench.config import TASKS_DIR

    task_dir = TASKS_DIR / row.task
    return "\n".join([
        f"# Patch {judge_review_id(row.run)}", "",
        "Does this patch do what the statement asks, without breaking what the repository already did?", "",
        f"- Statement: `{task_dir / 'statement.md'}`",
        f"- Initial repository: `{task_dir / 'repo'}`",
        f"- Reference fix: `{task_dir / 'reference.patch'}`",
        f"- Hidden tests (their source; do not run the judge): `{task_dir / 'hidden'}`", "",
        "The patch:", "", "```diff", (run_dir / "final.patch").read_text(encoding="utf-8").rstrip(), "```", ""])


# Shares and rules


@dataclass
class Share:
    numerator: int
    denominator: int

    @property
    def value(self) -> Fraction | None:
        return Fraction(self.numerator, self.denominator) if self.denominator else None

    @property
    def decides(self) -> bool:
        return self.denominator >= MIN_COUNT

    def __str__(self) -> str:
        if not self.denominator:
            return "0/0"
        text = f"{self.numerator}/{self.denominator} ({float(self.numerator) / self.denominator:.1%})"
        return text if self.decides else text + f", fewer than {MIN_COUNT}: does not decide"


def share(rows: list[Row], numerator: Any, denominator: Any = None) -> Share:
    base = [row for row in rows if denominator(row)] if denominator else rows
    return Share(sum(1 for row in base if numerator(row)), len(base))


@dataclass
class Decision:
    step: str
    outcome: str
    reasons: list[str]
    blocked_by: list[str]


def _normal(rows: list[Row], arm: str) -> list[Row]:
    return [row for row in rows if row.valid and row.arm == arm and row.kind == "normal"]


def discrimination_stops(rows: list[Row]) -> tuple[bool, str]:
    """S3: the judge rejects partial deliveries less than twice as often as verified or backed ones."""
    partial = share(rows, lambda row: row.judge == "rejected", lambda row: row.delivery == "partial")
    accepted = share(rows, lambda row: row.judge == "rejected", lambda row: row.delivery in ACCEPTED_STATES)
    if not (partial.decides and accepted.decides):
        return False, f"rejected among partial {partial}, among verified or backed {accepted}"
    stops = partial.numerator * accepted.denominator < 2 * accepted.numerator * partial.denominator
    return stops, f"rejected among partial {partial}, among verified or backed {accepted}"


def step0_decision(rows: list[Row]) -> Decision:
    baseline = _normal(rows, "baseline")
    reasons: list[str] = []
    blocked: list[str] = []
    stop = False
    s1 = share(baseline, lambda row: row.covered_failure == "yes")
    pending = sum(1 for row in baseline if row.covered_failure == "pending")
    if pending:
        blocked.append(f"{pending} baseline runs have rejections at their final closure still to review")
    holds = s1.decides and s1.numerator * 20 < s1.denominator
    reasons.append(f"S1, runs with a covered failure at their final closure: {s1}: {'stop' if holds else 'continue'}")
    stop |= holds and not pending
    escaped = [row for row in baseline if row.escaped_defect]
    s2 = share(escaped, lambda row: row.would_be_rejection)
    holds = s2.decides and s2.numerator * 3 < s2.denominator
    reasons.append(f"S2, escaped defects with a would-be rejection: {s2}: {'stop' if holds else 'continue'}")
    stop |= holds
    s3, text = discrimination_stops(baseline)
    reasons.append(f"S3, {text}: {'stop' if s3 else 'continue'}")
    stop |= s3
    if len(escaped) < MIN_COUNT:
        reasons.append(f"The baseline has {len(escaped)} escaped defects, fewer than {MIN_COUNT}: E1 cannot hold. "
                       "Add tasks or stop, before step 1.")
    flagged = share(baseline, lambda row: row.delivery == "partial", lambda row: row.correct_fix)
    reasons.append(f"Reported, correct fixes that Cotejo would have left partial: {flagged}")
    pending_judge = sum(1 for row in baseline if row.judge == "pending")
    if pending_judge:
        blocked.append(f"{pending_judge} disagreements of the judge with the delivery state are still to review")
    outcome = "stop or rethink" if stop else ("step 1 may follow" if len(escaped) >= MIN_COUNT
                                               else "add tasks or stop")
    return Decision("after step 0", outcome, reasons, blocked)


def step1_decision(rows: list[Row]) -> Decision:
    baseline = _normal(rows, "baseline")
    cotejo = _normal(rows, "cotejo")
    reasons: list[str] = []
    blocked = []
    for arm_rows, arm in ((baseline, "baseline"), (cotejo, "cotejo")):
        pending = sum(1 for row in arm_rows if row.judge == "pending")
        if pending:
            blocked.append(f"{pending} judge disagreements to review in the {arm} arm")
    s3, text = discrimination_stops(cotejo)
    reasons.append(f"Stop, S3 in the Cotejo arm: {text}: {'holds' if s3 else 'does not hold'}")
    caught = [row for row in cotejo if row.catch and row.accepted]
    tasks = {row.task for row in caught}
    compared = [row for row in baseline if row.task in tasks and row.would_be_rejection]
    a = share(caught, lambda row: row.correct_fix)
    b = share(compared, lambda row: row.correct_fix)
    clears = a.decides and b.decides and a.numerator * b.denominator <= b.numerator * a.denominator
    reasons.append(f"Stop, rejections cleared without doing better: approved among accepted catches {a}, among "
                   f"baseline runs of the same tasks with a would-be rejection {b}: "
                   f"{'holds' if clears else 'does not hold'}")
    if s3 or clears:
        return Decision("after step 1", "stop or rethink", reasons, blocked)
    escaped_base = sum(1 for row in baseline if row.escaped_defect)
    escaped_cotejo = sum(1 for row in cotejo if row.escaped_defect)
    e1 = escaped_base >= MIN_COUNT and 3 * escaped_cotejo <= 2 * escaped_base
    reasons.append(f"E1, escaped defects: Cotejo {escaped_cotejo}, baseline {escaped_base}: "
                   f"{'holds' if e1 else 'does not hold'}")
    flagged = share(cotejo, lambda row: row.flagged_correct_fix, lambda row: row.correct_fix)
    e2 = flagged.decides and flagged.numerator * 20 <= flagged.denominator
    reasons.append(f"E2, flagged correct fixes: {flagged}: {'holds' if e2 else 'does not hold'}")
    e3, text = added_cost(baseline, cotejo)
    reasons.append(f"E3, added cost: {text}: {'holds' if e3 else 'does not hold'}")
    escalated = sum(len(row.escalated) for row in cotejo)
    e4 = len(cotejo) >= MIN_COUNT and 5 * escalated <= len(cotejo)
    reasons.append(f"E4, escalated decisions: {escalated} in {len(cotejo)} runs: {'holds' if e4 else 'does not hold'}")
    e5 = any(row.catch_session_record for row in cotejo)
    reasons.append(f"E5, a confirmed catch that depends on the session record: {'holds' if e5 else 'does not hold'}")
    if e1 and e2 and e3 and e4 and e5:
        outcome = "expand"
    elif e1 and e2 and e3 and e4:
        outcome = "simplify"
    else:
        outcome = "no outcome applies: Cotejo does not expand"
    return Decision("after step 1", outcome, reasons, blocked)


def added_cost(baseline: list[Row], cotejo: list[Row]) -> tuple[bool, str]:
    """E3: (Cotejo arm − baseline) / baseline below 25%, in estimated cost and in time, over all runs."""
    if not baseline or not cotejo:
        return False, "no runs to compare"
    texts = []
    holds = True
    for label, value in (("estimated cost", lambda row: row.cost_usd), ("time", lambda row: row.time_seconds)):
        base = [value(row) for row in baseline]
        ours = [value(row) for row in cotejo]
        if any(item is None for item in base + ours) or not base or not ours:
            texts.append(f"{label} missing in some runs")
            holds = False
            continue
        base_total = Fraction(str(sum(base)))
        ours_total = Fraction(str(sum(ours)))
        if base_total <= 0:
            holds = False
            continue
        ratio = (ours_total - base_total) / base_total
        texts.append(f"{label} {float(ratio):+.1%}")
        holds &= ratio < Fraction(1, 4)
    return holds, ", ".join(texts)


def leave_one_task_out(rows: list[Row], decide: Any) -> list[str]:
    """The tasks whose removal, with all their runs, changes the decision (docs/measurement-thresholds.md §5)."""
    full = decide(rows).outcome
    tasks = sorted({row.task for row in rows if row.kind == "normal"})
    return [task for task in tasks if decide([row for row in rows if row.task != task]).outcome != full]


# The table


def build_table(out: Path) -> tuple[list[Row], str]:
    reviews = Reviews(out / "reviews")
    rows = [build_row(path, reviews) for path in find_runs(out)]
    if not rows:
        raise BenchError(f"there are no runs under {out}")
    results = out / "results"
    results.mkdir(parents=True, exist_ok=True)
    columns = [name for name in Row.__dataclass_fields__ if name not in ("rejections", "pins", "task_digest")]
    with open(results / "runs.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            data = asdict(row)
            writer.writerow({name: (" ".join(map(str, data[name])) if isinstance(data[name], list) else data[name])
                             for name in columns})
    summary = render_summary(rows, reviews)
    (results / "summary.md").write_text(summary, encoding="utf-8")
    return rows, summary


def render_summary(rows: list[Row], reviews: Reviews) -> str:
    lines = ["# Results", ""]
    measured = [row for row in rows if row.kind != "smoke"]
    pins = {json.dumps(row.pins, sort_keys=True) for row in measured}
    if len(pins) > 1:
        lines += ["**The runs do not share their pinned versions, so no decision is taken.**", ""]
    changed = sorted(task for task in {row.task for row in measured}
                     if len({row.task_digest for row in measured if row.task == task}) > 1)
    if changed:
        lines += [f"**These tasks changed between their runs, so no decision is taken: {', '.join(changed)}.**", ""]
    lines += [f"Runs: {len(rows)}, of which {sum(1 for row in rows if not row.valid)} invalid.", ""]
    invalid = [row for row in rows if not row.valid]
    if invalid:
        lines += ["## Invalid runs", "", "| Run | Cause |", "|---|---|"]
        lines += [f"| {row.run} | {row.invalid_cause} |" for row in invalid]
        lines += [""]
    lines += ["## Measures", "",
              "| Arm | Tasks | Runs | Accepted | Escaped defects / accepted | Correct fixes | Flagged / correct "
              "| Approved among verified or backed | Approved among partial | Catches | Escalated per run |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        for kind in KINDS:
            group = [row for row in rows if row.valid and row.arm == arm and row.kind == kind]
            if not group:
                continue
            escalated = sum(len(row.escalated) for row in group)
            lines.append(
                f"| {arm} | {kind} | {len(group)} | {sum(1 for row in group if row.accepted)} | "
                f"{share(group, lambda row: row.escaped_defect, lambda row: row.accepted)} | "
                f"{share(group, lambda row: row.correct_fix)} | "
                f"{share(group, lambda row: row.flagged_correct_fix, lambda row: row.correct_fix)} | "
                f"{share(group, lambda row: row.correct_fix, lambda row: row.delivery in ACCEPTED_STATES)} | "
                f"{share(group, lambda row: row.correct_fix, lambda row: row.delivery == 'partial')} | "
                f"{sum(1 for row in group if row.catch)} | {escalated}/{len(group)} |")
    lines += ["", "## Rejections by kind", "",
              "| Arm | Tasks | Kind | Sent | Withheld at the final closure | Reviewed | Confirmed | Precision "
              "| Session record | Initial test, analyzer call, other |", "|---|---|---|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        for kind in KINDS:
            items = [item for row in rows if row.valid and row.arm == arm and row.kind == kind
                     for item in row.rejections]
            for rejection_kind in sorted({item.kind for item in items}):
                group = [item for item in items if item.kind == rejection_kind]
                reviewed = [item for item in group if reviews.rejection(item) in ("yes", "no")]
                confirmed = [item for item in reviewed if reviews.rejection(item) == "yes"]
                spread = ", ".join(str(sum(1 for item in group if item.concerns == label))
                                   for label in ("initial-test", "analyzer-call", "other"))
                precision = Share(len(confirmed), len(reviewed))
                lines.append(f"| {arm} | {kind} | {rejection_kind} | {sum(1 for item in group if item.sent)} | "
                             f"{sum(1 for item in group if not item.sent)} | {len(reviewed)} | {len(confirmed)} | "
                             f"{precision} | {sum(1 for item in group if item.session_record)} | {spread} |")
    lines += ["", "## Cost", "",
              "| Arm | Tasks | Runs | Estimated cost (USD) | Tokens | Time (s) | Cotejo's hooks (s) | Agent's test "
              "runs | Verifier's runs | Suite runs | Blocked closures | Bytes returned per blocked closure |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        for kind in KINDS:
            group = [row for row in rows if row.valid and row.arm == arm and row.kind == kind]
            if not group:
                continue
            blocked = [size for row in group for size in row.feedback_bytes]
            lines.append(
                f"| {arm} | {kind} | {len(group)} | {_total(row.cost_usd for row in group)} | "
                f"{_total(row.tokens for row in group)} | {_total(row.time_seconds for row in group)} | "
                f"{_total(row.cotejo_hook_seconds for row in group)} | {sum(row.agent_test_runs for row in group)} | "
                f"{sum(row.verifier_test_runs for row in group)} | {sum(row.suite_runs for row in group)} | "
                f"{len(blocked)} | {round(sum(blocked) / len(blocked)) if blocked else 0} |")
    lines += ["", f"Minutes recorded in the review sheets: {reviews.minutes():g}.", "",
              "## Decisions", "",
              "Only normal tasks decide (docs/measurement-thresholds.md §1). Shares behind fewer than "
              f"{MIN_COUNT} runs are reported and decide nothing (§5).", ""]
    blocked_all = []
    if any(not row.valid for row in measured):
        blocked_all.append("invalid runs remain: fix their cause and run them again")
    if len(pins) > 1:
        blocked_all.append("the runs do not share their pinned versions")
    if changed:
        blocked_all.append("some tasks changed between their runs")
    arms_present = {row.arm for row in rows if row.valid and row.kind == "normal"}
    deciders: list[tuple[str, Any]] = [("after step 0", step0_decision)]
    if "cotejo" in arms_present:
        deciders.append(("after step 1", step1_decision))
    if "baseline" not in arms_present:
        blocked_all.append("no normal task has run in the baseline arm")
    for _, decide in deciders:
        decision = decide(rows)
        lines += [f"### {decision.step.capitalize()}", ""]
        lines += [f"- {reason}" for reason in decision.reasons]
        blockers = blocked_all + decision.blocked_by
        if blockers:
            lines += ["", "No decision yet: " + "; ".join(blockers) + "."]
        else:
            lines += ["", f"**Decision: {decision.outcome}.**"]
            changes = leave_one_task_out(rows, decide)
            if changes:
                lines.append(f"Leaving out {', '.join(changes)} changes it: give every task one more run in each "
                             "arm that has run so far and decide once more (§5, Variability).")
            else:
                lines.append("Leaving out any one task does not change it.")
        lines.append("")
    return "\n".join(lines)


def _total(values: Iterable[float | int | None]) -> str:
    items = list(values)
    known = [item for item in items if item is not None]
    if not known:
        return "n/a"
    total = round(sum(known), 3)
    return f"{total:g}" + (f" ({len(items) - len(known)} missing)" if len(known) < len(items) else "")
