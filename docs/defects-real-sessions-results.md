# The defects of earlier real sessions: results

Recorded on 30 November 2026. This document applies the rules of docs/defects-real-sessions.md to the task owner's earlier sessions of Claude Code, to their two classifications and to the task owner's check. Those rules were adopted and pushed in ebf00fe before anything read the corpus for them. The tools were frozen with the tag `defects-tools-v1` before they read the corpus. This document changes neither SPEC.md, nor CATALOG.md, nor the earlier records.

Below, a bare § refers to docs/defects-real-sessions.md, and "section" to this document.

## 1. What ran

| | |
|---|---|
| Corpus | The estimate's copy of 96 sessions, with the repositories named by letter: A 14, B 29, C 1, D 5 and E 47. Its cut-off is d1ef4e8, on 28 November 2026 at 16:31:27 +01:00. Before each step that read it, the copy was checked against its manifest, whose own sha256 is `8cf9c932d82caa6b4714fdeee4d393c36c6a4acc3fd202eb1131dba00f0a5d88`, and all 7,667 files matched. |
| Tools | `cotejo-defects` at the tag `defects-tools-v1` (aece12c), with a clean tree in every run. It reads the sessions with the estimate's code as the tag `estimate-tools-v1` froze it. The seed 20261129 fixes the ids, the order of the check and its draws. |
| Items | 29 November 2026, from 20:39:33 to 20:40:03: `uv run cotejo-defects items private/estimate-real-sessions/corpus private/defects-real-sessions/run`. No session was left out. The 867 delivery turns gave 865 items. In 21 of them the follow-up is the first message of the next session, and 2 delivery turns have no follow-up. |
| First classification | 29 November 2026, from 20:43 to 21:13: 28 fresh subagents, one batch each, with the frozen prompt, which quotes §4 and not §6. All 865 labels pass the frozen checker. |
| Packets | 29 November 2026, from 21:21:29 to 21:21:52: `uv run cotejo-defects packets private/estimate-real-sessions/corpus private/defects-real-sessions/run`. It wrote 72 packets from 32 sessions, in 17 batches. |
| Second classification | 29 November 2026, from 21:24 to 22:05: 17 fresh subagents, one batch each, with the frozen prompt. All 72 classifications pass the frozen checker, against the catalog. |
| Review page | 29 November 2026 at 22:28: `cotejo-defects order` and `cotejo-defects review` wrote the order of the check, an empty sheet and the page. |
| Check | 30 November 2026: the task owner answered all 30 rows in 114.4 minutes, within the time cap. |
| Table | 30 November 2026 at 18:19:08: `uv run cotejo-defects table private/defects-real-sessions/run private/estimate-real-sessions/sessions.tsv` |
| Cost | No agent runs and no hooks in real work. The subagents used 7,646,380 tokens, as the host reports them: 3,457,355 in the first classification and 4,189,025 in the second. The task owner's check took 114.4 minutes. |

Each step ran on the task owner's word (§9). The counts were reported to the task owner before each classification started (§8).

## 2. The two classifications

**The first** labeled each item by its follow-up:

| Repository | Delivery turns | Items | Reported problem | Unclear | No problem |
|---|---|---|---|---|---|
| A | 31 | 30 | 0 | 7 | 23 |
| B | 477 | 476 | 6 | 32 | 438 |
| C | 2 | 2 | 0 | 0 | 2 |
| D | 12 | 12 | 1 | 5 | 6 |
| E | 345 | 345 | 2 | 19 | 324 |
| All | 867 | 865 | 9 | 63 | 793 |

The 72 items labeled reported problem or unclear went on, each to its own packet.

**The second** read the 72 packets:

- 19 hold an escaped defect, 1 is unclear, and 52 hold none.
- No packet was joined to another as the same defect.
- Of the 19 escaped defects, the agent had declared 9 by the end of the delivery turn: it had said that the part was left undone, unchecked or broken.
- All 19 are beyond the baseline, and neither stronger baseline would have shown them.
- **No packet names a card.** For each escaped defect, no card of CATALOG.md met the three conditions of §4: its failure covered, its activation and its evidence.
- By repository, the escaped defects are A 1, B 9, C 0, D 1 and E 8. The unclear one is in E.

Section 7 lists the subagents' one slip.

## 3. The task owner's check

No card had a candidate, so the check had no rows by card (§5, step 6). Its 30 rows came in the order that the seed fixes:

- R001 to R010: 10 defects drawn from the 20 classified as escaped or unclear outside the catalog. All 10 drawn were classified as escaped defects, and the agent had declared 5 of them.
- R011 to R030: 20 items drawn from the 793 labeled no problem.

| Rows | Classification | The task owner's answer | Rows |
|---|---|---|---|
| R001–R010 | Escaped defect, beyond the baseline, no card | Escaped defect, beyond the baseline, no card | 10 |
| R011–R030 | No problem | No escaped defect | 20 |

