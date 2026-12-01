# Notes from an external analysis of the project's limits

Recorded on 1 December 2026. The task owner brought an analysis that an AI chatbot outside the project wrote from the public repository. It names what limits Cotejo and how other projects deal with similar limits. Claude checked it against the records, CATALOG.md and the bench's task statements, and three of its sources were read on that date. This document keeps what may serve later. It changes neither SPEC.md, nor CATALOG.md, nor the earlier records, and it does not reopen the project.

Below, "section" refers to this document.

## 1. What the analysis confirms

From the public repository alone, the analysis reaches the conclusion of the records. What escapes lies in the oracle: in what is checked, and in whether the requested work was done. It does not lie in the freshness or the integrity of the evidence, which is what c4a, c1d and c1e examine. SPEC.md §1 already draws that line: Cotejo cannot establish that a fix is correct. The analysis brings no new evidence and does not change the decision to stop.

## 2. The shape of the 19 escaped defects

docs/defects-real-sessions-results.md §6 lists them.

- By Claude's reading there, which decides nothing, 10 are wrong logic that the tests did not cover, 4 are requested work left undone, 2 misuse the host's conventions, and 3 are single cases: another platform (17), a stale copy of the main branch (8) and a fix that did not work (9).
- The agent had declared 9 of them: 1, 3, 5, 6, 10, 12, 14, 16 and 18. For those, the person already had the warning, so detection was not what was missing.
- The 10 undeclared ones are 2, 4, 7 and 19 (logic), 11 and 13 (work left undone), 15 (a host convention), 17, 8 and 9.
- A card reaches a Q of 10 in this corpus only by catching more than half of the 19. Only the logic shape holds 10, and no card met the three conditions of docs/defects-real-sessions.md §4 for any of them. The other shapes hold 1 to 4 each.
- Short of that, only a cross-cutting mechanism could add up cases of different shapes. That is the line that the analysis proposes, and section 3 describes it.

## 3. A cross-cutting line, and how it would fit SPEC.md

The analysis proposes to check the requested outcome where the person can observe it. That means running the product through its entry point, a command line, an API or a browser, and checking end states outside the repository, such as a published release.

- **As a verdict it would break SPEC.md §1,** which asks for deterministic checks that depend neither on the model's context nor on what the model claims.
- **As a counterexample it fits SPEC.md §4.2.** An LLM explores, a deterministic replay exhibits the case, and a requirement decides. Without a requirement, the case is a question for the task owner.
- **c2k already follows that pattern,** on demand. In n01, the smallest input that tells the two readings of the statement apart is a duration of three parts with spaces.

## 4. A comparison of three conditions

The analysis proposes to compare three conditions on new tasks:

1. pytest at closure;
2. an independent acceptance check alone;
3. the same check together with Cotejo's session record.

It would measure the defects caught before delivery, the correct fixes blocked, and the task owner's minutes to prepare or review each check. Comparing the second condition with the third is the "Simplify" branch of SPEC.md §9.4. Any such step would also need these:

- **New data.** The 96 sessions cannot judge a card designed after reading their 19 defects. It would need sessions after the cut-off of 28 November 2026, or the harder bench tasks that docs/diagnostic-weaker-model-results.md §4 asks for.
- **Volume.** In real use, 19 of 867 delivery turns (2.2%) had an escaped defect, so the first condition needs many turns to reach 10.
- **Authority.** Who writes the independent check decides its authority (SPEC.md §4.1). An acceptance check that the task owner supplies is endorsed, and it costs the owner's minutes. A check that another model writes is unendorsed evidence, and it may share the agent's reading.
- **A threshold on correct fixes left partial,** fixed before the data. This is where the earlier results point:
  - 5 of 27 correct trap fixes flagged in step 0, and 3 of 26 in the diagnostic;
  - a legitimate situation open at 78.5% of delivery turns in the estimate;
  - SWT-Bench's filter keeps only 20% of the correct fixes (section 6).
- **Prior work for feedback mode.** If Cotejo returns rejections, c1d's false positive, gap 21 and mutation testing come first (docs/estimate-real-sessions.md §7).
- **A hypothesis and thresholds** written before any data, as in every earlier step.

## 5. What the catalog already holds

