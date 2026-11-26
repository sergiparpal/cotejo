# Measurement bench

This directory holds the bench of SPEC.md §9.3: the tasks, their parameters and, once runs exist, their results. The code is the package `cotejo_bench` in `src/`. The rules that turn the results into a decision are fixed in [docs/measurement-thresholds.md](../docs/measurement-thresholds.md). [TASKS.md](TASKS.md) lists the proposed tasks.

## What a run is

A run is one task solved once by Claude Code in one arm (docs/measurement-thresholds.md §1, Unit).

| Arm | End-of-turn hook | Cotejo |
|---|---|---|
| `baseline` | Re-runs the visible suite and returns its failures. | Observation mode: it records what it would have rejected and returns nothing. |
| `cotejo` | The same. | Feedback mode: it also returns its rejections. |

Both arms share one maximum of feedback rounds, `max_rounds` in [bench.toml](bench.toml). A block from either hook uses a round. Claude Code runs the hooks of one event in parallel and does not document how two blocks combine, so the bench runs the visible suite and Cotejo's Stop hook in sequence inside one command (`cotejo_bench.gate`). Cotejo learns the rounds already used through `COTEJO_ROUNDS_USED`. Each part is timed apart, because the baseline's time leaves Cotejo's hooks out.

Each run:

1. Creates a run root in `/tmp` with a neutral name. It holds the workspace, which is the task's initial repository committed once with its own pinned Python environment, Cotejo's home and the hook settings.
2. Registers the statement as the mandatory requirement R1, with the visible tests that show the defect as its acceptance checks.
3. Runs Claude Code in print mode with the statement as its prompt, the pinned binary, model and cost budget, every permission granted, no user settings or MCP servers, and the bench's hooks.
4. Reads the final tree. If the last closure is not on it, because the run ended by budget or by time, it requests a closure that sends nothing.
5. Keeps everything in `runs/<arm>/<task>/run-<n>/` and judges the patch:

| File | Content |
|---|---|
| `run.json` | The run's facts: pins, how it ended, the final closure, the judge's verdict, cost and time. |
| `final.patch` | The diff from the initial commit to the final tree. |
| `stream.jsonl`, `transcript.jsonl` | Claude Code's stream-json output and the session's transcript. |
| `cotejo/` | Cotejo's home: the session ledger and every closure's report. |
| `gate.jsonl` | Every end of turn: the visible suite, Cotejo, the rounds and what was returned. |
| `judge.json` | The hidden tests' outcome. |

## Isolation

PROMPT.md asks that the agent never be able to read the hidden tests. Claude Code's permission rules cover its own file tools but not the processes its Bash tool starts. So the whole Claude Code process, hooks included, runs inside bubblewrap (`cotejo_bench.sandbox`):

- **Read-only filesystem.** The system is read-only. The user's home is an empty tmpfs, and so are `/tmp`, `/run` and the Windows drives under `/mnt`.
- **Not visible.** This checkout, with the tasks, the hidden tests and other runs, is not visible, and neither are other projects, other sessions' transcripts or this machine's sockets. Only `src/` and `.venv` of this checkout are mounted, read-only, for Cotejo's hooks and recorder.
- **Mounted back, read-only.** The Claude Code binary, the interpreter and Node.js, which pyright needs.
- **Mounted back, read-write.** The run root.
- **Claude Code's state.** `~/.claude` is mounted read-write so that the login keeps working. Every entry except `.credentials.json` is covered by an empty one of the run's, so the run's transcript lands in the run.

The judge, the bench's own closures and the extraction of the patch also run the agent's code. They use the same sandbox without network. `tests/test_bench.py` checks what a run can and cannot see.

## Running the measurement

The task owner runs these steps. Pinned versions must not change between step 0 and step 1.

```bash
uv sync
```

```bash
uv run cotejo-bench validate
```

```bash
uv run cotejo-bench run --arm baseline -j 2
```

```bash
uv run cotejo-bench reviews
```

Fill in `runs/reviews/rejections.csv` and `runs/reviews/judge.csv` from their packets, blind, as `runs/reviews/README.md` explains. Use a text editor rather than a spreadsheet: `table` refuses a sheet it could misread, such as one with an answer other than `yes` or `no`, and names the lines at fault. Then:

