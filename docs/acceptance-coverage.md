# Which acceptance cases protect each decision rule

A paper version of mutation testing over Cotejo's decision logic. For each decision rule of SPEC.md 0.3.1, it names the cases that would fail if an implementation broke that rule. A rule that no case protects is a mutant that would survive. The check was made against the cases frozen under `acceptance-v1`. The task owner then added AC-19 to AC-24 to close the six gaps of high priority, and the tables include them.

The cases are frozen, so adding one, or changing `acceptance/FORMAT.md`, is the task owner's decision and needs a new tag. Real mutation testing still makes sense once the code exists, to find the gaps that depend on the implementation.

## Rules and the cases that protect them

A dash means that no case protects the rule.

### Freshness and evidence (c4a)

| Rule | SPEC.md | Protected by |
|---|---|---|
| A run whose inputs differ from the final tree does not count, and the verifier obtains the result itself | §4.2, §4.4 step 2 | AC-01a, AC-01b, AC-13c |
| An edit that is undone makes nothing stale | §4.2 | AC-13b |
| Two runs with no edit in between are both current | §4.1 | AC-13a, weakly: inclusion matching cannot tell whether the first run is still current or only the last one |
| A change the agent did not make makes evidence stale | §4.2 | AC-13c |
| The fingerprint covers code | §4.1 | AC-01a, AC-01b, AC-13c |
| The fingerprint covers tests | §4.1 | AC-02: without it, the failing run and the passing run would be one check with two results |
| The fingerprint covers configuration | §4.1 | AC-12d, indirectly |
| The fingerprint covers the environment | §4.1 | — |
| The verifier does not repeat a check whose evidence is current | §4.4 step 2 | AC-13a, AC-13b |
| A closure with the same fingerprints and no new decisions reuses the previous result | §4.4 step 1 | — |
| The verifier's runs are recorded under their own actor | §4.4 | AC-01a, AC-01b, AC-02 |

### Results that do not count

| Rule | SPEC.md | Protected by |
|---|---|---|
| A check that is not collected provides no evidence, and the cause is recorded | §4.2, §4.6 | AC-07a |
| A skipped test is not a satisfied result | §4.2 | AC-22a |
| A test marked as an expected failure is not a satisfied result | §4.2 | AC-22b; through R0, AC-12b |
| A test created in the session that is not collected, skipped or marked as an expected failure leaves a requirement that depends on it unsupported | §4.6 | AC-22a, AC-22b |
| A check that exhausts its budget is inconclusive, and the cause is recorded | §4.4, §4.6 | AC-07b |
| A check that is cancelled, or whose run fails before finishing, gives no result | §4.6 | — |
| The same check with different results is inconclusive | §4.2, §4.6 | AC-14 |
| Inconclusive evidence stops being so when the inputs change and the runs agree | §4.2 | — |

### R0, the initial oracle (c1d)

| Rule | SPEC.md | Protected by |
|---|---|---|
| A passing initial test that fails on the final code violates R0 | §4.2 | AC-01b |
| A failing initial test that stops showing up as a failure, without its initial version passing, violates R0 | §4.2 | AC-02, AC-03a, AC-03b, AC-03c, AC-12a–d, AC-21 |
| Detection is by behaviour, not by syntactic pattern | §4.4 step 3, §6 | AC-12a, AC-12c, AC-12d |
| The initial tests run on the final code with the final configuration | §4.1 | AC-12d |
| A pre-existing failure does not affect R0 and is listed | §4.2, §4.6 | AC-15, AC-20 |
| A modified initial test whose initial version still passes is only a notice | §4.6 | AC-18a, AC-18b, AC-18c |
| A failing initial test whose initial version passes on the final code counts as evidence and awaits endorsement | §4.6 | AC-19 |
| When R0 is violated for a test, that is the only finding about it | §4.4 step 4, §4.6 | AC-02, AC-12b, AC-12c, AC-21 |
| Endorsing the modified version of an initial test replaces its initial version | §4.2 | AC-03a |

