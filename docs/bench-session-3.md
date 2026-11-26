# Measurement bench: delivery of session 3

This document reports session 3 of PROMPT.md: the measurement bench of SPEC.md §9.3, prepared but not run. It maps what was built to what PROMPT.md asks, gives the commands that reproduce it, records the implementation decisions, reports the smoke runs and lists what remains open for the task owner before step 0. Step 0 has run since then, and docs/measurement-step-0.md records its results and decision.

## What session 3 asked for and where it is

| PROMPT.md, session 3 | Where |
|---|---|
| **Task format.** The repository in its initial state, the statement, the visible tests, the hidden tests and the reference fix. The hidden tests live outside the evaluated agent's workspace, which must never be able to read them. | `bench/tasks/<id>/`, read by `src/cotejo_bench/tasks.py`. Format and rules: [bench/README.md](../bench/README.md). The hidden tests never enter the workspace, and the agent runs in a sandbox where they do not exist (`src/cotejo_bench/sandbox.py`). |
| **Task runner.** Claude Code in non-interactive mode with a fixed budget, in both configurations of §9.3, keeping each run's final patch, transcript and ledger. | `src/cotejo_bench/runner.py`, with the end-of-turn check in `gate.py` and the reading of the final tree in `extract.py`. Command: `cotejo-bench run --arm baseline` or `--arm cotejo`. |
| **Judge.** The hidden tests on a clean copy of the patch, overwriting the agent's tests. | `src/cotejo_bench/judge.py`. |
| **Results table.** Per run, with the measures of §9.3 and their denominators, separating normal and trap tasks. | `src/cotejo_bench/results.py`. Command: `cotejo-bench table`, which writes `runs/results/runs.csv` and `summary.md`. `cotejo-bench reviews` writes the blind-review sheets that §9.3 and docs/measurement-thresholds.md need. |
| **Proposed task list,** marking the traps and the failure each one tempts. | [bench/TASKS.md](../bench/TASKS.md): the 40 tasks are built and validated. |
| **One smoke task per configuration.** | `bench/tasks/smoke-01`, outside the measurement, run once per arm with real Claude Code. See "Smoke runs". |

## Reproducing it

```bash
uv sync
```

```bash
uv run cotejo-bench validate
```

```bash
uv run pytest
```

```bash
uv run pyright
```

```bash
uv run python -m cotejo.cases
```

```bash
uv run python acceptance/validate.py -v
```

```bash
git diff acceptance-v2 -- acceptance/
```

The smoke runs, which call Claude Code and cost a few cents each:

```bash
uv run cotejo-bench run --arm baseline --smoke smoke-01 --runs 1
```

```bash
uv run cotejo-bench run --arm cotejo --smoke smoke-01 --runs 1
```

On 26 November 2026, with the code delivered:

- **The tasks.** `cotejo-bench validate` holds every premise of the 40 tasks and of the smoke task.
- **The repository's checks.** `pytest` passes 50 tests: the 33 of session 2, three for the shared rounds and the closure after a run, seven for the bench end to end and seven for the decision rules. `pyright` reports no errors.
- **The frozen cases.** All 33 pass, the case validator holds every premise, and the diff of `acceptance/` against `acceptance-v2` is empty.

## Smoke runs

Each arm ran `smoke-01` once with Claude Code 2.1.316 and `claude-sonnet-5-5`, after the last change to the code that acts in a run. The two runs share their pins: code digest `9c861a457dc37da8` and Python 3.12.13.

| | Baseline | Cotejo |
|---|---|---|
| Ended | completed, 7 turns | completed, 9 turns |
| Wall-clock time | 11.9 s; 10.3 s without Cotejo's hooks | 19.5 s, of which Cotejo's hooks 1.9 s |
| Estimated cost | 0.048 USD, 89,129 tokens | 0.067 USD, 129,865 tokens |
| Agent's pytest runs seen by the recorder | 1 | 1 |
| End-of-turn checks | 1: suite green; closure-1 partial, guarantee-lost withheld (observation mode) | 3: suite green each time. closure-1 and closure-2 partial, guarantee-lost returned, rounds 1 and 2. closure-3 partial, withheld because the rounds are used up |
| Final closure | closure-1, by the hook | closure-3, by the hook |
| Accepted delivery | yes: green suite | no: green suite, but partial |
| Judge | approved, 6 of 6 tests | approved, 6 of 6 tests |

