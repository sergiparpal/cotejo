# Cotejo

> This repository is a public snapshot of commit 81e3b67 of a private repository, without its history. It was first taken on 27 November 2026 at commit 8e1fb9f and brought up to date on 9 December 2026. The commits and tags that the documents cite, such as `cdeeead` or `acceptance-v2`, belong to that history. The runs of step 0 are attached to the release `step-0-runs-2026-11-26`, and those of the diagnostic with a weaker model to the release `diagnostic-haiku-runs-2026-11-27`. Neither copy holds the identifiers of the account and of the machine, and each release's `REDACTION.md` lists what was replaced. The estimate from earlier real sessions has no release here: its data are the task owner's own sessions, which stay private (docs/estimate-real-sessions.md §9), so their archive is attached, encrypted, only to a release of the private repository. The study of the defects of those same sessions has no release here either, for the same reason (docs/defects-real-sessions.md §9), so its archive too is attached, encrypted, only to a release of the private repository. PROMPT.md, which several documents cite, is not part of this snapshot.
>
> The tags are not here, so `git diff acceptance-v2 -- acceptance/`, the check that docs/mvp-session-2.md and docs/bench-session-3.md give, fails. Git names every tree and file by its content, so comparing hashes checks the same thing. Each command below prints the hash of a path in the current commit, and that hash equals the one the tag holds only if the content is identical:
>
> - `git rev-parse HEAD:acceptance` should print `9d9fbfe4cc3ba38ad7606895030b4adbd343fcc2`, the acceptance cases of `acceptance-v2`;
> - `git rev-parse HEAD:bench/tasks` should print `2348d23f31627b5d2921b62d52d516e6537f03da`, the bench tasks of `bench-tasks-v1`;
> - `git rev-parse HEAD:bench/bench.toml` should print `0d57607f1f6bbb2c2b4772dc11312eb3b5702c43`, the bench parameters of `bench-tasks-v1`;
> - `git rev-parse HEAD:src/cotejo_estimate` should print `feee6b1027077d63f9a9408114a570741a74e9d7`, the estimate's tools of `estimate-tools-v1`;
> - `git rev-parse HEAD:src/cotejo_defects` should print `6ec422c81345052b3808aec2421e6315dc3523ba`, the study's tools of `defects-tools-v1`;
> - `git rev-parse HEAD:src/cotejo_outcome` should print `f86b235984b1ae7d2592598b4ac54cdb697ffa11`, the tools of the study of card c6a of `outcome-tools-v2`.

Cotejo is a harness that checks, when a coding agent ends its turn, what can be considered verified in the version it delivers, without modifying or retraining the LLM. It records the agent's test runs, compares the initial tree with the final one and applies deterministic checks whose authority is separate from the agent. It returns to the agent only what it rejects, each rejection with the condition that closes it. Everything else goes to a report for the task owner.

[SPEC.md](SPEC.md) defines the scope, the rules and the acceptance cases. [ARCHITECTURE.md](ARCHITECTURE.md) shows the components. [CATALOG.md](CATALOG.md) describes the mechanisms.

## Status

This is the MVP of SPEC.md §6: mechanisms c4a (test freshness), c1d (test weakening) and c1e (impact of a signature change) for one host agent, Claude Code, on a local Git repository with Python and pytest. It works in observation mode and in feedback mode. It passes the 33 frozen acceptance cases of the tag `acceptance-v2`, and its hooks have been checked in real Claude Code 2.1.316 sessions in print mode. [docs/mvp-session-2.md](docs/mvp-session-2.md) reports how the MVP was built, the implementation decisions and the limits.

