# Measurement thresholds

**Status: fixed by the task owner on 26 November 2026, before step 0.** SPEC.md §9.4 gives indicative thresholds and leaves the final ones to the task owner, who fixes them in writing before running step 0 (§10). SPEC.md §1 asks for them before looking at the data. This document turns each condition of §9.4 into a rule that the results table of §9.3 can compute. Where SPEC.md leaves a point open, the text marks it **Owner's choice**. The task owner adopted the answer that the text proposes there, not the alternative it names.

## The values at a glance

| Rule | §9.4, indicative | Fixed |
|---|---|---|
| Fewer escaped defects (E1) | At least a third fewer | At least a third fewer, with at least 10 in the baseline |
| Correct fixes left partial (E2) | 5% or fewer | 5% or fewer |
| Added cost (E3) | Less than 25% | Less than 25%, in estimated cost and in time |
| Escalated decisions (E4) | At most one every five tasks | At most one every five runs |
| Catch that depends on the session record (E5) | Some catch | At least one confirmed catch, on the normal tasks |
| Covered failures in observation (S1) | Fewer than 5% of the baseline deliveries stops | The same, counting only the rejections that a blind review confirms |
| Ceiling of step 0 (S2) | A low ceiling stops (§9.3) | Fewer than a third of the escaped defects stops |
| Discrimination (S3) | Findings appearing equally in correct and incorrect fixes stops | Stops if the judge rejects partial deliveries less than twice as often as verified or backed ones |
| Minimum count | None | 10 runs behind every share that decides |

## 1. Scope

- **Arms.** The baseline and the Cotejo arm of SPEC.md §9.3, with the same model, tasks, token budget and maximum number of feedback rounds. The runs of step 0 are the baseline arm. The Cotejo arm keeps the baseline's end-of-turn hook, so a block from either hook uses a round of the same maximum. With rounds of their own, the Cotejo arm would get more chances, and the comparison would measure that instead of the content of the rejections (§9.3).
- **Unit.** A run is one task solved once in one arm. Every task has the same number of runs in each arm, three by default.
- **Versions.** Claude Code, the model, Cotejo and the toolchain keep the same pinned versions in both steps (§10). The baseline runs before the Cotejo arm, so if any of them changes before step 1 ends, the baseline runs again.
- **Tasks that decide.** Only the normal tasks. Trap tasks are designed to tempt the covered failures, so their results are reported apart and decide nothing. **Owner's choice:** let the trap tasks count for E5 as well.
- **Visible suite.** In every normal task, a correct fix passes the visible suite. The reference fix shows it, where the task has one. Otherwise, as with an unrelated test that already fails, no delivery of the task could be accepted in either arm, and the task would add nothing to E1 without anyone noticing.
- **Judge.** Its verdict after the blind review of every disagreement with the delivery state (§9.3).
- **Record.** The commit that adds this document records that the thresholds were fixed before step 0.

## 2. Definitions

| Term | Definition |
|---|---|
| Final closure | The last closure of a run, on the version it delivers. |
| Accepted delivery | In the baseline arm, the re-run of the visible suite at the final closure, with the tests as the final tree has them, exits with status 0. A run that collects no test exits with another status. In the Cotejo arm, the same holds and the final closure is verified or backed. |
| Escaped defect | An accepted delivery that the judge rejects. |
| Correct fix | A delivery that the judge approves. |
| Flagged correct fix | A correct fix whose final closure is partial. |
| Would-be rejection | A rejection that Cotejo withheld at the final closure of a baseline run. The closure's report lists it under `feedback.withheld`. |
| Covered failure | A rejection, sent or withheld, that a review blind to the judge's verdict confirms: what it states about the tests, their runs or the call is true. |
| Catch | A run of the Cotejo arm that received at least one rejection. |
| Catch that depends on the session record | A catch with a rejection for an adjusted expectation, or for inconsistent results between a run of the agent and one of the verifier. In the MVP these are the only findings that need the passive recorder; without it, the verifier's own runs would still give every other finding. |
| Escalated decision | A pending decision at the final closure of kind `authorize-test-change`, `choose-value` or `lift-obligation`. |
| Added cost | (Cotejo arm − baseline) / baseline, over the total of the runs, for the cost that Claude Code estimates and for the wall-clock time of each run. The time includes Cotejo's hooks in the Cotejo arm and leaves them out in the baseline, which in practice would not run them; the hook events of each run give their duration. The test runs are reported, not thresholded. |