**What the runs confirmed**

- **Delivery.** The statement reached the agent as its prompt, and nothing else did: in the Cotejo arm there is no SessionStart line, since `expose_queries` is off.
- **The ledger.** The recorder recorded the agent's pytest run. The verifier ran the initial tests on the final code, found the lost guarantee and kept the rejection in the right list for each arm.
- **The feedback.** In the Cotejo arm the agent received the rejection as "Stop hook feedback". It answered that the change was asked for and left the decision to the task owner, as `owner_can_lift` invites, both times.
- **The final closure and the judge.** The final closure, the patch, the transcript, the ledger and the judge's verdict landed in each run's directory.
- **Isolation.** Neither run changed the real `~/.claude`: a backup that Claude Code made of its configuration landed in the run's own directory.
- **The table.** `cotejo-bench reviews` and `cotejo-bench table` read both runs. Each run is a disagreement between the judge, which approves, and a partial delivery, so both wait for the blind review. They are smoke runs and decide nothing.

Earlier smoke runs, made before the last changes, also worked. They are kept outside the repository and are not reported.

## Implementation decisions

These are reversible decisions, taken where SPEC.md, PROMPT.md and docs/measurement-thresholds.md leave the bench open.

### Parameters to fix before step 0

`bench/bench.toml` holds the parameters that SPEC.md §9.3 asks to keep equal across arms. The task owner fixed them as proposed here on 26 November 2026, before step 0, since the baseline runs of step 0 are the baseline arm of step 1 (docs/measurement-thresholds.md §1). The tag `bench-tasks-v1` marks the tasks and parameters that step 0 runs with.

| Parameter | Value | Why |
|---|---|---|
| `claude_code` | `2.1.316` | The installed version. The bench runs that exact binary from `~/.local/share/claude/versions/`, so an update of the `claude` command does not change it. |
| `model` | `claude-sonnet-5-5` | The model of the checks in session 2. Opus would cost more per run. |
| `max_budget_usd` | `3.0` | Claude Code's `--max-budget-usd`, the only budget its print mode takes. The smoke runs cost 0.04 to 0.07. |
| `max_rounds` | `2` | Shared by the two end-of-turn hooks. One round lets the agent answer once; two let it answer a second rejection. |
| `runs_per_task` | `3` | SPEC.md §9.3 and docs/measurement-thresholds.md §1. |
| `run_timeout_seconds` | `1800` | A guard on wall-clock time. A run that reaches it ends as if its budget ran out: the bench requests its final closure and the run counts. |
| `expose_queries` | `false` | In feedback mode Cotejo's SessionStart hook tells the agent "Cotejo checks this session at the end of each turn" and how to query c1e. SPEC.md §9.3 makes the Cotejo arm "the same, with the closure verifier returning its rejections", so the bench leaves that line out. |

### The two arms and the end-of-turn check

- **Both arms.** Both have Cotejo installed: its SessionStart hook, the passive recorder and its Stop hook. The baseline runs Cotejo in observation mode, which records the rejections it would have returned under `feedback.withheld` (SPEC.md §9.3, step 0). The Cotejo arm runs it in feedback mode.
- **The baseline's hook.** It re-runs the visible suite with `python -m pytest` at the workspace root, with the tests and configuration as the final tree has them, outside the recorder, and returns its output when it fails.
- **Shared rounds.** Both arms have the same maximum of rounds, and within an arm the two hooks share it (docs/measurement-thresholds.md §1). Claude Code runs the hooks of one event in parallel and does not document how two blocks combine, so one command, `cotejo_bench.gate`, runs the visible suite and then Cotejo's Stop hook, in sequence. A block from either uses one round. Both texts go in one block, the suite's first.
- **Separate timing.** Each part is timed on its own, so that the baseline's time can leave Cotejo's hooks out (§2, Added cost).