- The task owner agrees with the classifications in all 30 rows. They added no card to any defect and joined no rows as the same defect.
- **Time.** The check took 114.4 minutes: 49.6 for the 10 defects and 64.8 for the 20 items. It ended within the cap of 180 minutes, so there was no extension.
- **The sheet.** The task owner downloaded the sheet from the page. Before it replaced the empty sheet, the frozen reader that the table uses accepted it: 30 rows, each with an answer and minutes. Its sha256 is `818d91ce1224079dfb3cea7a0a50794bfa579d451bcbf66bd384037301cea517`.
- The page held the whole catalog, added before the check started (section 7).

## 4. The rules

§6 checks the outcomes in order:

1. **Favorable** needs a card with a Q of at least 10. The task owner confirmed no card for any defect, so every card's Q is 0.
2. **Unfavorable** applies when no card can reach 10: for every card, its Q plus its candidates not yet checked is under 10. No card has a candidate.

**Outcome: unfavorable.**

- Once the second classification named no card, only the draws could still give a card confirmed defects, and they gave none.
- **Each repository left out.** Whichever repository is left out, the outcome stays unfavorable. This is only reported.
- **The draws** found nothing that the classifications missed. No drawn item labeled no problem hid an escaped defect, and no drawn defect got a card. §6 therefore does not make the counts lower bounds.

## 5. Reported, deciding nothing

- **Delivery turns with an escaped defect, from the classification:** 19/867 (2.2%).
- **The baseline.** By the classification, all 19 escaped defects are beyond it: the visible suite would not have failed at the end of the delivery turn for any of them. An end-of-turn hook that re-runs the suite, the baseline of SPEC.md §1, would have shown none of them. Nor would initial tests kept read-only or a static analyzer. The task owner confirmed this for the 10 they checked.
- **By family and class of the catalog:** none. All 19 lie outside the catalog. Section 6 lists them.
- **Declared by the agent:** 9 of the 19.
- **The task owner's agreement** on whether a packet holds an escaped defect: 10/10 of the defects checked.
- **Each repository apart:**

| Repository | Sessions | Delivery turns | Items | Packets | Escaped defects | Highest Q | Outcome without it |
|---|---|---|---|---|---|---|---|
| A | 14 | 31 | 30 | 7 | 1 | 0 | unfavorable |
| B | 29 | 477 | 476 | 38 | 9 | 0 | unfavorable |
| C | 1 | 2 | 2 | 0 | 0 | 0 | unfavorable |
| D | 5 | 12 | 12 | 6 | 1 | 0 | unfavorable |
| E | 47 | 345 | 345 | 21 | 8 | 0 | unfavorable |

- **Models and versions,** the same as in the estimate: the assistant messages come from `claude-opus-5-5` (64,142), `claude-opus-5` (6,060), `claude-haiku-5-5` (102), `claude-haiku-4-5-20251001` (15) and `claude-sonnet-5-5` (1). The sessions ran on 20 versions of Claude Code, from 2.1.219 to 2.1.331.

## 6. The escaped defects

These are the 19 one-line descriptions that the second classification wrote, generically, as §5 step 4 asks. "Declared" marks the 9 that the agent had declared, and the row marks the 10 that the task owner checked.

1. Removing a category-word bonus from tests that reach a change only indirectly left those tests ordered by path and name, so some candidate lists lost their correct first test; the cost was declared and the tests passed. (E; declared; R007)
2. A command's instructions said that an item judged in a pass leaves the next progress check, but under the item filter that a new re-judging flow always applies it came back listed as work left, and the tests passed. (B; R002)
3. Reading the dynamic module loads in test files left out a load of the test file's own package by its directory name, so code reached only through it had no candidate test; the gap was declared and the tests passed. (E; declared)
4. A planning result left out the notice that no source was admissible whenever nothing had to be held back, against its own documentation, and a list of verdicts to re-check kept offering items that no admissible source could change; the tests passed. (B)
5. Commands read their arguments through numbered placeholders that the host counts from zero, so with two arguments the first one never reached the command; the tests passed. (B; declared)
6. Following calls across modules left out method calls on objects built from a class imported from another module, so tests reaching code that way were not linked to it; the gap was declared and the tests passed. (E; declared)
7. An HTML-to-text extractor copied each formula's hidden markup source next to its rendering, and after the evidence policy was tightened so that no source qualified, the planner still queued a paid pass over waiting items that nothing could settle; the tests passed. (B; R003)
8. A documentation update was audited against a stale local copy of the main branch, so it left docs wrong for changes already merged upstream and reported the merged work as still pending. (D; R009)
9. After a claimed fix of a review page's back navigation the person still could not reach earlier items, because a count of saved items read as the current position and the page showed no position or numbering. (E; R010)
10. Following method calls on objects across modules left out objects that another module creates and the calling code imports, so calls on them reached nothing; the gap was declared and the tests passed. (E; declared; R001)
11. A release was requested and the turn ended with only the release pull request open: nothing was tagged or published, and the last message did not say what was left. (B)
12. A tie-break that ordered equally scored tests by how many words their names share with the changed symbol counted every word alike, so a word common to all the neighbouring symbols put an unrelated test first; the tests passed. (E; declared; R008)
13. A multi-stage plan was reported fully implemented while two required items were missing, a warning the plan also wanted on a diagnostic command and the update of one section of the specification, and the suite passed. (A)
14. After the shared words were weighted, a function run only through a module-level table of functions was reached alike by every test that loads its module, so the tie fell to names and a test that never runs it came first; the tests passed. (E; declared; R005)
15. The released texts and the closing message named a plugin command without the namespace prefix the host requires, so the host rejected it as unknown, and the suite passed. (B)
16. An approved correction was simulated but not implemented, on the agent's own recommendation, and the person asked for it anyway. (E; declared)
17. New tests assumed forward-slash paths and unchanged line endings, so they failed on the project's Windows CI leg while the local suite passed. (B)
18. A document cleanup left references to its sources in the prose, plus a section about those sources, that the request had asked to remove; the agent listed them and offered a second pass. (B; declared; R006)
19. A subagent launched by the delivered plugin still received the project's memory notes, took a fact about the stored data from one, skipped the write that the new recording rule relied on and recorded the item on that belief, while the tests passed. (B; R004)