The analysis did not read CATALOG.md. Several of the approaches it cites match cards of the portfolio, and docs/defects-real-sessions-results.md judged all of them against the same 19 defects, with Q = 0:

- reproducing the failure before and after the fix, as SWT-Bench judges its tests: c2j;
- the silent choice of an interpretation, the failure of n01: c2k;
- an expected value copied from the implementation: c3a;
- an agenda of pending items: c3k;
- what remains unchecked: c1l;
- the user's constraints, translated by the model and confirmed by the task owner: c1i;
- an external consumer, left as pending compatibility: c3c.

Three ideas are new relative to the catalog:

- running the product through its entry point;
- checking end states outside the repository;
- reporting the result per platform.

A comparison of the public API, as Griffe makes it, lies close to c1e and c3c.

## 6. The sources

The first three were read on 1 December 2026. The others are described from Claude's knowledge, up to June 2026.

| Source | What it shows | What it does not show |
|---|---|---|
| SWT-Bench, Mündler et al., [arXiv 2406.12952](https://arxiv.org/abs/2406.12952) | Tests are generated from the issue and the code before the fix. A test counts when it fails before the reference fix and passes after it. On filtering SWE-Agent's patches with generated tests: "While only achieving 20% recall, this more than doubles the precision of SWE-Agent to 47.8%" (§5.3). | A real task has no reference fix. The paper does not analyze the correct patches that the filter discards. |
| OpenHands, ["The Verification Stack"](https://www.openhands.dev/blog/20260506-the-verification-stack), dated 22 June 2026 | A QA agent that runs the software: it starts servers, opens browsers, runs commands and makes HTTP requests. | No measurement of the QA agent: the figures are for a code review bot. Nothing on false positives or cost. |
| Anthropic, ["Effective harnesses for long-running agents"](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents), 26 November 2025 | An initializer agent expands the request into a list of features with steps, all marked failing at first. They are checked end to end with browser automation. | The same model writes the list, so it can inherit a misreading such as n01's. No measurements. |
| [Griffe](https://mkdocstrings.github.io/griffe/) | It compares the public API of two versions of a Python package and reports breakages, such as a new required parameter. That matches the escaped defects of t06 and t07. | It needs a declared public API. In real use, c1e had no situation in 42 packets of signatures, and none of the 19 defects has that shape. |
| SWE-Lancer and AppWorld | End-to-end tests reviewed by engineers, and checks on the final state of an environment that admit different solutions. | Both are benchmarks, prepared beforehand at a cost. Neither is available at the end of a turn in real work. |

## 7. Corrections to the analysis

- **n01.** The statement does not contain "1h 2m 3s". Its valid examples are single units such as "90s", then "1h30m", "2m5s", "1h5s", "1h2m3s" and "1h 30m", and all of them pass under the agent's reading of one space in the whole duration. A test drawn from the examples would not have caught the defect; only one drawn from the rule, read as intended. With `claude-sonnet-5-5`, the three runs of n01 in step 0 were correct.
- **Defects 1, 3, 6, 10, 12 and 14** are wrong logic in the project that those sessions worked on, in repository E. They are not a difficulty of Cotejo, which ranks no tests. The analysis proposes per-test coverage and pytest-testmon for them. That advice concerns that project, and dependency-based invalidation is outside Cotejo's scope (CLAUDE.md).
- **The grouping of the 19** is Claude's reading, which decides nothing and which the task owner did not check.
- **The harmful situation** of the estimate is the only one, and it gave P = 1 against a threshold of 10. The same estimate found a legitimate situation open at 78.5% of delivery turns.

## 8. What does not carry over

- **Per-test coverage and pytest-testmon,** for the reason in section 7.
- **A matrix of platforms in CI.** It concerns one case in 867 delivery turns (17), and the project's own CI caught it. The profile is a local Git repository, and CI results arrive after a push.
- **Griffe as a line for reopening.** Its only support is two trap tasks, built to tempt that failure. It stays the cheapest deterministic check if the bench returns with harder trap tasks.

## 9. For a later external analysis

Give it CATALOG.md and SPEC.md §1 and §9.4 together with the records. This analysis slipped in four typical ways:

- it attributed to Cotejo the defects of the projects it was measured on;
- it gave weight to a reading that decides nothing;
- it paired defects with techniques after knowing the defects;
- it ignored the catalog.