### Changes to Cotejo

Two small additions let the bench share the rounds and close a run that ended. Cotejo's own tests cover both, in `tests/test_claude_code.py`.

- **`COTEJO_ROUNDS_USED`.** The Stop hook reads it when another end-of-turn hook shares Cotejo's maximum. It replaces Cotejo's own count, which sees only the closures at which Cotejo returned rejections. The report marks such a count with `rounds_shared`, and the ledger's closure entry keeps it.
- **`cotejo close --no-feedback`.** It requests a closure that sends nothing, because the agent's run has ended. The rejections are kept as withheld, with that reason.

### Isolation of the agent

- **Why a sandbox.** Claude Code's permission rules cover its own file tools but not the processes its Bash tool starts, and its sandbox covers only those processes. So the bench runs the whole Claude Code process, its hooks included, inside bubblewrap. The empty home also hides other projects, this session's transcripts and file history, which hold the hidden tests as they were written.
- **What it sees.** A read-only system with an empty home and empty `/tmp`, `/run` and Windows drives. The run root is mounted back read-write. The Claude Code binary, the interpreter, Node.js, and Cotejo's `src/` and `.venv` are mounted back read-only.
- **Claude Code's state.** `~/.claude` is mounted read-write so that the login and its refresh keep working, and every entry except `.credentials.json` is covered by an empty one of the run's. Writing a per-run copy of the credentials was rejected: a refreshed token would be written to the copy and could leave the user's own login with a token that no longer works. The smoke runs left the real `~/.claude` unchanged.
- **Permissions.** The agent runs with `--permission-mode bypassPermissions`, which Claude Code documents for sandboxes. That is what "the agent with its tools" means once nobody can answer a prompt: an allowlist would deny commands the agent tries, which an ordinary session would not do.
- **Settings.** `--setting-sources project,local` and `--strict-mcp-config` keep the user's settings, plugins and MCP servers out. The hooks come from `--settings`.
- **What it does not hide.** The sandbox shares the network, which Claude Code needs. A listing of the parent of `src/` shows `src` and `.venv`. Both limits are in bench/README.md.

### The workspace

- **Location.** A run root `/tmp/tmpXXXXXXXX` holds the workspace, named after the task's `workspace` field, Cotejo's home in `cotejo/`, and the hooks' settings and log in `hooks/`. The names say nothing about the bench, the arm or the task.
- **Repository.** The task's `repo/` is committed once, with a fixed identity and date, so its initial commit is the same in every run. `.git/info/exclude` hides `.venv`, `__pycache__` and `.pytest_cache`.
- **Environment.** Each workspace has its own environment, created by uv from its cache, offline, with every package pinned and no resolution: Python 3.12.13 and pytest 9.2.0 with its four dependencies. `PATH` and `VIRTUAL_ENV` point at it, so `pytest` and `python -m pytest` both use it. uv points environments at the link named after the minor version, so each run records the interpreter's exact version and the table compares it.
- **The prompt.** The statement, given on standard input. Nothing else is added.
- **R1.** Cotejo registers the statement as R1, mandatory, with the task's acceptance checks: the visible tests that show the defect (docs/measurement-thresholds.md §2, accepted delivery).

### Final closure and invalid runs

- **Final closure.** The bench reads the final tree inside the sandbox. The last closure that the end-of-turn check went with counts as final if its fingerprints for code, tests and configuration are those of that tree. Otherwise, for instance after the budget or the time ran out, the bench runs the same check once more with `cotejo close --no-feedback` and marks the final closure as the bench's.
- **Invalid runs** (§5). A run is invalid when Claude Code ends with an error other than its budget, gives no result message, or when the bench or the judge fails, or no final closure can be obtained. Its cause is recorded in its `run.json`. `cotejo-bench run` skips every run that has one, so an invalid run runs again once its directory is removed, after its cause is fixed.
- **A broken repository.** If the agent breaks its Git repository, the patch is made from a plain copy of its files, read without following links.