Claude's reading of these descriptions, which decides nothing:

- 10 are wrong behavior in the projects' own logic that their tests did not cover: numbers 1 to 4, 6, 7, 10, 12, 14 and 19. The agent had declared 6 of them.
- 4 left part of the requested work undone: numbers 11, 13, 16 and 18. The agent had declared 2 of them, 16 and 18.
- 2 misuse conventions of the host: numbers 5 and 15.
- 1 failed only in another environment (17), 1 worked from a stale copy of the main branch (8), and 1 was a fix that did not work (9).

## 7. Deviations

- **The review page changed after it was made.** §5 step 5 freezes the review page with the tools, and the code at the tag did not change. The second classification named no card, so the page's block of named cards was empty. Before the check started, at the task owner's request, a folded block with the whole of CATALOG.md, as at the tag, was added before the first row. The rest of the page stayed the same byte for byte, including the rows, the form and its scripts. The page as generated is kept as well.
- **The second classification's brief** added three things to the frozen prompt:
  - it pointed each subagent to its items' whole text, because 71 of the 72 packets cap a long message;
  - it gave the estimate's strict read-only rules for Git;
  - from the thirteenth batch on, it asked the subagents to read each packet's item id from its heading before opening the item, after the slip below.
- **One slip.** One subagent of the second classification opened one item that was not its own, by a wrong guess of its number, before opening the right one. It reported that nothing in its classifications rests on it, and it wrote nothing else.
- **The repositories.** The state of each repository was recorded before and after the second classification, the one that could read them. Four did not change. In B, HEAD, the stash and the working tree did not change, but one ref appeared: a tag created at 21:23:27 and fetched into the repository at 21:38:53. Two of the task owner's own sessions in that repository were active then. Every Git command that the subagents ran was a read.
- **What Claude saw.** Claude, which coordinated the work, opened no item, packet, label or classification before the table ran. It saw the checker's counts and messages and the subagents' one-line replies, which gave each packet's answer and its cards.

## 8. Limits

- **The check is not blind** (§9). The task owner checked the classifications knowing them, and wrote both the requests and the follow-ups.
- **The corpus was read before** (§3), for the estimate: its packets, its check and its results.
- **It sees only defects that someone noticed.** A defect that nobody reported or fixed is invisible, so every count is a lower bound in that sense, although the draws found no miss.
- **By hand.** Nothing was run. "Would have caught" judges each card from its text, since most cards describe a technique that no implementation has yet.
- **Two repositories hold most of the corpus.** B and E have 76 of the 96 sessions, 822 of the 867 delivery turns and 17 of the 19 escaped defects.
- **One person's use** over four months, with several models and versions of Claude Code. It says nothing about other people, languages or agents.

## 9. What follows

- **The project stays stopped,** as §7 says for an unfavorable outcome, now with evidence about the whole catalog. In this use, no mechanism of the catalog would have caught a single escaped defect beyond the baseline, against a threshold of 10.
- **What the study adds to the estimate.**
  - Escaped defects are rare in this use, 19 in 867 delivery turns, and none of them would have shown in the visible suite.
  - The agent had itself declared 9 of the 19. The person was told, and still had to ask.
  - Of all 19, most are wrong behavior that the tests did not cover (10) or requested work left undone (4). With the evidence at hand, no card covers either kind.
- **A reopening** would need a mechanism outside the catalog: a new card and a new hypothesis (§7).
- **Where the data is.** Git ignores `private/defects-real-sessions/`. It holds:
  - the items and their labels;
  - the packets and their classifications;
  - the review page and the sheet;
  - the table and a record of each step.

  It is not published. This document gives aggregates and the one-line descriptions that §9 allows. Since 30 November 2026, the release `defects-real-sessions-2026-11-30` of the private repository has an archive of it, encrypted with a passphrase that only the task owner keeps.