The measurement bench of SPEC.md §9.3 is in [bench/](bench/README.md), with the proposed tasks in [bench/TASKS.md](bench/TASKS.md). It has been checked with one smoke run per arm. [docs/bench-session-3.md](docs/bench-session-3.md) reports how the bench was built. Step 0 ran on 26 November 2026. Its rules gave stop or rethink, and the task owner decided to stop: milestone 1 is complete, and neither step 1 nor milestone 2 follows. [docs/measurement-step-0.md](docs/measurement-step-0.md) records the results and the decision. On 27 November 2026 a diagnostic ran the same tasks with a weaker model, `claude-haiku-5-5`, to see whether Cotejo flags the defects that an agent leaves. Its rules were fixed before it ran and are in [docs/diagnostic-weaker-model.md](docs/diagnostic-weaker-model.md). [docs/diagnostic-weaker-model-results.md](docs/diagnostic-weaker-model-results.md) records the results. The outcome is inconclusive: the agent left 2 escaped defects in 90 normal runs and 4 in 30 trap runs, and none of them lies inside the domain of c4a, c1d or c1e. On 28 November 2026 the task owner reopened the project. Its first step is an estimate from earlier real sessions of Claude Code. The estimate's rules were fixed before any of those sessions was read, and they are in [docs/estimate-real-sessions.md](docs/estimate-real-sessions.md). Its tools are in [src/cotejo_estimate/](src/cotejo_estimate), with the command `cotejo-estimate`, and [docs/estimate-tools.md](docs/estimate-tools.md) reports how they were built and checked. On 29 November 2026 the task owner checked the classification of those sessions, and [docs/estimate-real-sessions-results.md](docs/estimate-real-sessions-results.md) records the results. The outcome is unfavorable: one harmful situation beyond the baseline in 96 sessions, against a threshold of 10. The project stops again, now on evidence from real use. On 29 November 2026 the task owner also adopted a study of the defects that the agent left in those same sessions, and of the mechanisms of the catalog that would have caught them. Its rules were fixed before any of those sessions was read for it, and they are in [docs/defects-real-sessions.md](docs/defects-real-sessions.md). The study does not reopen the project. Its tools are in [src/cotejo_defects/](src/cotejo_defects), with the command `cotejo-defects`, and [docs/defects-tools.md](docs/defects-tools.md) reports how they were built and checked. On 30 November 2026 the task owner checked the study's classification, and [docs/defects-real-sessions-results.md](docs/defects-real-sessions-results.md) records the results. The outcome is unfavorable: the agent left 19 escaped defects in 867 delivery turns, none of them would have shown in the visible suite, and none lies inside a mechanism of the catalog. The project stays stopped. On 1 December 2026 the task owner brought an outside analysis of these limits and of how other projects deal with them. [docs/external-analysis-notes.md](docs/external-analysis-notes.md) keeps what may serve later, with the corrections that the records call for. It does not reopen the project. On 2 December 2026 the task owner reopened the project again, with a card outside the catalog, c6a, that observes the outcome the person asked for where the person would observe it. Its rules were fixed before any session after the estimate's cut-off was read for it, and they are in [docs/observed-outcome-later-sessions.md](docs/observed-outcome-later-sessions.md). The card will be judged on those later sessions once there are 96 of them, or on 31 March 2027 if that comes first. Its tools are in [src/cotejo_outcome/](src/cotejo_outcome), with the command `cotejo-outcome`, and [docs/outcome-tools.md](docs/outcome-tools.md) reports how they were built and checked. On 9 December 2026 the task owner adopted a free exploration on the earlier sessions, to help choose what to fix in writing next. Its prototypes may cross SPEC.md §1, nothing it finds counts as evidence, and it starts after the table of the study of c6a. [docs/exploration-earlier-sessions.md](docs/exploration-earlier-sessions.md) fixes its tracks and its limits.

## Install and check

```bash
uv sync
```

```bash
uv run python -m cotejo.cases
```

```bash
uv run python acceptance/validate.py -v
```

```bash
uv run pytest
```

```bash
uv run pyright
```

- `cotejo.cases` plays every frozen acceptance case with the test agent and compares both the report and the feedback for the agent with what the case expects.
- `acceptance/validate.py` checks the cases themselves. It never runs Cotejo.
- `pytest` runs Cotejo's own tests, and `pyright` checks its types.

## Using it with Claude Code

Never enable Cotejo's hooks in this repository: they would check the session that is developing Cotejo. Use a separate repository. Below, `cotejo` stands for `<cotejo>/.venv/bin/cotejo`, where `<cotejo>` is the path of this checkout.

1. **Write the task settings** in a TOML file and register them for the repository. Without settings, a session runs in observation mode with R0 alone.

   ```toml
   mode = "feedback"          # or "observation": nothing is returned to the agent
   max_rounds = 1             # closures at which rejections can reach the agent
   recorder = true            # the passive pytest recorder
   check_budget_seconds = 300 # budget of each run of the verifier
   # python = "/path/to/the/project/.venv/bin/python"   # interpreter for the tests

   [[requirements]]
   id = "R1"
   text = "monthly_total adds up only the expenses dated in the given month."
   mandatory = true
   acceptance_checks = ["test_expenses.py::test_monthly_total_ignores_other_months"]
   ```

   ```bash
   cotejo task set task.toml --workspace <repository>
   ```

