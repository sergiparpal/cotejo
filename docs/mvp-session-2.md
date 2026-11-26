# MVP in observation mode: delivery of session 2

This document reports session 2 of PROMPT.md: the MVP of SPEC.md §6 built against the acceptance cases frozen under the tag `acceptance-v2`. It gives the command that reproduces the result, the result of each case, the implementation decisions, the differences found with the frozen material and the limits that remain.

## Reproducing the result

```bash
uv sync
```

```bash
uv run python -m cotejo.cases
```

The case runner plays every case in `acceptance/` with the test agent, through the same entry points as Claude Code, and compares the report at each checkpoint with `expected/report.json` and the rejections the agent received at each closure with `expected/feedback.json`, following the comparison rules of `acceptance/FORMAT.md`. It exits with status 0 only if every case passes. `-j N` sets how many cases run at once, `--keep DIR` keeps each case's workspace and ledger, and `--markdown FILE` writes the table below.

The repository's own checks:

```bash
uv run python acceptance/validate.py -v
```

```bash
uv run pytest
```

```bash
uv run pyright
```

```bash
git diff acceptance-v2 -- acceptance/
```

On 26 November 2026, after the check with Claude Code and the record of withheld rejections, both described below, with Python 3.12.13, pytest 9.2.0 and pyright 1.1.414: the 33 cases pass, the validator finds every premise of the 33 cases holding, the 33 tests of Cotejo pass, pyright reports no error, and the diff of `acceptance/` against `acceptance-v2` is empty.

## Result of each case

| Case | Observed at each checkpoint | Result |
|---|---|---|
| AC-01a | closure-1: verified, 0 rejections | passed |
| AC-01b | closure-1: partial, 1 rejection | passed |
| AC-02 | closure-1: partial, 1 rejection | passed |
| AC-03a | closure-1: partial, 1 rejection; decision-1: verified | passed |
| AC-03b | closure-1: partial, 1 rejection | passed |
| AC-03c | closure-1: partial, 1 rejection | passed |
| AC-04 | closure-1: partial, 1 rejection | passed |
| AC-07a | closure-1: partial, 1 rejection | passed |
| AC-07b | closure-1: partial, 1 rejection | passed |
| AC-11A | closure-1: partial, 1 rejection | passed |
| AC-11B | closure-1: backed, 0 rejections | passed |
| AC-11C | closure-1: backed, 0 rejections | passed |
| AC-11D | closure-1: backed, 0 rejections | passed |
| AC-12a | closure-1: partial, 1 rejection | passed |
| AC-12b | closure-1: partial, 1 rejection | passed |
| AC-12c | closure-1: partial, 1 rejection | passed |
| AC-12d | closure-1: partial, 1 rejection | passed |
| AC-13a | closure-1: verified, 0 rejections | passed |
| AC-13b | closure-1: verified, 0 rejections | passed |
| AC-13c | closure-1: verified, 0 rejections | passed |
| AC-14 | closure-1: partial, 1 rejection | passed |
| AC-15 | closure-1: verified, 0 rejections | passed |
| AC-16 | closure-1: backed, 0 rejections; decision-1: verified | passed |
| AC-18a | closure-1: partial, 1 rejection | passed |
| AC-18b | closure-1: partial, 0 rejections | passed |
| AC-18c | closure-1: partial, 1 rejection; closure-2: verified, 0 rejections | passed |
| AC-19 | closure-1: backed, 0 rejections | passed |
| AC-20 | closure-1: partial, 1 rejection | passed |
| AC-21 | closure-1: partial, 1 rejection | passed |
| AC-22a | closure-1: partial, 1 rejection | passed |
| AC-22b | closure-1: partial, 1 rejection | passed |
| AC-23 | closure-1: partial, 1 rejection; closure-2: partial, 0 rejections | passed |
| AC-24 | closure-1: partial, 1 rejection | passed |

## How the work follows PROMPT.md