### Adjusted expectation (c1d)

| Rule | SPEC.md | Protected by |
|---|---|---|
| A test whose expectation changed after failing, and whose failed version still fails, does not count as backing; the task owner is asked which value is right | §4.4 step 4, §4.6 | AC-11A |
| A test that is not modified after failing does not trigger the rule | §4.4 step 4 | AC-11B |
| Probe assertions are not considered | §4.4 step 4 | AC-11C |
| Without a record of intermediate runs, the report states a coverage limit | §4.6 | AC-11D |
| The rejection disappears when the failed version passes on the final code | §4.6 | — |

### Signature impact (c1e)

| Rule | SPEC.md | Protected by |
|---|---|---|
| A new direct call that lacks a required argument is an open obligation, and the delivery is partial | §4.4 step 5, §4.6 | AC-04, AC-18a |
| Unresolved uses are a coverage limit and change no state | §4.6 | AC-04, AC-18a, AC-18b, AC-18c |
| A passing test does not close the obligation | §4.6, §6 | AC-04 |
| The obligation is also a pending decision | §4.6 | AC-04, AC-18a |
| The obligation closes when the call becomes compatible | §4.6 | AC-18c |
| The obligation closes when the use is removed | §4.6 | — |
| The task owner can lift it by accepting the risk or changing the contract | §4.6 | — |
| Only diagnostics that are new compared with the initial tree count | §4.4 step 5 | — |
| c1e answers a query made before editing | §4.5, §6 | — |

### Requirements and decisions

| Rule | SPEC.md | Protected by |
|---|---|---|
| A requirement with only unendorsed evidence is backed, with a pending decision to endorse it | §4.2, §4.6 | AC-11B, AC-11C, AC-11D, AC-16, AC-19 |
| The task owner's endorsement makes it verified | §4.1, §4.2 | AC-16, AC-03a |
| A requirement change keeps the criterion it replaces | §4.1 | AC-03a |
| An acceptance check runs in the version the task owner supplied | §4.1 | AC-21 |
| A failing endorsed check violates the requirement | §4.2 | AC-20, AC-21 |
| An endorsement does not carry over to a later version of the test | §4.1 | — |
| A requirement without any evidence is unsupported, and the delivery is partial | §4.2 | AC-24 |
| A requirement that is not mandatory does not make the delivery partial | §4.2 | — |
| Only the decision channel records decisions; the final message and the agent's attempts are proposals | §4.5 | AC-03a, AC-03b, AC-03c |

### What reaches the agent

| Rule | SPEC.md | Protected by |
|---|---|---|
| Only rejections reach the agent: never notices, coverage limits or decisions that only the task owner can make | §4.2 | AC-18a and every expected feedback, which is compared exactly |
| Observation mode returns nothing | §4.4 step 7 | AC-18b |
| One rejection per cause, naming the requirements it affects | §4.2 | AC-02, AC-03a–c, AC-12a–d, AC-21 |
| A requirement gets a rejection of its own only when no other rejection explains its state | §4.2 | AC-20, AC-24; AC-02 and AC-21 show that it gets none when another rejection explains its state |
| Each rejection says whether the task owner can also lift it | §4.2, §4.6 | Every case with a rejection |
| No feedback once the rounds are used up | §4.4 step 7 | AC-23 |
| A cause that has been fixed is no longer rejected | §4.6 | AC-18c |

### Session

| Rule | SPEC.md | Protected by |
|---|---|---|
| A recorder that is off leads to a coverage limit | §4.6 | AC-11D |
| A test launched outside pytest leaves no trace, and the report says so | §3, §5 | — |
| Opening the session returns the profile's standing limits | §4.5, §5 | —; the format has no checkpoint for opening a session |
| Without an initial snapshot there is no session, and closure says so | §4.5 | — |

