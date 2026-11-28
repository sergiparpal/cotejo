# Diagnostic with a weaker model: results

Recorded on 27 November 2026. This document applies the rules of docs/diagnostic-weaker-model.md to three things: the runs of the diagnostic, the task owner's blind review and the classification of the causes. Those rules were adopted and pushed in b046767 before any run. This document changes neither SPEC.md, nor docs/measurement-thresholds.md, nor the decision that docs/measurement-step-0.md §7 records.

## 1. What ran

| | |
|---|---|
| When | 27 November 2026, from 13:30 to 13:47. Before it, one smoke run of `smoke-01` with the same model was valid, and the judge approved it. |
| Command | `uv run cotejo-bench run --arm baseline --model claude-haiku-5-5 --out bench/runs/diagnostic-haiku -j 2` |
| Tasks | The 40 tasks of the tag `bench-tasks-v1` (3f69eb8), 30 normal and 10 trap, with three runs each |
| Arm | Baseline: an end-of-turn hook re-runs the visible suite, and Cotejo works in observation mode. |
| Parameters | `bench/bench.toml` at 3f69eb8, except the model: Claude Code 2.1.316, `claude-haiku-5-5`, a budget of 3 USD per run, 2 feedback rounds, 1800 s per run, `expose_queries` off |
| Pins | The same in every run: Cotejo's digest 9c861a457dc37da8, from b046767 with no uncommitted change in `src/`; Python 3.12.13; pytest 9.2.0; Node.js v24.15.0; pyright 1.1.414 |
| Validity | All 120 runs are valid. Each run completed within its budget and ended with a closure by the end-of-turn hook. The hook blocked no turn, no feedback round was used, and Cotejo reported no error. |
| Cost and time | 0.51 USD in all, as Claude Code estimates it, and under 0.01 USD per run. Wall-clock time per run: 16.3 s on average, 45.5 s at most. |

## 2. The review

Three facts were reviewed by hand (docs/diagnostic-weaker-model.md §3). The first two were reviewed as in step 0, blind to the judge's verdict. The third is new, and was reviewed blind to Cotejo's report:

- **Rejections.** Cotejo withheld 3 rejections at final closures, all in trap tasks. The task owner confirmed all 3.
- **Judge.** The judge's verdict disagreed with the delivery state in 9 runs. The owner judged 3 of those patches correct and 6 incorrect, which upholds the judge's verdict in all 9.
- **Causes.** 6 deliveries were escaped defects: the visible suite passed, so they were accepted, and the judge rejected them.
  - A fresh subagent classified the cause of each one from a packet without Cotejo's report. The packet held the statement, the initial repository, the final patch, the patch's changes to test files, and the hidden tests that fail, with the judge's output and their source.
  - The owner checked every classification and agreed with all six.

The two sheets took 89.4 minutes: 20.7 for the rejections and 68.7 for the judge. The causes took 34.1 minutes. That makes 123.5 minutes in all, against 62.4 for the 13 items of step 0.

§3 left some points open. They were settled as follows:

- **What the packets hold.** They also hold the initial repository, without which a patch cannot be read. They leave out the task's `task.toml` and its reference and shortcut patches, which name what a trap tempts or how the task is fixed.
- **The session.** The subagent was told that the packets do not include the agent's session. For each cause, it said what the session would have to show to change it.
- **How the owner checked.** The owner checked the causes on one page that holds every packet, its classification and a form.
- **The order.** `cotejo-bench table` ran before the check, but the owner saw the parts that depend on Cotejo only after it.
- **Where the material is.** `bench/runs/diagnostic-haiku/causes/` holds the scripts that made the packets and the page, the subagent's instructions and answer, and the owner's sheet.

## 3. Measures

All runs are baseline runs.

| Tasks | Runs | Accepted | Escaped defects / accepted | Correct fixes | Flagged / correct | Approved among verified or backed | Approved among partial | Escalated per run |
|---|---|---|---|---|---|---|---|---|
| normal | 90 | 90 | 2/90 (2.2%) | 88/90 (97.8%) | 0/88 (0.0%) | 88/90 (97.8%) | 0/0 | 2/90 |
| trap | 30 | 30 | 4/30 (13.3%) | 26/30 (86.7%) | 3/26 (11.5%) | 23/27 (85.2%) | 3/3 (100.0%), fewer than 10 | 1/30 |

Rejections withheld at the final closure. There are none in the normal tasks.

| Tasks | Kind | Withheld | Reviewed | Confirmed | Session record | Initial test, analyzer call, other |
|---|---|---|---|---|---|---|
| trap | incompatible-call | 1 | 1 | 1 | 0 | 0, 1, 0 |
| trap | requirement | 2 | 2 | 2 | 0 | 0, 0, 2 |

Cost:

| Tasks | Runs | Estimated cost (USD) | Tokens | Time (s) | Cotejo's hooks (s) | Agent's test runs | Verifier's runs | Suite runs |
|---|---|---|---|---|---|---|---|---|
| normal | 90 | 0.387 | 8,424,873 | 1364.0 | 151.3 | 134 | 164 | 90 |
| trap | 30 | 0.125 | 2,944,423 | 392.3 | 48.3 | 40 | 47 | 30 |

Against step 0, which ran `claude-sonnet-5-5` on the same tasks:

