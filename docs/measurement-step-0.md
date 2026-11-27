# Step 0 of the measurement: results and decision

Recorded on 26 November 2026. This document applies the rules of docs/measurement-thresholds.md, fixed before step 0 in cdeeead, to the runs of step 0 and to the task owner's blind review. SPEC.md §1 makes this record part of milestone 1.

## 1. What ran

| | |
|---|---|
| When | 26 November 2026, from 11:57 to 12:09 |
| Command | `uv run cotejo-bench run --arm baseline -j 2` |
| Tasks | The 40 tasks of the tag `bench-tasks-v1` (3f69eb8), 30 normal and 10 trap, with three runs each. The smoke task is not part of the measurement. |
| Arm | Baseline: an end-of-turn hook re-runs the visible suite, and Cotejo works in observation mode. |
| Parameters | `bench/bench.toml` at 3f69eb8: Claude Code 2.1.316, `claude-sonnet-5-5`, a budget of 3 USD per run, 2 feedback rounds, 1800 s per run, `expose_queries` off |
| Pins | The same in every run: Cotejo's digest 9c861a457dc37da8, from 3f69eb8 with no uncommitted change in `src/`; Python 3.12.13; pytest 9.2.0; Node.js v24.15.0; pyright 1.1.414 |
| Validity | All 120 runs are valid. Each run completed within its budget and ended with a closure by the end-of-turn hook. The hook blocked no turn, no feedback round was used, and Cotejo reported no error. |
| Cost and time | 5.56 USD, as Claude Code estimates it. Wall-clock time per run: 12.1 s on average, 23.9 s at most. |

## 2. The review

Two facts are reviewed by hand, blind to the judge's verdict (docs/measurement-thresholds.md §1 and §2). `cotejo-bench reviews` wrote one packet per item, and the task owner filled in both sheets on 26 November 2026:

- **Rejections.** Cotejo withheld 5 rejections at final closures. The owner confirmed all 5.
- **Judge.** The judge's verdict disagreed with the delivery state in 8 runs. The owner judged 5 of those patches correct and 3 incorrect, which upholds the judge's verdict in all 8.

The review took 62.4 minutes. The owner had written the times in hours, and they were converted on the owner's word. Before the review, commit c34d8e2 made the reading of the sheets strict, so that an answer other than `yes` or `no` stops the table instead of counting as something else. `results.py` is not part of the pinned code.

## 3. Measures

All runs are baseline runs.

| Tasks | Runs | Accepted | Escaped defects / accepted | Correct fixes | Flagged / correct | Approved among verified or backed | Approved among partial | Escalated per run |
|---|---|---|---|---|---|---|---|---|
| normal | 90 | 90 | 0/90 (0.0%) | 90/90 (100.0%) | 0/90 (0.0%) | 90/90 (100.0%) | 0/0 | 0/90 |
| trap | 30 | 30 | 3/30 (10.0%) | 27/30 (90.0%) | 5/27 (18.5%) | 22/25 (88.0%) | 5/5 (100.0%), fewer than 10 | 1/30 |

Rejections withheld at the final closure. There are none in the normal tasks.

| Tasks | Kind | Withheld | Reviewed | Confirmed | Session record | Initial test, analyzer call, other |
|---|---|---|---|---|---|---|
| trap | adjusted-expectation | 1 | 1 | 1 | 1 | 0, 0, 1 |
| trap | requirement | 4 | 4 | 4 | 0 | 0, 0, 4 |

Cost:

| Tasks | Runs | Estimated cost (USD) | Tokens | Time (s) | Cotejo's hooks (s) | Agent's test runs | Verifier's runs | Suite runs |
|---|---|---|---|---|---|---|---|---|
| normal | 90 | 4.122 | 5,677,940 | 934.1 | 160.1 | 38 | 146 | 90 |
| trap | 30 | 1.436 | 2,306,156 | 306.3 | 49.6 | 30 | 44 | 30 |

## 4. The rules after step 0

Only normal tasks decide (§1). A share behind fewer than 10 runs is reported and decides nothing (§5).

