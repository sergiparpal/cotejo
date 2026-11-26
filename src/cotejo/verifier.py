"""Closure verifier: the closure sequence of SPEC.md §4.4, up to the evidence the policy needs.

1. Final fingerprints of the working tree, including uncommitted and untracked files.
2. Freshness (c4a): reuse the runs whose fingerprints match the final tree and
   run the final tree when a required test has no current result.
3. Initial oracle (c1d): if the tests changed, run the initial tests on the
   final code, with the final configuration, in an isolated copy.
4. Adjusted expectation (c1d): run on the final code the recorded versions of
   tests that failed on an assertion and were modified afterwards.
5. Signature impact (c1e): compare the analyzer's diagnostics on both trees.

A check is identified by its fingerprints, so a check that already ran is not
run again: re-evaluating an unchanged tree reuses every result (§4.4 step 1).
The verifier's runs are recorded under its own actor and never touch the
working tree. A mixed check is always run by the verifier itself; a recorded
run of the agent with the same inputs adds to its result, so different results
make it inconclusive.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from cotejo import snapshot, testversions
from cotejo.checks import FAILURES, NO_RESULT, NOT_COLLECTED, NOT_SATISFIED, PASSED, Run, describe_environment, \
    load_runs, run_check
from cotejo.impact import ImpactResult, analyze_impact
from cotejo.ledgerstate import Endorsement, OwnerState, owner_state
from cotejo.policy import classify_initial
from cotejo.session import Session
from cotejo.store import Store


@dataclass
class Status:
    """What the runs of one check establish about one test."""

    kind: str  # "outcome", "no-result", "inconsistent" or "missing"
    outcome: str | None = None
    outcomes: tuple[str, ...] = ()
    cause: str | None = None
    runs: list[Run] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.kind == "outcome" and self.outcome == PASSED

    @property
    def failing(self) -> bool:
        return self.kind == "outcome" and self.outcome in FAILURES

    @property
    def not_satisfied(self) -> bool:
        return self.kind == "outcome" and self.outcome in NOT_SATISFIED

    @property
    def without_result(self) -> bool:
        return self.kind in ("no-result", "inconsistent", "missing")

    def describe(self) -> str:
        if self.kind == "outcome":
            return str(self.outcome)
        if self.kind == "inconsistent":
            return "different results: " + ", ".join(self.outcomes)
        if self.kind == "no-result":
            return f"no result ({self.cause})"
        return "no evidence"


def status_of(test: str, runs: list[Run]) -> Status:
    """Combine the results of the runs of one check for one test (SPEC.md §4.2)."""
    results = [(run, run.result(test)) for run in runs]
    real = [(run, outcome) for run, outcome in results if outcome not in (None, NO_RESULT, NOT_COLLECTED)]
    if real:
        distinct = sorted({outcome for _, outcome in real if outcome is not None})
        contributing = [run for run, _ in real]
        if len(distinct) > 1:
            return Status("inconsistent", outcomes=tuple(distinct), runs=contributing)
        return Status("outcome", outcome=distinct[0], runs=contributing)
    without = [run for run, outcome in results if outcome == NO_RESULT and run.actor == "verifier"]
    if without:
        return Status("no-result", cause=without[-1].cause or "run-failed", runs=without)
    absent = [run for run, outcome in results if outcome == NOT_COLLECTED]
    if absent:
        return Status("outcome", outcome=NOT_COLLECTED, runs=absent)
    return Status("missing")


@dataclass
class TestFacts:
    """Versions and results of one required test at a checkpoint."""

    __test__ = False  # Not a pytest test class.

    test: str
    file: str
    initial_outcome: str | None
    initial_digest: str | None
    initial_version: str | None
    initial_source: str | None
    current_digest: str | None
    current_version: str | None
    current_source: str | None
    in_final: bool
    final: Status
    r0: Status | None = None
    oracle_version: str | None = None
    oracle_replaced: bool = False

    @property
    def is_initial(self) -> bool:
        return self.initial_outcome is not None

    @property
    def created(self) -> bool:
        return not self.is_initial

    @property
    def modified(self) -> bool:
        """An initial test whose current version differs from its initial one, or that is gone."""
        return self.is_initial and self.current_version != self.initial_version

    @property
    def exists(self) -> bool:
        """Whether the final tree still defines the test, collected or not."""
        return self.current_version is not None


@dataclass
class EndorsedCheck:
    """A test version the task owner endorsed for a requirement, run on the final code."""

    requirement: str
    test: str
    source: str  # "acceptance check" or "endorsement"
    digest: str | None
    version: str | None
    fingerprints: dict[str, str]
    status: Status
    label: str


@dataclass
class Adjusted:
    """A test whose expectation changed after failing on an assertion, and whose failed version still fails."""

    test: str
    failed_run: Run
    failed_digest: str
    failed_source: str | None
    fingerprints: dict[str, str]
    status: Status


@dataclass
class ClosureCheck:
    """A check the closure evaluated, with every run that has its inputs."""

    role: str
    label: str
    tests: list[str]
    fingerprints: dict[str, str]
    runs: list[Run]


@dataclass
class Evaluation:
    checkpoint: str
    session: Session
    owner: OwnerState
    runs: list[Run]
    executed: list[Run]
    final_files: dict[str, str]
    final_fingerprints: dict[str, str]
    initial_files: dict[str, str]
    initial_fingerprints: dict[str, str]
    initial_run: Run | None
    initial_tests: list[str]
    final_collected: list[str]
    tests: dict[str, TestFacts]
    r0_fingerprints: dict[str, str]
    checks: list[ClosureCheck]
    endorsed: dict[str, list[EndorsedCheck]]
    adjusted: dict[str, Adjusted]
    failed_versions: dict[str, set[str]]
    impact: ImpactResult
    recorder_active: bool
    limits: list[dict[str, Any]]


class _Checks:
    """Runs and the verifier's requests, deduplicated by check identity."""

    def __init__(self, session: Session, runs: list[Run], environment: str, checkpoint: str) -> None:
        self.session = session
        self.runs = runs
        self.environment = environment
        self.checkpoint = checkpoint
        self.executed: list[Run] = []
        self.missing_files: set[str] = set()

    def fingerprints(self, files: dict[str, str]) -> dict[str, str]:
        return snapshot.fingerprints(files, self.environment)

    def on(self, fingerprints: dict[str, str]) -> list[Run]:
        return [run for run in self.runs if run.fingerprints == fingerprints]

    def run(self, files: dict[str, str], purpose: str) -> Run:
        settings = self.session.settings
        run = run_check(self.session.store, files, python=self.session.python, environment=self.environment,
                        budget=settings.check_budget_seconds, purpose=purpose, checkpoint=self.checkpoint)
        self.runs.append(run)
        self.executed.append(run)
        return run

    def mixed(self, files: dict[str, str], purpose: str) -> list[Run]:
        """Runs of a mixed check, running it if the verifier has not run it yet."""
        runs = self.on(self.fingerprints(files))
        if not any(run.actor == "verifier" for run in runs):
            runs.append(self.run(files, purpose))
        return runs