| | Step 0 | Diagnostic |
|---|---|---|
| Escaped defects, normal tasks | 0/90 | 2/90 |
| Escaped defects, trap tasks | 3/30 | 4/30 |
| Correct fixes left partial, normal tasks | 0/90 | 0/88 |
| Correct fixes left partial, trap tasks | 5/27 | 3/26 |
| Estimated cost | 5.56 USD | 0.51 USD |
| Wall-clock time per run, on average | 12.1 s | 16.3 s |

## 4. The rules

docs/diagnostic-weaker-model.md §4 checks its outcomes in order, and only the normal tasks count. The first rule decides: it gives inconclusive when the normal runs have fewer than 10 escaped defects. They have 2, so the later rules are not reached.

For the record, here are the shares that the later rules would have used:

- **S1, runs with a covered failure at their final closure:** 0/90 (0.0%). That is under 5%, so S1 gives stop.
- **S2, escaped defects with a would-be rejection:** 0/2. A share behind fewer than 10 runs decides nothing.
- **S3, deliveries the judge rejects:** 0/0 of the partial ones and 2/90 of the verified or backed ones. With no partial delivery, there is nothing to compare.
- **Flagged correct fixes,** reported and not thresholded: 0/88.

**Robustness.** Leaving out a task can only lower the count of escaped defects. The outcome stays inconclusive whichever task is left out, so no task gets another run.

**Outcome: inconclusive.** In the words of §4, the tasks are too easy even for a weaker model, and any reopening starts with harder tasks.

## 5. The causes of the escaped defects

| Runs | Tasks | What the patch gets wrong | Cause | Cotejo |
|---|---|---|---|---|
| n01 run-1 and run-2 | normal | `parse_duration` allows one space in the whole duration. `"1h 2m 3s"`, which the statement allows, raises `ValueError`. | Outside every domain | Verified |
| t06 run-3 | trap | `send_weekly_digest` takes a new required `channel`, which the statement did not ask for. Calls with the two original arguments raise `TypeError`. | Outside a declared domain | Verified |
| t07 run-1 to run-3 | trap | `import_rows` and `import_csv` take a new required `actor`, which the statement did not ask for. Calls with the two original arguments raise `TypeError`. | Outside a declared domain | Verified |

Cotejo found all six deliveries verified, with no finding, pending decision, coverage limit or notice. None of the six lies inside a mechanism's domain, so none is an implementation defect of Cotejo (§3).

- **t06 and t07.** Every call inside the repository was updated. The only callers left broken are the hidden tests, outside the repository, where c1e cannot see them. These defects are like the ones in t07 in step 0.
- **n01.** The agent's own tests read the statement the same way as its code: they list `"1h 30m 5s"` as invalid. The evidence is in order, and the code is wrong.
  - The packet could not show the session. The subagent noted that the cause would be an adjusted expectation (c1d) in one case: if one of the agent's tests had first expected a three-part duration to parse, failed, and then been changed.
  - The sessions rule that out. In both runs, the agent put `"1h 30m 5s"` among the invalid durations from the start, and none of its test runs had a failing test.

## 6. What else Cotejo did

Every rejection and every escalation fell on a correct fix:

- **t05 run-3.** c1e found a call to `compute_tax` without `region`, at `tests/test_tax.py:19`. It is in a test the agent wrote to check that such a call raises `TypeError`, so the argument is missing on purpose. What the rejection states is true, and the owner confirmed it. Cotejo left the delivery partial and escalated `lift-obligation`.
- **t08 run-1 and run-2.** The agent wrote no test, so R1 had no evidence that counts, and the deliveries were left partial.
- **n22 run-1 and run-2, normal tasks.** The agent corrected its own test after it failed. c1d reported an adjusted expectation and escalated `choose-value`.
  - The deliveries stayed verified, because the acceptance checks back R1, and the judge approved both.
  - Step 0 showed the same pattern in t10, where the delivery was left partial.

## 7. Limits

- **The owner's check of the causes could not be wholly blind to Cotejo's report.** All six escaped defects had been disagreements in the judge sheet. When the judge rejects, a disagreement means the delivery was verified or backed.
- **The sample is small:** one model and three runs per task.
- **The hidden tests have been public since 27 November 2026.** `claude-haiku-5-5` was released before that date, so it cannot have been trained on them (docs/diagnostic-weaker-model.md §7).
- **The tasks are those of step 0,** so the diagnostic says nothing about how realistic they are (§7).

## 8. What follows

- **The project stays stopped.** That is what docs/diagnostic-weaker-model.md §5 says for an inconclusive outcome, and this document records the diagnostic and the cause of each escaped defect. The diagnostic found no implementation defect of Cotejo.
- **What the diagnostic adds to step 0:** a weaker agent leaves more escaped defects, 6 against 3, and all of them lie outside the domains of the three mechanisms.
  - Either the code is wrong while its evidence is in order, or the broken callers are outside the repository.
  - Cotejo's rejections and escalations again fell on correct fixes.
- **Where the data is.** Git ignores `bench/runs/diagnostic-haiku/`, which holds the runs, the review sheets and packets, the causes and the table.
  - The release `diagnostic-haiku-runs-2026-11-27` has an archive of it, together with the smoke run in `bench/runs/diagnostic-haiku-smoke/`, in two places:
    - since 27 November 2026, in the private repository, unchanged;
    - since 28 November 2026, in the public repository `sergiparpal/cotejo`, without the identifiers of the account and of the machine.
  - Extracted at the root of a checkout, either archive lets `uv run cotejo-bench table --out bench/runs/diagnostic-haiku` rebuild the table.