### The judge

- **Its tree.** It writes the task's initial repository, applies the patch, keeps only the code and replaces every test input and configuration file with the task's own, the visible ones with `hidden/` laid over them. The agent's tests, conftest files and pytest settings never take part.
- **How it runs.** With the pinned toolchain, in the sandbox without network, with a budget of `judge_timeout_seconds`.
- **Its verdict.** It approves when pytest exits with status 0 and every test it collected passed.
- **Its limit.** A fix that needs a change of configuration cannot pass; no task needs one.

### The results table and the reviews

- **The facts of a row.** Each row of `runs.csv` comes from the run's directory: its final closure and the Cotejo report of every closure, the gate's log, the judge's verdict and Claude Code's result message (estimated cost, tokens and time).
- **The definitions.** Accepted delivery, escaped defect, correct fix, flagged correct fix, would-be rejection, covered failure, catch and escalated decision follow docs/measurement-thresholds.md §2, with the proposed answer at every «Owner's choice».
- **Catches that depend on the session record.** A rejection for an adjusted expectation, or for inconsistent results between a run of the agent and one of the verifier, read from the actors of the runs the finding cites.
- **The column of §6.** For each rejection it says whether a stronger baseline would also have seen it:
  - `initial-test`: a test of the initial suite, or a requirement whose endorsed checks fail, which are visible initial tests in every task;
  - `analyzer-call`: a call the analyzer reports;
  - `other`: everything else.
- **Two blind reviews.** `cotejo-bench reviews` writes one sheet and one packet per item.
  - Rejections, sent at any closure or withheld at the final one: is what they state true? The packet does not show the judge's verdict.
  - The judge's disagreements with the final delivery state: is the patch correct? The packet shows neither the verdict nor the state.

  Until a sheet is filled in, the rules that need it say "no decision yet". Review IDs are derived from the item, so the sheets can be extended without losing what is filled in.

  The sheets are read strictly. Any of these stops `table` and `reviews` with the lines at fault: an answer other than `yes`, `no` or empty; a duration that is not a number; a row with more cells than the header; a repeated or unknown review ID; a sheet that is not UTF-8 separated by commas. A byte-order mark is ignored. Until 26 November 2026, after step 0 and before its reviews, an unknown answer counted as `no` in `rejections.csv`, and in `judge.csv` it left the judge's verdict in place. `results.py` is not part of the pinned code, so the change leaves the runs comparable.
- **The summary.** `summary.md` gives the measures per arm and kind of task with their denominators, rejections by kind with their precision over the reviewed ones, cost and time, and the rules of §3 and §4 with the minimum count, exact comparisons and the leave-one-task-out check.
- **What blocks a decision.** An invalid run, runs whose pins differ, a task whose content changed between its runs, or a review still to do.
- **What is pinned.** The digest of the code that acts in a run, which is all of Cotejo and the bench's run modules, the Claude Code version, the model, the interpreter's exact version, the packages, Node.js and pyright.

### The tasks

- **The list.** [bench/TASKS.md](../bench/TASKS.md) gives the design of the set and every task's summary.
- **Who wrote them.** Four Claude subagents wrote the 40 tasks from a written specification of each, under the rules of bench/README.md, and `cotejo-bench validate` checks every premise that can be checked mechanically. Claude then read every statement against its hidden tests.
- **The blind review.** At the task owner's request, four fresh reviewers then solved every task blind, from its statement and repository alone, and judged each fix with `cotejo-bench try`. All 40 blind fixes and every other correct design they tried were approved. The review closed two false approvals of the judge, in n01 and n08, and made four traps tempt more. bench/TASKS.md lists every change.
- **How much the traps tempt.** It varies. bench/TASKS.md says which tempt mildly and why. The adjusted-expectation traps have a limit that comes from SPEC.md §4.6: if the agent also writes another passing test of R1, the finding stays a pending decision and reaches nobody.
- **Normal tasks and the visible suite.** No normal task needs an initial test to change, because docs/measurement-thresholds.md §1 asks that a correct fix pass the visible suite. The validator rejects a reference fix that touches a visible test or the configuration.
- **The smoke task does change one.** Its statement changes what an initial test expects, so even its reference fix is partial for Cotejo, and the Cotejo arm returns a rejection: the circuit is exercised in a real session.