def _text(store: Store, digest: str | None) -> str | None:
    if digest is None or not store.has_blob(digest):
        return None
    return store.blob(digest).decode("utf-8", "replace")


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def evaluate(session: Session, checkpoint: str) -> Evaluation:
    store = session.store
    owner = owner_state(store)
    runs = load_runs(store)
    environment = snapshot.environment_fingerprint(describe_environment(session.python))
    final_files = snapshot.manifest(session.workspace, use_git=True, exclude=[session.home.path])
    store.store_files(session.workspace, final_files)
    checks = _Checks(session, runs, environment, checkpoint)
    final_fingerprints = checks.fingerprints(final_files)
    initial_files = session.initial_files
    initial_fingerprints = session.initial_fingerprints
    limits: list[dict[str, Any]] = []

    initial_run = next((run for run in runs if run.order == session.data["initial"]["run"]), None)
    initial_tests = list(initial_run.collected or []) if initial_run is not None else []
    if initial_run is None or initial_run.collected is None:
        limits.append({"kind": "no-initial-oracle",
                       "text": "The initial run did not collect any test, so R0 has no initial oracle."})

    # Step 2 · Freshness. A run with the default selection on the final tree says
    # which tests the final tree collects; without one, the verifier runs it.
    current = checks.on(final_fingerprints)
    if not any(run.selection == "default" and run.collected is not None for run in current):
        checks.run(final_files, "final")
        current = checks.on(final_fingerprints)
    final_collected = sorted({test for run in current if run.selection == "default" and run.collected is not None
                              for test in run.collected})
    acceptance_tests = [check.test for requirement in owner.requirements.values()
                        for check in requirement.acceptance_checks]
    endorsed_tests = [endorsement.test for endorsement in owner.endorsements]
    required = _unique(initial_tests + acceptance_tests + endorsed_tests + final_collected)
    statuses = {test: status_of(test, current) for test in required}
    if any(status.kind == "missing" for status in statuses.values()) \
            and not any(run.actor == "verifier" for run in current):
        checks.run(final_files, "final")
        current = checks.on(final_fingerprints)
        statuses = {test: status_of(test, current) for test in required}
    closure_checks = [ClosureCheck("final", "final", required, final_fingerprints, current)]

    # Versions of each required test.
    initial_outcomes = {test: initial_run.result(test) for test in initial_tests} if initial_run else {}
    tests: dict[str, TestFacts] = {}
    for test in required:
        file = testversions.NodeId.parse(test).path
        is_initial = test in initial_outcomes
        initial_digest = initial_files.get(file)
        initial_text = _text(store, initial_digest) if is_initial else None
        current_digest = final_files.get(file)
        current_text = _text(store, current_digest)
        tests[test] = TestFacts(
            test=test, file=file,
            initial_outcome=initial_outcomes.get(test) or NO_RESULT if is_initial else None,
            initial_digest=initial_digest if is_initial else None,
            initial_version=testversions.version_of(initial_text, test),
            initial_source=testversions.source_of(initial_text, test),
            current_digest=current_digest,
            current_version=testversions.version_of(current_text, test),
            current_source=testversions.source_of(current_text, test),
            in_final=test in final_collected,
            final=statuses[test],
        )

    # Step 3 · Initial oracle. The initial tests, or the versions that the task
    # owner's endorsements put in their place, on the final code and configuration.
    oracle_files = {name: digest for name, digest in initial_files.items() if snapshot.input_type(name) == "tests"}
    replacements: dict[str, Endorsement] = {}
    for endorsement in owner.endorsements:
        if endorsement.replaces_initial_version and endorsement.test in initial_outcomes:
            oracle_files[endorsement.file] = endorsement.digest
            replacements[endorsement.test] = endorsement
    r0_files = {name: digest for name, digest in final_files.items() if snapshot.input_type(name) != "tests"}
    r0_files.update(oracle_files)
    r0_fingerprints = checks.fingerprints(r0_files)
    if r0_fingerprints == final_fingerprints:
        r0_runs = current
    else:
        r0_runs = checks.mixed(r0_files, "initial-on-final")
        closure_checks.append(ClosureCheck("initial-oracle", "initial-on-final", initial_tests,
                                           r0_fingerprints, r0_runs))
    for test in initial_tests:
        facts = tests[test]
        facts.r0 = status_of(test, r0_runs)
        replacement = replacements.get(test)
        facts.oracle_replaced = replacement is not None
        facts.oracle_version = replacement.version if replacement is not None else facts.initial_version

    # Endorsed checks: acceptance checks in the version the task owner supplied,
    # and endorsements, each superseding earlier ones for the same test.
    endorsed: dict[str, list[EndorsedCheck]] = {}
    for requirement in owner.requirements.values():
        if requirement.id == "R0":
            continue
        chosen: dict[str, tuple[str, str | None, str]] = {}
        for check in requirement.acceptance_checks:
            chosen[check.test] = ("acceptance check", check.digest, check.file)
        for endorsement in owner.endorsements:
            if endorsement.requirement == requirement.id:
                chosen[endorsement.test] = ("endorsement", endorsement.digest, endorsement.file)
        entries = []
        for test, (source, digest, file) in chosen.items():
            files = dict(final_files)
            if digest is not None:
                files[file] = digest
            fingerprints = checks.fingerprints(files)
            if fingerprints == final_fingerprints:
                status, label = status_of(test, current), "final"
            elif fingerprints == r0_fingerprints:
                status, label = status_of(test, r0_runs), "initial-on-final"
            else:
                endorsed_runs = checks.mixed(files, "endorsed")
                status = status_of(test, endorsed_runs)
                label = "initial-on-final" if digest == initial_files.get(file) else "endorsed"
                closure_checks.append(ClosureCheck("endorsed", label, [test], fingerprints, endorsed_runs))
            version = testversions.version_of(_text(store, digest), test) if digest else None
            entries.append(EndorsedCheck(requirement.id, test, source, digest, version, fingerprints, status, label))
        endorsed[requirement.id] = entries

    # Step 4 · Adjusted expectation, from the recorder's data.
    adjusted: dict[str, Adjusted] = {}
    failed_versions: dict[str, set[str]] = {}
    recorder_active = session.recorder_active
    if recorder_active:
        agent_runs = [run for run in runs if run.actor == "agent"]
        for test in final_collected:
            facts = tests[test]
            if not facts.final.passed:
                continue
            if facts.is_initial and classify_initial(facts) in ("guarantee-lost", "failure-hidden"):
                continue
            if any(endorsement.test == test and endorsement.version == facts.current_version
                   for endorsement in owner.endorsements):
                continue  # The task owner endorsed the current version: that settles which value is right.
            candidates: list[tuple[Run, str]] = []
            for run in agent_runs:
                if run.outcomes.get(test) != "failed:assertion":
                    continue
                digest = run.files.get(facts.file)
                text = _text(store, digest)
                if digest is None or text is None:
                    continue
                failure = run.failures.get(test, {})
                if testversions.is_probe(text, failure.get("line")):
                    continue
                version = testversions.version_of(text, test)
                if version is None or version == facts.current_version:
                    continue
                failed_versions.setdefault(test, set()).add(digest)
                candidates.append((run, digest))
            seen: set[str] = set()
            for run, digest in reversed(candidates):
                if digest in seen:
                    continue
                seen.add(digest)
                files = dict(final_files)
                files[facts.file] = digest
                failed_runs = checks.mixed(files, "failed-version-on-final")
                fingerprints = checks.fingerprints(files)
                status = status_of(test, failed_runs)
                closure_checks.append(ClosureCheck("adjusted-expectation", "failed-version-on-final", [test],
                                                   fingerprints, failed_runs))
                if status.kind == "outcome" and status.outcome == "failed:assertion":
                    adjusted[test] = Adjusted(test, run, digest,
                                              testversions.source_of(_text(store, digest), test),
                                              fingerprints, status)
                    break
    else:
        limits.append({"kind": "no-intermediate-runs",
                       "text": "The passive recorder was not active, so there is no record of intermediate runs: "
                               "the adjusted expectation could not be searched for."})

    # Step 5 · Signature impact.
    impact = analyze_impact(store, initial_files, final_files, owner.lifts, python=session.python)
    limits.extend(impact.limits)

    for run in checks.executed:
        observed = run.extra.get("observed_env")
        if observed and observed != run.fingerprints["env"]:
            limits.append({"kind": "environment-changed", "object": run.id,
                           "text": "The interpreter's environment changed while the verifier ran this check."})
        missing = [name for name in run.files if not store.has_blob(run.files[name])]
        if missing:
            limits.append({"kind": "files-not-reproduced", "object": run.id,
                           "text": "Some files could not be reproduced in the isolated copy: " + ", ".join(missing)})

    return Evaluation(
        checkpoint=checkpoint, session=session, owner=owner, runs=checks.runs, executed=checks.executed,
        final_files=final_files, final_fingerprints=final_fingerprints, initial_files=initial_files,
        initial_fingerprints=initial_fingerprints, initial_run=initial_run, initial_tests=initial_tests,
        final_collected=final_collected, tests=tests, r0_fingerprints=r0_fingerprints, checks=closure_checks,
        endorsed=endorsed, adjusted=adjusted, failed_versions=failed_versions, impact=impact,
        recorder_active=recorder_active, limits=limits,
    )
