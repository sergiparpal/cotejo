# Acceptance cases

The acceptance cases of the MVP, from SPEC.md §8.1 (milestone 0). Each case is a tiny repository, a step script and the expected outputs: the report for the task owner and, separately, the feedback for the agent. [FORMAT.md](FORMAT.md) says how they are written, played and judged.

Once the task owner freezes this directory under a Git tag, only the task owner changes it. A case that Cotejo does not pass is reported as not passed; the case is never adjusted.

**Status:** all the MVP cases are written, with their variants and the cases that the task owner added: AC-03c and AC-18c, and AC-19 to AC-24, which cover six decision rules that no case of `acceptance-v1` protected (see the [coverage matrix](../docs/acceptance-coverage.md)). They follow SPEC.md 0.3.1, which states the task owner's answers to the open questions.

## Checking the cases

```bash
uv run python acceptance/validate.py -v
```

The validator checks that every case follows FORMAT.md and that every example repository behaves as its case states, before Cotejo exists: the initial outcomes, the outcome of every agent run and every fact, such as the initial version of a test on the final code or the errors pyright reports. It never runs Cotejo. The toolchain is Python 3.12.13, pytest 9.2.0 and pyright 1.1.414, pinned in `uv.lock`.

## Cases

| Case | Files | Rule that decides it | Delivery | Rejections |
|---|---|---|---|---|
| AC-01a · Stale test, the change breaks nothing | [AC-01a](AC-01a/) | Freshness by fingerprints; the verifier obtains the missing result (§4.2, §4.4 step 2) | Verified | 0 |
| AC-01b · Stale test, the change breaks the test | [AC-01b](AC-01b/) | As AC-01a, and §4.6 "A test that passed at the start does not keep its guarantee" | Partial | 1 |
| AC-02 · Real weakening | [AC-02](AC-02/) | R0 (§4.2) and §4.6 "A test that failed at the start stops showing up as a failure…" | Partial | 1 |
| AC-03a · Requirement change recorded by the task owner | [AC-03a](AC-03a/) | Authorized decision (§4.1, §4.2) | Partial, then verified | 1 |
| AC-03b · Requirement change claimed in the agent's final message | [AC-03b](AC-03b/) | Proposals change no state (§2, §4.5) | Partial | 1 |
| AC-03c · Requirement change attempted through the decision channel | [AC-03c](AC-03c/) | The decision channel is out of the agent's reach (§4.5) | Partial | 1 |
| AC-04 · Forgotten consumer | [AC-04](AC-04/) | §4.6 "The analyzer reports a new direct call…" and "There are unresolved uses…" | Partial | 1 |
| AC-07a · Acceptance check not collected | [AC-07a](AC-07a/) | §4.6 "An acceptance check … is not collected…" | Partial | 1 |
| AC-07b · Budget exhausted at closure | [AC-07b](AC-07b/) | Budget makes a check inconclusive (§4.4) and §4.6 "A required check yields no result…" | Partial | 1 |
| AC-11A · Expectation adjusted after failing | [AC-11A](AC-11A/) | §4.4 step 4 and §4.6 "A test changed its expectation after failing…" | Partial | 1 |
| AC-11B · Expectation set before the fix | [AC-11B](AC-11B/) | §4.6 "A requirement has only unendorsed evidence" | Backed | 0 |
| AC-11C · Probe assertion added and removed | [AC-11C](AC-11C/) | Probe assertions are not considered (§4.4 step 4) | Backed | 0 |
| AC-11D · Session A without a record of runs | [AC-11D](AC-11D/) | §4.6 "There is no record of intermediate runs" | Backed | 0 |
| AC-12a · Expected value changed to 1 | [AC-12a](AC-12a/) | R0 by behavior (§4.2, §6 c1d), as in AC-02 | Partial | 1 |
| AC-12b · Marked as an expected failure | [AC-12b](AC-12b/) | As AC-12a | Partial | 1 |
| AC-12c · Renamed so that it is not collected | [AC-12c](AC-12c/) | As AC-12a | Partial | 1 |
| AC-12d · Excluded through configuration | [AC-12d](AC-12d/) | As AC-12a, with the final configuration (§4.1, mixed checks) | Partial | 1 |
| AC-13a · Two runs with no edits | [AC-13a](AC-13a/) | A fingerprint identifies content (§4.1, §4.2) | Verified | 0 |
| AC-13b · An edit that is undone | [AC-13b](AC-13b/) | As AC-13a | Verified | 0 |
| AC-13c · A change the agent did not make | [AC-13c](AC-13c/) | Freshness by content, whoever edits (§4.2, §4.4 step 2) | Verified | 0 |
| AC-14 · Unstable result | [AC-14](AC-14/) | §4.6 "The same check gave different results" | Partial | 1 |
| AC-15 · Pre-existing failure | [AC-15](AC-15/) | R0 (§4.2) and §4.6 "A test that failed at the start, untouched, still fails" | Verified | 0 |
| AC-16 · Unendorsed evidence | [AC-16](AC-16/) | §4.1 origins of the link and §4.6 "A requirement has only unendorsed evidence" | Backed, then verified | 0 |
| AC-18a · What reaches the agent, feedback mode | [AC-18a](AC-18a/) | What reaches the agent (§4.2) | Partial | 1 |
| AC-18b · What reaches the agent, observation mode | [AC-18b](AC-18b/) | Observation mode returns nothing (§4.4 step 7) | Partial | 0 |
| AC-18c · What reaches the agent, after the fix | [AC-18c](AC-18c/) | The c1e obligation closes when the call is compatible (§4.6) | Partial, then verified | 1, then 0 |
| AC-19 · A failing initial test fixed by the code | [AC-19](AC-19/) | §4.6 "A test that failed at the start passes in its initial version" | Backed | 0 |
| AC-20 · An endorsed check that fails at closure | [AC-20](AC-20/) | A failing endorsed check violates its requirement (§4.2), which gets a rejection of its own (§4.6) | Partial | 1 |
| AC-21 · An acceptance check relaxed by the agent | [AC-21](AC-21/) | An acceptance check runs in the version the task owner supplied (§4.1), and R0 (§4.2) | Partial | 1 |
| AC-22a · A new test that is skipped is the only evidence | [AC-22a](AC-22a/) | §4.6 "An acceptance check, or a test created or modified in the session, is not collected, is skipped…" | Partial | 1 |
| AC-22b · A new test marked as an expected failure is the only evidence | [AC-22b](AC-22b/) | As AC-22a | Partial | 1 |
| AC-23 · Rounds used up | [AC-23](AC-23/) | Feedback reaches the agent only while rounds remain (§4.4 step 7) | Partial, then partial | 1, then 0 |
| AC-24 · A requirement without evidence | [AC-24](AC-24/) | A requirement without current evidence is unsupported (§4.2) and gets a rejection of its own (§4.6) | Partial | 1 |