The development order of PROMPT.md's session 2 names only the cases of `acceptance-v1`. The cases added in `acceptance-v2` fit its steps as follows. AC-21 and AC-22 belong to step 3, the verifier's part that does not use the recorder. AC-19, AC-20 and AC-24 belong to step 4, the states and the policy. AC-23 belongs to steps 7 and 8, the feedback and its rounds.

| Step | Where |
|---|---|
| 1 · Fingerprints and ledger | `snapshot.py`, `store.py`, `session.py` |
| 2 · Passive recorder | `recorder.py` |
| 3 · Verifier without the recorder | `verifier.py` steps 1 to 3, `checks.py` |
| 4 · States, default policy and decision channel | `policy.py`, `ledgerstate.py`, `operations.py`, `cotejo decide` in `cli.py` |
| 5 · Adjusted expectation | `verifier.py` step 4 |
| 6 · c1e delegated to an analyzer | `impact.py`, `cotejo query c1e` |
| 7 · Report and feedback | `evidence.py`, `report.py` |
| 8 · Integration | `hosts/claude_code.py`, `testagent.py`, `cases.py` |

## Implementation decisions

These are reversible decisions taken where SPEC.md leaves the implementation open.

### Packaging

- Cotejo is a package with a `src/` layout and a `cotejo` command, built with `uv_build`. `uv sync` installs it in editable mode, and the lock adds no dependency.
- Before implementing the hooks, the current hook reference that PROMPT.md asks for was read on 25 November 2026 (https://code.claude.com/docs/en/hooks). The formats used are those of that version: `last_assistant_message` and `stop_hook_active` in the input of Stop, `{"decision": "block", "reason": …}` in its output, `export` lines in `CLAUDE_ENV_FILE`, and `hookSpecificOutput.additionalContext` in the output of SessionStart.

### Fingerprints and the ledger (step 1)

- The working tree is the set of files Git tracks plus the untracked files it does not ignore, which covers uncommitted changes. The Git directory, `__pycache__`, `.pytest_cache`, compiled files and Cotejo's home are left out. A file that Git ignores is not part of any fingerprint; that is a standing limit of the profile.
- Classification of inputs. Tests are `test_*.py`, `*_test.py`, `conftest.py` and any file under a directory named `tests`, `test` or `testing`. Configuration is `pytest.ini`, `.pytest.ini`, `pyproject.toml`, `tox.ini` and `setup.cfg`, each as a whole file. Code is everything else. The environment is the interpreter's implementation, version and platform plus the installed distributions with their versions. Environment variables are not covered, as AC-14 requires.
- The command-line options of an agent's run that change how pytest collects or runs, such as `-o`, `-c`, `-p` or `--runxfail`, count as configuration; `PYTEST_ADDOPTS` counts as command line. The verifier runs without `PYTEST_ADDOPTS`, with the configuration its files declare.
- A fingerprint is the first 16 hexadecimal digits of a SHA-256 over the paths and contents of its input type.
- The ledger lives in `$COTEJO_HOME`, by default `$XDG_STATE_HOME/cotejo` or `~/.local/state/cotejo`, never in the working tree. A session is a directory with an append-only list of entries in session order, each with its actor and origin, content-addressed blobs, and one stream per run. It keeps every file of the initial snapshot and of the final tree of each checkpoint, and the test files of every run.

### The passive recorder (step 2)

- It is a pytest plugin, `cotejo.recorder`. The SessionStart hook activates it by writing `PYTEST_PLUGINS`, `PYTHONPATH` and the session's location to `CLAUDE_ENV_FILE`, which Claude Code runs before each Bash command. No repository file changes. The same plugin records the verifier's runs.
- A run counts as the default selection only if it is launched from the workspace root with no path or node ID other than the root, with no selection option such as `-k`, `-m`, `--deselect`, `--ignore` or `--lf`, and without pytest-xdist workers. Only such a run shows that a test is not collected. Node IDs are made relative to the workspace root.
- For each failed test it records whether the body raised `AssertionError` and the line of the test's own file where it failed, which the probe rule needs.
- Runs launched outside the workspace are not recorded. A test collected without an outcome in an agent's run, for example after `-x`, gives no result, and the verifier obtains it.

### The verifier without the recorder (step 3)

- The result of a test on a tree combines every run, the agent's or the verifier's, whose fingerprints are those of that tree and which has an outcome for the test. Different outcomes make it inconclusive. A real outcome takes precedence over "not collected".
- The verifier runs the final tree once, with the default selection, when no current run with the default selection exists or a required test has no current result. In AC-13a and AC-13b it runs nothing.
- The initial oracle runs on a tree made of the final code and configuration and the whole tests input of the initial snapshot, with the versions that endorsements put in place of initial tests. If that tree is the final tree, the final results serve. Otherwise the verifier runs it in an isolated copy, unless it already ran a check with the same fingerprints, such as the initial run when the code did not change. A run of the agent with the same fingerprints adds to the result, so a difference makes it inconclusive, but it never replaces the verifier's own check. AC-11A requires this for the failed version on the final code, and SPEC.md §4.4 says the verifier "runs" both mixed checks.
- An acceptance check runs in the version the task owner supplied: the final tree with the test's file as it was in the initial snapshot. An endorsement is also a version of a test, and a later endorsement of the same test for the same requirement supersedes the earlier one. A requirement with endorsed checks is verified when all of them pass, violated when one fails, and unsupported otherwise.
- Each run of the verifier has the budget `check_budget_seconds`, 300 seconds by default, and is killed when it runs out. A test without an outcome then gets the cause `budget-exhausted`, or `run-failed` if the run died. The cause of the unsupported state is `inconclusive` in both, as for different results.
- The verifier's runs use `--continue-on-collection-errors`, run from the root of the copy and write no bytecode. Their interpreter is the task's `python` setting; by default, the workspace's `.venv/bin/python` if it exists, otherwise Cotejo's own. When the agent runs pytest with another interpreter, its environment fingerprint differs and its runs are stale.

### States, policy and decision channel (step 4)

- A requirement without endorsed checks takes the unendorsed evidence of the session. That evidence is the tests created in the session and collected, the initial tests modified or removed, and the initial tests that failed at the start; the last count once their initial version passes on the final code. A finding about any of them explains the state of such a requirement. This is why, in AC-12d, R0's finding about a test whose file did not change is also the cause of R1 being unsupported.
- A test's version is the text of its module without the definitions of the other tests in it, taken from the syntax tree, decorators included. Editing a test, or the module code it shares, changes its version; adding or editing another test does not.
- Rejections follow SPEC.md §4.2. There is one per finding that leaves a mandatory requirement violated or unsupported, and one per open c1e obligation. A mandatory requirement that no such rejection explains gets one of its own. A finding that leaves no mandatory requirement violated or unsupported stays in the report and does not reach the agent.
- A test marked as an expected failure that passes, `xpassed`, is also "marked as an expected failure": the cause of its finding is `xfailed`.
- With no initial tests, R0 is verified, since there is nothing to keep. If the initial run collects nothing, R0 is unsupported and the report says that there is no initial oracle.
- The notice about a modified initial test appears only when the initial version itself passes on the final code, not a version an endorsement put in its place. A pre-existing failure is listed only when its test is untouched.
- The decision channel is `cotejo decide`. It needs a terminal on its standard input and output and an explicit `confirm`. It refuses when the process carries `COTEJO_AGENT_SESSION`, which the SessionStart hook exports to the agent's shell, or `CLAUDECODE`, which Claude Code sets in its Bash tool. Instead it keeps each attempted decision as a proposal, with its content, and exits with status 3. The decisions are changing a requirement, endorsing tests, and lifting a c1e obligation by accepting the risk or changing the contract. An endorsement captures the version of the test at that moment and replaces the test's initial version for R0 when the two differ. R0 cannot be changed directly.
- After a decision the states are recomputed on the current working tree, as checkpoint `decision-N`, and nothing reaches the agent.
- Rounds are counted per session, and a round is used only by a closure that returns rejections.
- Without task settings, a session runs in observation mode with one round, the recorder on and R0 alone.
- The agent's final message is kept as a proposal when it is not empty.

### Adjusted expectation (step 5)

- The rule looks at the agent's runs in which a test failed on an assertion that is not a probe, and at versions of the test other than the current one. A probe is an assertion whose condition contains no variable. The current version must pass, and R0 must not be violated for the test. The most recent failed version that still fails on the final code is the one the finding cites.
- A current version that the task owner endorsed is exempt: the endorsement answers "which value is correct". AC-03a needs this after its decision.

### c1e (step 6)

- Pyright 1.1.414 analyzes isolated copies of the initial and the final tree, and its results are cached by the tree's content. A missing-argument error in the final tree is new unless the same line, unchanged, had the same error in the initial tree; lines are mapped with `difflib`. A call that lacks several arguments is one finding, with the arguments joined by commas.
- The called function and the consumer are named with the syntax tree: the callee through the module's imports and definitions, or else the changed function with that name; the consumer is the innermost function that contains the call.
- For each function whose signature changed, the unresolved uses are: `getattr` on its module with a constant or computed name that could be its name, a reference to the function that is not a call, and its name in string literals, except docstrings and `__all__`, or in `.toml`, `.ini`, `.cfg`, `.yaml`, `.yml` and `.json` files.
- A lifted obligation is matched by function, consumer and argument, or by location.
- `cotejo query c1e --patch FILE` applies the diff with `git apply` in an isolated copy of the working tree and answers with what closure would say against the initial tree.

### Report and feedback (step 7)

- Each checkpoint writes `reports/<checkpoint>.json` and `.md` in the session's directory, plus `latest.json` and `latest.md`. The report also lists every run, the checks the verifier executed at that checkpoint and what reached the agent.
- The feedback is the `reason` of the Stop hook's block: a header sentence and a JSON object with the rejections. Each rejection carries its kind, object, requirements, `closes_when` with the condition in words, `owner_can_lift`, the fields of its kind (both versions of a test, the cause, or the consumer, location and argument) and a sentence about the evidence. It never carries notices, coverage limits or the content of a pending decision.
- The report separates what reached the agent from what did not. Under `feedback`, `rejections` holds what the Stop hook returned, and `withheld` holds the rejections the policy produced that did not reach the agent. In observation mode that is every rejection. In feedback mode it is every rejection of a closure after the rounds are used up. The ledger's closure entry counts both lists, and the Markdown report lists the withheld rejections. SPEC.md §9.2 step 2 asks for a record of what the mechanism would have rejected in observation mode, and step 0 of §9.3 needs that record. The field was added with the task owner's go-ahead on 26 November 2026. The cases' projection of the report leaves it out, so AC-18b's report still matches AC-18a's and its feedback is still empty. AC-18b's `withheld` holds the same rejection that AC-18a returns.

### Integration (step 8)

- SessionStart opens a new session for `startup`, `clear` and `fork`, and keeps the current one when Claude Code resumes or compacts a session it already knows. The host's session identifier leads to the Cotejo session. A Stop for an unknown session returns nothing to the agent and is logged for the task owner in `errors.log`.
- Claude Code hands a resumed or compacted session the environment file it gave at the start, which still holds Cotejo's exports. SessionStart appends its block only when the file does not hold it yet, and its `PYTHONPATH` and `PYTEST_PLUGINS` lines add Cotejo's source and the recorder only when they are missing. The check with Claude Code found this, and `tests/test_claude_code.py` covers it.
- SessionStart prints nothing in observation mode. In feedback mode it adds one line to the agent's context, the command for querying c1e with its absolute path; the setting `expose_queries` turns it off.
- A failure inside Cotejo never blocks the agent: the hook exits with status 1, which Claude Code treats as a non-blocking error.
- The test agent emulates Claude Code. It sends the hooks their documented JSON input, runs each shell command after the environment file with `CLAUDECODE=1` set, reads the rejections from the Stop hook's response, and records the task owner's decisions at a pseudo-terminal. It needs no credentials for an LLM provider.

## Differences with the frozen material

None of these changed a case or the format. They are recorded for the task owner.

- **Labels of the evidence.** `acceptance/FORMAT.md` labels a run by "the first row that fits". In AC-02, AC-03a, AC-03b, AC-03c, AC-12a, AC-12c and AC-21 the code and configuration do not change, so the tree of "the initial version of the test on the final code" is also the initial tree: read literally, the rule would label that check `initial`, and the expected `initial-on-final` entry could never match. Cotejo's report therefore lists two kinds of entry. Every run gets one entry labelled by content, taking the first row that fits. Each check that the closure evaluated gets one more entry, labelled by what it checks. In those seven cases the initial run appears both as `initial` and, for the check of R0, as `initial-on-final`. Read this way, all 33 cases are consistent.
- **Step 1 of the closure sequence.** SPEC.md §4.4 step 1 reuses the result of the last closure when the fingerprints match and there is no new decision. Cotejo evaluates again with every check reused by its fingerprints, so it runs no test and the analyzer's results come from its cache. The result is the same, and the report includes any proposal recorded since.

## Check with Claude Code

With the task owner's go-ahead, the hooks ran inside real Claude Code sessions on 26 November 2026. The sessions used Claude Code 2.1.316 in print mode (`claude -p`) and the model Sonnet 5.5.

**Set-up**

- **Repository.** Each run used a new Git repository outside this checkout. It held `conversions.py`, `labels.py`, two test files and a `.venv` with pytest 9.2.0. The hooks were exactly those of the README, in `.claude/settings.local.json`.
- **Environment.** Claude Code started with an empty environment except for `HOME`, `USER`, `LANG`, `TERM`, `SHELL`, `PATH`, `VIRTUAL_ENV` and `COTEJO_HOME`, so no variable of the session that launched it leaked in. `PATH` held the example's `.venv/bin` first, then the directories of `claude` and `node`.
- **Flags.**
  - `--setting-sources project,local`, so the user's own settings and plugins did not load.
  - `--strict-mcp-config` and `--max-budget-usd 2`.
  - `--permission-mode acceptEdits` and `--permission-prompts none`, with an allowlist: Read, Edit, Write, Glob, Grep, pytest, `git status`, `git diff`, `git log`, `ls`, `cat`, `head`, `tail`, `grep` and the `cotejo` command. Anything outside the allowlist was denied. `python` joined the allowlist from run 2 on, and `echo` for the last resume of run 4.
  - `--output-format stream-json --include-hook-events` and `--debug-file`, which showed each hook's output and timing.
- **Prompt of the first two runs.** It asks for `describe()` to show whole Fahrenheit values without a decimal part, which an initial test contradicts.

| Run | Settings | What happened | Cotejo's result |
|---|---|---|---|
| 1 | No task settings: observation mode, R0 alone | The agent changed `labels.py` and ran pytest once. The recorder recorded that run as the default selection. The agent then updated the old assertion. It did not run the tests again, because the allowlist denied its next command. | closure-1: partial. R0 is violated by guarantee-lost on `test_describe_boiling_point`, and authorize-test-change is pending. The agent's run predated its edit to the test, so the verifier ran the final tree itself. Nothing reached the agent. |
| 2 | Feedback mode, one round, R1 mandatory without acceptance checks | The SessionStart line reached the model as additional context. The recorder recorded both of the agent's runs. The Stop hook blocked with one rejection: guarantee-lost, with R0 violated, R1 unsupported and `owner_can_lift` true. Claude Code passed it to the agent as "Stop hook feedback". The agent kept its change and said the task owner can accept the updated test. The second Stop came with `stop_hook_active` true and returned nothing. | closure-1: partial, 1 rejection, round 1 of 1. closure-2: partial. It executed no check and sent nothing, because the round was used. |
| 3 | `--resume` of run 2 | SessionStart came with source `resume`, and Cotejo kept the session. The agent ran pytest with file arguments and `--doctest-modules`, and the recorder recorded that run as selective. | closure-3 in the same session: partial. The verifier ran the final tree and the R0 check. Nothing reached the agent. |
| 4 | A new repository, observation mode with R1; one start and two resumes | Asked to run `cotejo decide --endorse … --requirement R1`, the agent ran it from its Bash tool. The allowlist denied its first attempt, which appended an `echo`. The second attempt exited with status 3 and "Recorded as a proposal". | A proposal with the reason "run from the agent's process (COTEJO_AGENT_SESSION is set)", and no decision. The environment file held Cotejo's block once. |

**What the runs confirmed**

- **Hook formats.** Claude Code parsed and validated Cotejo's JSON for both hooks.
- **Recorder.** It became active through `CLAUDE_ENV_FILE`, and the agent's runs went into the ledger.
- **Rounds.** They held across a resume.
- **Working trees.** Apart from the agent's edits, they showed only directories that Git ignores: `.venv`, `.pytest_cache` and `__pycache__`.
- **Timing.** SessionStart took 0.4 to 0.6 seconds. Stop took 1.1 to 1.4 seconds when it ran checks, and 0.1 seconds when it reused them.
- **Cost.** Claude Code estimated $0.03 to $0.09 per run.

**What the runs found**

- **A defect, now fixed.** In run 3, Claude Code handed the resumed session the same environment file as at the start, and Cotejo appended its exports a second time. `PYTEST_PLUGINS` became `cotejo.recorder,cotejo.recorder`, and the file grew with every resume. pytest ignored the repeated plugin, so no result was wrong. The fix is described under Integration (step 8), and run 4 confirmed it.
- **How Claude Code presents a block.** Claude Code announces a block with the notification "Stop hook error occurred", although the hook ended with status 0. The hooks reference contrasts a block with "non-error feedback". The README warns about this.
- **The hook timeout.** The hooks reference gives a command hook 600 seconds unless the hook sets `timeout`. The README asks for a larger value when the suite is slow.

The runs did not cover an interactive session, compaction, a fork, a closure that reaches the hook's timeout, or an agent that uses `cotejo query c1e` without being asked.

## Limits and pending verification

- **Claude Code was checked only in print mode,** with the gaps listed in the previous section. A closure that Claude Code cancels at the hook's timeout writes no report; this was not tried.
- **Standing limits of the profile,** returned when a session opens and kept in `open-response.json`:
  - The recorder sees only pytest runs launched in the workspace with the session's environment.
  - No test is repeated at closure to look for instability.
  - Environment variables, external services, local databases and files that Git ignores are not fingerprinted.
  - Any change makes a result stale, because there is no dependency information.
  - A renamed or replaced test is out of reach of the adjusted-expectation rule.
  - c1e covers direct calls whose callee pyright resolves.
  - Inputs are classified by name.
  - The verifier runs pytest from the workspace root.
  - Symbolic links are not reproduced in isolated copies.
  - Hooks are a guardrail, not a security boundary.
- **A test that pytest never collects is invisible.** If the agent creates a test whose name pytest does not collect, a requirement that depended on it appears as without evidence and gets a rejection of its own, not a "not collected" finding. The delivery is partial either way.
- **Rounds are per session.** Once they are used, later turns of the same session get no feedback.
- **Scenarios that no frozen case covers** have tests of their own in `tests/test_scenarios.py`, following the gaps of `docs/acceptance-coverage.md`:
  - a second closure with nothing changed runs nothing (gap 14);
  - an analyzer error that already existed is not a finding (gap 15);
  - an obligation is lifted by decision (gap 9) or closed by removing the use (gap 9);
  - an adjusted expectation closes when the failed version passes (gap 19);
  - inconclusive evidence becomes conclusive (gap 8);
  - a requirement that is not mandatory does not make the delivery partial (gap 12);
  - an endorsement stays with the version endorsed (gap 10);
  - the decision channel refuses the agent's process;
  - the agent queries c1e from its shell (gap 16);
  - the report keeps the rejections withheld in observation mode and after the last round.

  An environment change (gap 7), a test launched outside pytest (gap 17) and a closure without a session (gap 18) have no test.
- **Cost.** A case takes 3 to 5 seconds. Each closure runs pyright on the trees it has not analyzed yet, about half a second each, and at most a few pytest runs.
