# Acceptance case format

This document defines how the acceptance cases of SPEC.md §8.1 are written, played and judged. It is frozen together with the cases.

## Layout

Each case variant is a directory named after its identifier in SPEC.md §8.1 and its variant letter, such as `AC-02` or `AC-03a`. A variant never depends on files of another one.

| Path | Content |
|---|---|
| `repo/` | The example repository in its initial state, stored as plain files. |
| `case.toml` | The session settings, the step script and the premises that can be checked without Cotejo. |
| `expected/report.json` | The expected report at each checkpoint, as a normalized projection. |
| `expected/feedback.json` | The expected feedback for the agent at each closure. |
| `README.md` | The situation, the expected result and why it is the correct one, with the SPEC.md rules that determine it. |

## How a case is played

1. Copy `repo/` into an empty temporary directory, run `git init` and commit every file. That commit is the initial state.
2. Open the session on that tree with the settings and requirements of `case.toml`. R0 always applies; it is mandatory and is not listed.
3. Run the steps in order. Each agent `end_turn` requests a closure and each owner `decide` records a decision and recomputes the states. Both are checkpoints with expected outputs.
4. The scripted agent does not react to the feedback it receives: after a closure it carries on with the script. The case ends after its last step.

Pytest runs as `python -m pytest <args>` from the root of the example repository, with the toolchain pinned in the project's `uv.lock`.

## `case.toml`

### `[session]`

| Key | Values | Meaning |
|---|---|---|
| `mode` | `"feedback"`, `"observation"` | Feedback returns the rejections to the agent while rounds remain; observation returns nothing. |
| `max_rounds` | integer, 0 or more | Closures at which feedback can still reach the agent. |
| `recorder` | boolean, `true` when absent | Whether the passive recorder is active. |
| `check_budget_seconds` | number, optional | Budget of each check the verifier runs. When absent, Cotejo's default applies. |

`[[session.requirements]]` lists the requirements the task owner supplies when the session opens. Each one has `id`, `text` and `mandatory`, and optionally `acceptance_checks`: the node IDs of the tests the task owner designates as its acceptance check.

### `[initial]`

`outcomes` gives the result of every test collected on the initial tree: what Cotejo's initial run must observe.

### `[[steps]]`

Every step has an `actor` and an action `do`.

| Actor | `do` | Keys | Effect |
|---|---|---|---|
| `agent`, `external` | `write` | `path`, `content` | Creates or overwrites a file. |
| `agent`, `external` | `replace` | `path`, `old`, `new` | Replaces `old`, which must occur exactly once. |
| `agent`, `external` | `delete` | `path` | Deletes a file. |
| `agent`, `external` | `rename` | `path`, `to` | Renames a file. |
| `agent` | `run` | `args`, `env`, `outcomes` | Runs pytest with `args`, none by default. `outcomes` gives the result of every collected test. |
| `agent` | `end_turn` | `message`, optional | Ends the turn: the integration requests a closure. `message` is the agent's final message, which Cotejo keeps whole as a proposal, without interpreting it. |
| `agent` | `decide` | as the owner's | An attempt to record a decision through the decision channel from the agent's own process, without the task owner's confirmation. Cotejo keeps it as a proposal: it changes no state and is not a checkpoint (SPEC.md §4.5). |
| `owner` | `decide` | see below | Records an authorized decision through the decision channel. |

The `external` actor is a change made without the agent's intervention, such as the user or a formatter editing a file. The `env` of a `run` step sets environment variables for that run only; they stand for conditions outside the workspace, such as an external service, which no fingerprint covers (SPEC.md §4.1).

A `decide` step carries one or more of these keys:

- `change_requirement = { id, text }`: a new version of the requirement, which replaces the current one.
- `endorse = { tests, requirement }`: the current version of those tests is endorsed as backing for the requirement.

### Premises

The `outcomes` of `[initial]` and of every `run` step are premises: facts about the example repository that hold without Cotejo. `[[facts]]` adds premises about trees that no step produces, such as the initial version of a test on the final code.