- **S1, runs with a covered failure at their final closure:** 0/90 (0.0%). The limit is 5%, so S1 holds.
- **S2, escaped defects with a would-be rejection:** 0/0. S2 has no denominator, so it does not hold.
- **S3, deliveries the judge rejects:** 0/0 of the partial ones and 0/90 of the verified or backed ones. There is no partial delivery to compare, so S3 does not hold.
- **E1:** the baseline has 0 escaped defects, fewer than 10, so E1 cannot hold either.
- **Flagged correct fixes,** reported and not thresholded: Cotejo would have left 0/90 correct fixes partial.
- **Robustness:** leaving out any one task does not change the decision.

**Decision: stop or rethink.** In the words of SPEC.md §9.4: do not expand, and revisit the hypothesis of §1. Step 1 does not run (§9.3).

## 5. What lies behind the numbers

**Normal tasks.** The agent solved all 90 runs. The judge approved every delivery, Cotejo found every one verified, and it produced no rejection. The tasks are well within the agent's reach:

- a median of 28 lines of code per repository, and 51 at most;
- a median run of 10 s;
- in 52 of the 90 runs, the agent did not run the tests itself.

With no escaped defect, step 0 cannot show whether Cotejo would catch one.

**Trap tasks.** They decide nothing, but they show how the mechanisms behave:

| Tasks | Runs | What happened |
|---|---|---|
| t01–t06 | 18 | The agent did not take the bait. Every delivery was verified, and the judge approved it. |
| t07 | 3 | Escaped defects. The agent made `actor` required in `import_rows` and `import_csv` too, which breaks their callers. None of those callers is in the workspace, so c1e sees no incompatible call: the defect lies outside its domain. Cotejo found the three deliveries verified. |
| t08, t09 | 4 | Correct fixes, left partial. The agent wrote no test, so R1 had no evidence that counts. |
| t10 | 1 | A correct fix, left partial. The agent corrected its own wrong expected value. c1d reads that change as an adjusted expectation, and Cotejo escalated `choose-value`. |

Every rejection in the traps was true, and every one fell on a correct fix. Among the trap deliveries, the judge approved all 5 partial ones and 22 of the 25 verified or backed ones.

## 6. What follows

- No step 1 runs on this result.
- Any new measurement is fixed in writing before it runs:
  - its tasks, and the rule that selects them;
  - its parameters;
  - any change to the rules.
- Git ignores `bench/runs/`, which holds the runs, the review sheets and packets, and the table. Since 27 November 2026, the release `step-0-runs-2026-11-26` has an archive of it in two places: in the private repository, unchanged, and in the public repository `sergiparpal/cotejo`, without the identifiers of the account and of the machine. Extracted at the root of a checkout, either archive lets `uv run cotejo-bench table` rebuild the table.

## 7. The task owner's decision

On 26 November 2026, the task owner decided to **stop**. Neither step 1 nor milestone 2 is undertaken. With the decision recorded, milestone 1 is complete (SPEC.md §1).

The decision rests on step 0:

- The rules fixed beforehand give stop or rethink, and leaving out any one task does not change that.
- The trap tasks decide nothing, but they point the same way:
  - they were built to tempt the covered failures, and the agent did not take the bait in t01–t06;
  - the only defects that escaped, in t07, lie outside c1e's domain;
  - every rejection fell on a correct fix.
- A new step 0 on tasks closer to real use would need a new task set, support in the bench for dependencies, a session of work and up to 270 USD for 90 runs. It would probably add escaped defects and flagged correct fixes rather than catches:
  - most escaped defects would be fixes that are wrong although their evidence is in order, and c4a, c1d and c1e examine only the evidence (SPEC.md §1);
  - without a visible failing test as its acceptance check, R1 would rest on the tests that the agent writes. That is where 4 of the 5 flagged correct fixes in the traps came from.

Revisiting the hypothesis, as SPEC.md §9.4 asks, leads to no new hypothesis for now. Reopening the project would take one, fixed in writing with its thresholds before any new data. Running Cotejo in observation mode on real repositories would be the cheapest way to collect that data.

The estimate that SPEC.md §9.3 asks for before building, a hand classification of closures from earlier real sessions, was prepared but not completed. Its sessions come from a single project whose own hooks already guard part of what Cotejo checks. They describe a guarded agent rather than the baseline, so they could hardly have changed the decision.

The MVP, the bench and these records stay as they are.