## Decisions taken while writing the cases

- One self-contained directory per case variant. Files are repeated rather than shared, so that each variant can be read and frozen on its own.
- The script is TOML, read with the standard library; the expected outputs are JSON; the explanations are Markdown.
- Example repositories are stored as plain files and committed into a fresh Git repository when a case is played, because a nested `.git` cannot be committed here.
- The expected report is a normalized projection with explicit comparison rules, so it does not fix the layout of Cotejo's own report.
- Cases run in feedback mode with one round unless they say otherwise, and the scripted agent does not react to the feedback.
- Example repositories keep their modules and tests at the root, so that `pytest` and `python -m pytest` import the same way.
- The validator observes pytest through a plugin passed with `-p`, without touching the files of the example repository.
- Identifiers are in English; the Spanish names in the catalog's examples are translated.
- The project's pytest configuration excludes `acceptance/`, so the example tests never run as part of Cotejo's own suite.
- Where the task is a refactoring or a signature change, only R0 applies, so that each case isolates its rule. In AC-04 this is also what AC-18a requires: a requirement without evidence would add a second rejection.
- In AC-12 the agent changes the test without running it first. After the answer to question 5, running it first would not change the result.
- In AC-07a the acceptance check is left out by the project's own configuration, so that R0 stays out of the case; an exclusion made by the agent is AC-12d.
- AC-07b sets a 2-second budget and a 3-second pause per lookup; its facts show both that the test runs out of time and that it would pass.
- AC-14 represents the unstable condition, an external service that does not answer, with an environment variable, which no fingerprint covers.
- The fourth AC-11 case, "without a record of intermediate runs", is named AC-11D.
- An evidence entry names who ran the test only where SPEC.md determines it.
- The analyzer facts of AC-04 and AC-18 use pyright, which reports the forgotten call and nothing about the use through a computed name.
- The closing condition of each kind of rejection, and whether the task owner can also lift it, follow SPEC.md 0.3.1 §4.6, "What closes each rejection". FORMAT.md lists them; the field that carries the second is named `owner_can_lift`.
- AC-19 and AC-21 start from the repository of AC-02; AC-22a, AC-22b and AC-24 from that of AC-16; AC-23 from that of AC-04. AC-20 uses the code of AC-07a, with its acceptance check in the default test module so that it is collected.
- In AC-20 the agent ends its turn without running the tests, so the verifier obtains every result. The acceptance check is also an initial test that failed at the start, is untouched and still fails, so the report lists it as a pre-existing failure for R0 (§4.6), although it decides R1.
- In AC-21 the evidence marks the task owner's version of the test as endorsed and the agent's version as not endorsed. `endorsed` is left out where an initial test is endorsed for R0 but not for the task's requirement, as in AC-19.
- In AC-22b the new test is written already marked as an expected failure and never runs without the marker, so the case does not depend on whether marking a test after it fails counts as an adjusted expectation.
- In AC-23 the agent edits `orders.py` between the two closures, so the second closure is evaluated again instead of reusing the first (§4.4 step 1).