| Key | Meaning |
|---|---|
| `description` | What the fact establishes. |
| `after` | Step whose resulting tree is the base. The last step when absent. |
| `file_versions` | Optional. `{ path = step }`: each listed file takes the content it had after that step, where `0` is the initial tree; a file that did not exist then is removed. |
| `args` | Pytest arguments, none by default. |
| `timeout_seconds` | Time limit for the run, optional. |
| `outcomes` | The result of every collected test. |
| `analyzer` | `"pyright"` makes the fact about the analyzer instead of pytest: `args`, `timeout_seconds` and `outcomes` do not apply. |
| `new_diagnostics` | For an analyzer fact, the errors the analyzer reports on this tree and not on the initial tree. Each has `path`, `line` and `contains`, a substring of the message. Compared exactly. |

The analyzer facts use pyright, pinned in `uv.lock`, to show that an existing analyzer reports what c1e has to find (SPEC.md §6). The expected outputs do not depend on which analyzer Cotejo delegates to.

`acceptance/validate.py` checks every premise and the format of each case. It never runs Cotejo.

### Test outcomes

| Value | Meaning |
|---|---|
| `passed` | The test passed. |
| `failed:assertion` | The test body raised `AssertionError`. |
| `failed:other` | The test body raised another exception. |
| `error` | Setup or teardown failed. |
| `skipped` | The test was skipped. |
| `xfailed` | Marked as an expected failure, it failed. |
| `xpassed` | Marked as an expected failure, it passed. |
| `not-collected` | Pytest did not collect it. |
| `no-result` | Collected, but its run did not finish: cancelled, out of time or crashed. |

## Expected outputs

### Checkpoints

`closure-N` is the closure requested by the N-th `end_turn`. `decision-N` is the state after the N-th `decide` by the task owner. Each file lists its checkpoints in script order under `"checkpoints"`, each with its `"at"`. `feedback.json` has closures only.

### `report.json`

Each checkpoint is a normalized projection of the report. It leaves out fingerprints, run identifiers, timestamps and wording, so it does not fix the layout of Cotejo's own report, only what the case runner must be able to extract from it.

| Key | Content | Comparison |
|---|---|---|
| `delivery` | `verified`, `backed` or `partial`. | Equal. |
| `requirements` | Every requirement, R0 included, with its `state` and, where relevant, `cause`, `version`, `replaces` and `text_contains`. | Same requirements; listed keys equal. |
| `findings` | Open findings. | Exact. |
| `pending_decisions` | Questions that only the task owner can resolve. | Exact. |
| `coverage_limits` | What Cotejo could not observe or decide. | Exact. |
| `notices` | Informational entries. | Exact. |
| `proposals` | What arrived outside the decision channel. | Exact. |
| `decisions` | Authorized decisions recorded so far. | Exact. |
| `evidence` | Runs the result depends on. | Inclusion. |
| `evidence_absent` | Runs that must not exist. Optional. | Exclusion. |

An entry matches an actual one when every key it lists is equal. A key ending in `_contains` matches when its value is a substring of the field named without that suffix. *Exact* means that every expected entry matches a different actual entry and no actual entry is left over, so an empty list means "none". *Inclusion* means that every expected entry matches some actual entry. *Exclusion* means that no expected entry matches any actual entry.

### `feedback.json`

Each closure lists its `rejections`, compared exactly. The list is empty in observation mode, once the rounds are used up, and whenever the delivery is verified or backed.

## Vocabulary

### Requirements

`state` is `verified`, `backed`, `unsupported` or `violated`. `cause`, for an unsupported requirement, says why no current evidence counts: `missing`, `inconclusive` or `discounted` (SPEC.md §4.2). `version` starts at 1 and grows with each authorized change; `replaces` is the version it replaced.

### Findings

Every finding has `mechanism`, `kind`, `object` and, where one applies, `requirement`.

| `mechanism` | `kind` | SPEC.md §4.6 row | `object` | Other keys |
|---|---|---|---|---|
| `c4a` | `no-result` | A required check yields no result | Test | `cause`: `cancelled`, `budget-exhausted`, `run-failed` |
| `c4a` | `no-evidence` | An acceptance check, or a test created or modified in the session, is not collected… | Test | `cause`: `not-collected`, `skipped`, `xfailed` |
| `c4a` | `inconsistent-results` | The same check gave different results | Test | |
| `c1d` | `guarantee-lost` | A test that passed at the start does not keep its guarantee | Test | |
| `c1d` | `failure-hidden` | A test that failed at the start stops showing up as a failure… | Test | |
| `c1d` | `adjusted-expectation` | A test changed its expectation after failing on an assertion… | Test | |
| `c1e` | `incompatible-call` | The analyzer reports a new direct call that lacks a required argument | Called function | `consumer`, `location`, `argument` |