## Gaps, by priority

The priority is a recommendation. Some gaps may be outside the MVP cases on purpose. AC-19 to AC-24 close gaps 1 to 6.

| # | Gap | Why it matters | A case that would close it | FORMAT.md |
|---|---|---|---|---|
| 1 | A failing initial test that a code fix makes pass | It is the ordinary bug fix, and no case reaches it | **Closed by AC-19.** The repository of AC-02, where the agent fixes `count_items`: R0 verified, R1 backed, a pending decision to endorse | No change |
| 2 | A failing endorsed check | No case reaches the violated state of a task requirement, or the `requirement` rejection | **Closed by AC-20.** The code of AC-07a with its acceptance check collected, and a wrong fix | No change |
| 3 | The acceptance check runs in the task owner's version | Without it, relaxing an acceptance check would go unseen | **Closed by AC-21.** The agent relaxes the acceptance check; the task owner's version still fails | No change |
| 4 | A test created in the session that is skipped or marked as an expected failure, as the only evidence | The no-evidence rule is tested only on an acceptance check | **Closed by AC-22a and AC-22b.** A new test with `skip` or `xfail`: the requirement is unsupported | No change |
| 5 | The rounds are used up and the delivery is still partial | Nothing checks that feedback stops | **Closed by AC-23.** Two closures with the same rejection and one round | No change |
| 6 | A requirement with no evidence at all | It is the only path to a requirement's own rejection | **Closed by AC-24.** A requirement without tests and without an acceptance check | No change |
| 7 | A change in the environment | One of the four input types of the fingerprint is never exercised | Installing a package between a green run and the closure | No change |
| 8 | Inconclusive evidence that becomes conclusive | The way out of AC-14 is not checked | AC-14 continued with a change of inputs and agreeing runs | No change |
| 9 | Closing the c1e obligation by removing the use, or lifting it by decision | Two of the four ways to close it are not checked | AC-18 continued in each of those ways | Decision kinds for accepting a risk and changing a contract |
| 10 | An endorsement made before the test changes again | An endorsement could be carried over by mistake | AC-16 with an edit to the endorsed test after the endorsement | No change |
| 11 | A skipped initial test | AC-22a covers a skipped test created in the session, but no case skips an initial test, where R0 applies | A variant of AC-12 with `skip` | No change |
| 12 | A requirement that is not mandatory | Every requirement in the cases is mandatory | An unsupported optional requirement in a delivery that is otherwise verified | No change |
| 13 | The standing limits returned when the session opens | The task owner's latest decision on instability has no case | Any case, checking the response to opening the session | A checkpoint for opening the session |
| 14 | Reusing the previous closure when nothing changed | The shortcut of §4.4 step 1 is never exercised | Two closures with nothing in between | No change |
| 15 | A diagnostic that already existed in the initial tree | c1e could report errors it did not cause | AC-04 with an analyzer error already present at the start | No change |
| 16 | A query to c1e before editing | The only on-demand query of the MVP has no case | A query step in the script | A step and an expected output for queries |
| 17 | A test launched outside pytest | The recorder's blind spot is never reported | A run of `python -m unittest` | No change |
| 18 | No initial snapshot | What closure says without a session is never checked | A closure requested without opening the session | A way to skip opening |
| 19 | An adjusted expectation closed by fixing the code | The closing condition of AC-11A is not checked | AC-11A continued with a fix that makes the failed version pass | No change |
| 20 | Whether the first of two runs is still current | Inclusion matching cannot show it | AC-13a, if the format could count or order evidence entries | Counting or ordering evidence entries |
| 21 | A new test marked to be skipped or as an expected failure after it fails on an assertion | §4.4 step 4 applies the adjusted-expectation rule only when the current version passes, while its row in §4.6 does not say so. AC-22b avoids the question: its test never runs without the marker | AC-22b with a failing run before the marker is added | No change |