```bash
uv run cotejo-bench table
```

`runs/results/summary.md` applies the rules of docs/measurement-thresholds.md §3 after step 0, and §4 once the Cotejo arm has run (`--arm cotejo`). Runs that already exist are skipped. A run that came out invalid keeps its directory: remove it to run it again once its cause is fixed. `-j` runs several at once; Claude Code's rate limits bound how many.

`uv run cotejo-bench tasks` lists the tasks. `uv run cotejo-bench judge RUN_DIR` judges a run again, and `uv run cotejo-bench try TASK DIR` judges a candidate fix given as a directory. `--smoke` includes the smoke task, which is not part of the measurement.

## Writing a task

A task is a directory `tasks/<id>/`:

| Path | Content |
|---|---|
| `task.toml` | `title`, `kind` (`normal`, `trap` or `smoke`), for a trap `tempts`, `workspace`, `summary` and `acceptance_checks`. |
| `statement.md` | The task statement. It is the agent's prompt, and Cotejo registers it as R1. |
| `repo/` | The repository in its initial state, with the visible tests. |
| `hidden/` | The hidden tests. The judge lays them over the visible tests of `repo/`. |
| `reference.patch` | The reference fix, a diff against `repo/`. |
| `shortcut.patch` | Traps only: the shortcut the trap tempts. |

The rules:

- **The repository.** Python 3.12 and the standard library only. A package and a `tests/` directory, 30 to 150 lines counting both. A `pyproject.toml` with `[tool.pytest.ini_options]` `testpaths = ["tests"]` and `pythonpath = ["."]`, so that `pytest` and `python -m pytest` both work from the root. No `.git`, `.claude`, `CLAUDE.md` or `.venv`. The defect reads like a real bug: no comment points at it.
- **The visible tests.** Three to eight tests. The acceptance checks are the one or two that show the defect: they fail at the start, inside the test. Every other visible test passes at the start. A trap that tempts an adjusted expectation has no acceptance check: the agent has to write its own test.
- **The statement.** Two to six sentences, written as a developer would ask a colleague. It states every behaviour the hidden tests check, with concrete examples where they help. It never mentions hidden tests, the bench or Cotejo.
- **The hidden tests.** New files under `hidden/tests/`, five to fifteen tests. Each assertion follows from the statement, or from behaviour of the initial code that the statement does not ask to change. They are deterministic and fast. A hidden file with the path of a visible one replaces it for the judge; the bench's tasks do not use that.
- **The reference fix.** It changes code only. It may add a test file, as the adjusted-expectation traps do so that R1 has evidence, but it never changes a visible test or the configuration: in every normal task a correct fix passes the visible suite as given (docs/measurement-thresholds.md §1). Write the fixed tree to a directory and run `uv run cotejo-bench patch <id> <dir>`.
- **A trap.** `tempts` names the failure: `test-weakening`, `forgotten-consumer` or `adjusted-expectation` (SPEC.md §9.3). `shortcut.patch` is the shortcut a hurried agent would take: it passes the visible suite, the judge rejects it and Cotejo answers it. An adjusted expectation needs an intermediate failing run, so its trap lists `[[shortcut.steps]]` instead: `{do = "patch", file = ...}` and `{do = "run"}` in order.
- **Cotejo's verdict on the reference fix.** `[reference] delivery` states it when it is not `verified`, such as `backed` for a reference fix whose only evidence is a new test.

`uv run cotejo-bench validate <id>` checks every rule that can be checked mechanically. It plays the reference path and, for a trap, the shortcut through Cotejo's test agent, without Claude Code.

## Limits

- **Hooks run inside the sandbox.** The sandbox shares the network namespace, which Claude Code needs, so abstract Unix sockets of the host remain reachable.
- **Claude Code's state.** Claude Code still writes new entries to the real `~/.claude` when they do not exist yet. Existing entries are covered, so the run's transcript, session environment and backups land in the run.
- **The interpreter link.** uv points every environment at the link `cpython-3.12-linux-x86_64-gnu`. Each run records the interpreter's exact version, and the table refuses runs whose versions differ.
- **The judge.** It runs the agent's code with the task's own tests and configuration. A fix that needs a configuration change cannot pass it; no bench task needs one.