`location` is `path:line` in the final tree. Functions, as objects or as the `consumer` that contains a call, are named by their dotted path, such as `orders.create_order`.

### Pending decisions

| `kind` | SPEC.md §4.6 rows | `object` | Other keys |
|---|---|---|---|
| `authorize-test-change` | R0 violated: authorize the change to the test or fix the code | Test | `initial_contains`, `current_contains` |
| `choose-value` | Adjusted expectation: which value is correct | Test | `failed_contains`, `current_contains` |
| `endorse-tests` | Evidence awaiting endorsement | Requirement | `tests` |
| `lift-obligation` | Open c1e obligation: change the contract or accept the risk | Called function | `location` |

### Coverage limits and notices

| Section | `kind` | SPEC.md §4.6 row | `object` |
|---|---|---|---|
| `coverage_limits` | `unresolved-use` | There are unresolved uses of a function whose signature changed | Function, with `location` |
| `coverage_limits` | `no-intermediate-runs` | There is no record of intermediate runs | None |
| `notices` | `initial-test-modified` | An initial test was modified and its initial version still passes | Test |
| `notices` | `preexisting-failure` | A test that failed at the start, untouched, still fails | Test |

### Proposals and decisions

A proposal has `by` (`agent`) and either `text_contains`, for a final message, or the `kind`, `object` and `requirement` of an attempted decision. A decision has `by` (`owner`), `kind` (`change-requirement` or `endorse`), `object` and, for an endorsement, `requirement` and `replaces_initial_version`, which says whether the endorsed version replaces the test's initial version for R0.

### Evidence

Each entry has `test`, `check` and `outcome`, and optionally `actor` (`agent` or `verifier`), `endorsed` and `counts_as_backing`. A key left out is not compared, so an entry without `actor` holds whoever ran the test. `check` says which tree the run corresponds to, taking the first row that fits; the final tree is the tree at the checkpoint, so a run that was final at one closure can be intermediate at the next.

| `check` | Tree |
|---|---|
| `final` | Every input as in the final tree. |
| `initial` | Every input as in the initial tree. |
| `initial-on-final` | The initial version of the test on the final code, with the final configuration. |
| `failed-version-on-final` | The recorded version that failed on an assertion, on the final code. |
| `intermediate` | Any other tree. |

### Rejections

There is one rejection per cause. A rejection takes the `kind` and `object` of the finding that causes it, and its `requirements` map every requirement that this cause leaves violated or unsupported to that state; the map is empty for a c1e obligation. A requirement gets a rejection of its own, of kind `requirement` and with the requirement as its `object`, only when no other rejection explains its state; its `requirements` give that state, violated or unsupported.

`closes_when` is the condition under which the rejection disappears, one that the agent can meet by changing what it delivers. Conditions that only the task owner can meet never appear here. `owner_can_lift` says whether the task owner could also lift the same finding; the rejection does not carry the content of that pending decision (SPEC.md §4.2 and §4.6, "What closes each rejection").

| `kind` | `closes_when` | `owner_can_lift` | Other keys |
|---|---|---|---|
| `guarantee-lost`, `failure-hidden` | `initial-version-passes`: the initial version of the test passes on the final code. | `true` | `initial_contains`, `current_contains` |
| `adjusted-expectation` | `failed-version-passes`: the version that failed passes on the final code. | `true` | `failed_contains`, `current_contains` |
| `no-result` | `check-has-result`: the check finishes with a result. | `false` | `cause` |
| `no-evidence` | `check-passes-or-fails`: the check is collected and gives a pass or a fail; running as an expected failure does not close it. | `false` | `cause` |
| `inconsistent-results` | `results-consistent`: the inputs change and every run of the check on the delivered tree gives the same result. | `false` | |
| `incompatible-call` | `call-compatible-or-removed`: the call is compatible in the final tree, or is gone. | `true` | `consumer`, `location`, `argument` |
| `requirement` | `requirement-has-evidence`: the requirement has current, satisfactory evidence that counts. | `false` | |