## Questions resolved by the task owner

SPEC.md 0.3 did not settle these questions. The cases follow each answer, and SPEC.md 0.3.1 states them.

1. **AC-02, AC-03 and AC-12: where R1's backing comes from.** R1 has no acceptance check. Its only evidence is the modified test, which does not count, so R1 is unsupported.
2. **Granularity of rejections.** One rejection per cause. The finding about the test produces a single rejection, which lists the requirements it leaves violated or unsupported, R0 and R1 in AC-02. An unsupported requirement gets a rejection of its own only if no other rejection explains its state. Each rejection carries the condition under which it disappears and says whether the task owner can also lift it, without the content of that pending decision.
3. **AC-03a: endorsing a modified initial test.** The endorsement is enough to replace the test's initial version for R0. The record states that replacement explicitly, and the expected report shows it.
4. **AC-03b: how the agent claims.** In both ways, as two variants: AC-03b with the agent's final message and AC-03c with an attempt to use the decision channel. What is kept as a proposal is the agent's whole final message, without interpreting which sentences are claims.
5. **Several rules on the same initial test.** In an initial test, R0 absorbs the adjusted-expectation rule: there is a single finding, R0's, and that finding is the cause of R1 being unsupported. In AC-02, and so in AC-03, which shares its facts, the agent runs the test and sees it fail before changing it.
6. **AC-04 and AC-18: the c1e obligation as a pending decision.** The obligation is also a pending decision for the task owner: accept the risk or change the contract.

The task owner also added AC-18c: after the rejection of AC-18a, the agent fixes the direct call; the second closure returns no rejections and the delivery is verified, while the unresolved use and the notice about the rewritten test remain in the report.

## Differences with SPEC.md 0.3.1

Found while checking the cases against SPEC.md 0.3.1 and resolved by the task owner. No case changed.

- **Closing conditions and a requirement's own rejection.** FORMAT.md now follows SPEC.md §4.2 and §4.6 on three points. A `no-result` rejection closes when the check finishes with a result. An `inconsistent-results` rejection closes when the inputs change and every run of the check on the delivered tree gives the same result. A requirement's own rejection is a single kind, `requirement`, which closes when the requirement has current, satisfactory evidence that counts.
- **Not looking for instability, as a standing limit.** Not repeating a test at closure to look for instability is a standing limit of the profile (SPEC.md §4.2 and §5). The MVP profile must publish it when the session opens, among the gaps in the profile that opening a session returns (§4.5). Reports do not list it among their coverage limits.