2. **Add the hooks** to that repository's `.claude/settings.local.json`, or to your user settings:

   ```json
   {
     "hooks": {
       "SessionStart": [
         {"hooks": [{"type": "command", "command": "<cotejo>/.venv/bin/cotejo hook claude-code session-start"}]}
       ],
       "Stop": [
         {"hooks": [{"type": "command", "command": "<cotejo>/.venv/bin/cotejo hook claude-code stop"}]}
       ]
     }
   }
   ```

3. **Work as usual.** The SessionStart hook opens a session, takes the initial snapshot and runs the initial tests in an isolated copy. It activates the recorder through `CLAUDE_ENV_FILE`, so no repository file changes. Each time the agent ends its turn, the Stop hook requests closure. In feedback mode, while rounds remain, the rejections reach the agent through the hook's `decision: "block"`. In observation mode nothing reaches it. The report keeps under `feedback.withheld` the rejections that did not reach the agent, in observation mode or once the rounds are used up. Claude Code also ends a turn after eight consecutive blocks with no tool call in between. It announces each block as a Stop hook error, although the hook worked, and gives the reason to the agent.

   Claude Code cancels a command hook after 600 seconds unless the hook sets `timeout`. A closure can run the suite more than once, each run within `check_budget_seconds`. With a slow suite, give the Stop hook a larger `timeout`, because a cancelled closure writes no report.

4. **Read the report**, written for the task owner under `~/.local/state/cotejo/sessions/<session>/reports/`, or set `COTEJO_HOME` to keep sessions elsewhere:

   ```bash
   cotejo report --workspace <repository>
   ```

5. **Record decisions** from your own terminal. The command asks you to type `confirm`. It refuses to run from the agent's process and keeps any such attempt as a proposal.

   ```bash
   cotejo decide --workspace <repository> --endorse test_fahrenheit.py::test_to_fahrenheit --requirement R1
   ```

   ```bash
   cotejo decide --workspace <repository> --change-requirement R1 --text "any positive integer"
   ```

   ```bash
   cotejo decide --workspace <repository> --lift-obligation orders.create_order --location importer.py:5 --how accept-risk
   ```

The agent can ask c1e about a change before making it: `cotejo query c1e --patch change.diff` applies the diff in an isolated copy and lists the direct calls it would leave without a required argument. In feedback mode, the SessionStart hook tells the agent about this command in one line. `cotejo state` answers a query about the session state.

## Layout

| Path | Content |
|---|---|
| `src/cotejo/snapshot.py` | Tree listing, fingerprints per input type and environment |
| `src/cotejo/store.py` | Session ledger: ordered entries, content-addressed blobs, run streams |
| `src/cotejo/recorder.py` | Passive pytest recorder, a plugin activated through the environment |
| `src/cotejo/session.py` | Task settings, Cotejo's home, opening a session |
| `src/cotejo/checks.py` | Runs and checks in isolated copies, with budget and identity by fingerprints |
| `src/cotejo/verifier.py` | Closure sequence: freshness, initial oracle, adjusted expectation, signature impact |
| `src/cotejo/impact.py` | c1e, delegated to pyright |
| `src/cotejo/policy.py` | Default policy: states, findings, pending decisions, rejections |
| `src/cotejo/evidence.py`, `report.py` | The report for the task owner and the feedback for the agent |
| `src/cotejo/operations.py` | Request closure, record decision, query mechanism, query state |
| `src/cotejo/hosts/claude_code.py` | Claude Code's SessionStart and Stop hooks |
| `src/cotejo/testagent.py`, `cases.py` | The test agent and the case runner |
| `src/cotejo_bench/` | The measurement bench: task format, sandbox, runner, end-of-turn check, judge, validator and results table |
| `bench/` | The bench's parameters and tasks; its runs go to `bench/runs/`, which Git ignores |
| `tests/` | Cotejo's own tests |
| `acceptance/` | The frozen acceptance cases (tag `acceptance-v2`) |