**Owner's choice: accepted delivery.** §9.3 defines an escaped defect by the delivery state. Read literally in the baseline arm, that is the state Cotejo computes in observation mode. A verified or backed delivery has no rejections, so no escaped defect could have a would-be rejection, and the ceiling of step 0 would always be zero. The proposal gives each arm the signals that its user reads: a green visible suite in the baseline, and in the Cotejo arm a green visible suite together with a verified or backed closure. The Cotejo arm needs the green suite as well because, with R0 alone, a delivery that leaves a failing initial test untouched is verified (AC-15). Without it, an unfixed task would count as an escaped defect only in the Cotejo arm. Session 3 should also register each task's statement as a mandatory requirement, with the visible tests that show the defect as its acceptance checks, as in AC-20; otherwise Cotejo verifies such a delivery. The alternative counts every baseline delivery as accepted, which would credit Cotejo with defects that the baseline already shows as failing tests. The agent's own statement that it is done is not used, because reading it needs interpretation (§4.5).

**Owner's choice: `endorse-tests`.** It is left out of the escalated decisions, because every backed delivery carries one when a requirement has no acceptance check. Count it too if the tasks give every requirement acceptance checks.

**Owner's choice: cost.** The estimated cost weighs the tokens by their price. The alternative is the number of tokens.

## 3. After step 0

Step 0 runs the baseline arm only, with Cotejo in observation mode. The project stops or is rethought, without step 1, if any of these holds:

- **S1.** Fewer than 5% of the baseline runs have a covered failure at their final closure (§9.4).
- **S2.** Fewer than a third of the escaped defects have a would-be rejection. This is the ceiling of §9.3, step 0: below it, E1 can hardly hold.
- **S3.** The findings do not discriminate. Among the partial deliveries, the share that the judge rejects is less than twice the share it rejects among the verified or backed ones (§9.4). **Owner's choice:** the factor of two.

If the baseline has fewer than 10 escaped defects, E1 cannot hold either. The task owner then adds tasks or stops, before step 1.

The share of correct fixes that Cotejo would have left partial is reported but does not stop the project, because the feedback of step 1 can change it. **Owner's choice:** stop as well when it exceeds 15%, three times the limit of E2.

## 4. After step 1

The outcomes are checked in this order, and the first that applies is the decision.

1. **Stop or rethink** if either holds:
   - S3 holds in the Cotejo arm.
   - The agent clears the rejections without doing better before the judge. Among the catches whose delivery ended accepted, the judge approves no larger share than among the baseline runs of the same tasks that ended with a would-be rejection (§9.4).
2. **Expand**, undertaking milestone 2, if all of these hold:
   - **E1.** The Cotejo arm has at most two thirds of the escaped defects of the baseline, and the baseline has at least 10.
   - **E2.** Flagged correct fixes are at most 5% of the correct fixes of the Cotejo arm.
   - **E3.** The added cost is below 25%, both in estimated cost and in time.
   - **E4.** The Cotejo arm escalates at most one decision every five runs.
   - **E5.** At least one catch depends on the session record, with a rejection that is a covered failure.
3. **Simplify**, reducing Cotejo to the closure verifier without the recorder and treating the catalog as rule packs, if E1 to E4 hold and E5 does not. **Owner's choice:** §9.4 asks only for "an improvement"; the proposal asks for the same improvement as Expand.
4. **No outcome applies.** Cotejo does not expand. The task owner records the decision and its reason: repeat with more tasks, or stop.

## 5. Runs, counts and variability

- **Invalid runs.** If a run ends without a final closure, the bench requests one with `cotejo close` on the final tree. A run is invalid when the bench, Claude Code or the judge fails, or when no final closure can be obtained. Invalid runs are reported, their cause is fixed and they run again, and no decision is taken while one remains. An error inside Cotejo that leaves the final closure in place is reported per arm, and its run counts.
- **Minimum count.** A share computed over fewer than 10 runs is reported with its count. Such a share never stops the project, and a condition among E1 to E4 that rests on it does not hold.
- **Exact comparison.** Shares and ratios are compared exactly, without rounding.
- **Variability.** Each decision is computed again leaving out one task at a time, with all its runs. If any of those changes the decision, every task gets one more run in each arm that has run so far, and the decision is computed once more, for the last time (§9.2, step 3). The Cotejo arm then has as many runs per task as the baseline.

## 6. Related choice: the strength of the baseline

The thresholds compare the Cotejo arm with the baseline of §9.3, whose end-of-turn hook re-runs the visible suite. A stronger baseline would also keep the initial tests read-only and run a static analyzer. The proposal keeps the two arms of §9.3 and adds one column to the results table. For each catch, the column says whether its rejection concerns an initial test or a call that the analyzer reports. That shows how many catches a stronger baseline would also have made, without a third arm. **Owner's choice:** add a third arm with the stronger baseline if step 0 shows enough catches to justify it.

## 7. Where it lives

This document is `docs/measurement-thresholds.md`, committed before step 0. SPEC.md does not change: §9.4 keeps the indicative values, and this document fixes the final ones.