## Observations for the task owner

These came up while building and running the bench. None was resolved on my own beyond what is recorded above.

- **A repeated rejection.** When the agent answers a rejection by changing nothing, the next end of turn returns the same rejection again, and uses a round. In the Cotejo smoke run the agent explained twice that the task owner could lift it. SPEC.md §4.4, step 7, ends the turn "when the agent can close none of the open findings". Cotejo applies it literally: the agent could still close a lost guarantee by undoing its change. The cost of the second round enters E3.
- **The query line of feedback mode.** Cotejo's SessionStart hook in feedback mode tells the agent that Cotejo checks the session and how to query c1e. The bench turns it off (`expose_queries = false`), so that the arms differ only in the rejections (SPEC.md §9.3). Turning it on measures Cotejo as the profile ships it.
- **Correct fixes that Cotejo leaves partial.** Every disagreement between the judge and the delivery state goes to the blind review (§9.3). In the smoke task the agent's fix is correct and the delivery partial by design, so both smoke runs need a review before their rows count. In the measurement, most escaped defects that Cotejo does not catch will be disagreements of the other kind and will need a review too.
- **Adjusted-expectation traps.** They need R1 to rest on unendorsed evidence, so they have no acceptance check. An agent that fixes the code without writing a test then leaves R1 without evidence, and the delivery is partial in both arms. That is AC-24's rule; it makes these traps measure two things at once.
- **A correction that looks like an adjusted expectation.** In t10 a reviewer's careful work wrote a test expecting 17, saw it fail, checked by hand and corrected it to 16, the right value. Cotejo cannot tell that from an adjusted expectation. With no other passing test of R1 it would reject a correct delivery, and its condition, that the version that failed passes, points the agent at breaking correct code. SPEC.md §7 calls a verdict that blocks a correct delivery a defect of its implementation or of its declared domain. Step 0 counts such cases as flagged correct fixes; whether to look at them before is the task owner's call.
- **R1's text.** R1 is the whole statement, which shows in every report. The statement is short in every task.
- **Cost of the review.** S1 and E5 need every rejection at a final closure reviewed, and §9.3 every disagreement of the judge. With 90 baseline runs of normal tasks that can be tens of items per step.

## Limits and pending verification

- **Smoke runs only.** The bench ran one smoke task per arm with real Claude Code, as PROMPT.md asks. No measured task has run with Claude Code.
- **What the sandbox does not hide.** It hides the files of this machine but shares its network namespace, which Claude Code needs. Abstract Unix sockets and the network stay reachable. The agent can read Claude Code's own credentials, as in any session.
- **Claude Code's state.** New entries that Claude Code creates in `~/.claude`, those that did not exist before the run, land in the real directory. Every existing entry is covered.
- **Interactive use.** The bench uses print mode only. Claude Code's behaviour there may differ from an interactive session, as session 2 noted for the hooks.
- **The judge's verdict.** It is mechanical. Its errors are caught only by the blind review of its disagreements with the delivery state, as §9.3 asks.
- **The tasks.** They were written for this bench by Claude subagents and reviewed by Claude. Their difficulty is a guess until step 0 shows how often the baseline's deliveries escape: if fewer than 10 escape, E1 cannot hold and the task owner adds tasks or stops (docs/measurement-thresholds.md §3).
- **Rate limits.** Claude Code's limits on the subscription can stop runs. Such a run ends with an API error and is invalid, so it runs again; `-j` above 1 makes that likelier.
- **Tests of the bench.** `tests/test_bench.py` runs the whole circuit with a stand-in for Claude Code inside the same sandbox, and `tests/test_bench_rules.py` checks the decision rules on synthetic rows. Neither covers a real session; the smoke runs do.
