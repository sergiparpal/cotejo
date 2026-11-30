# The tools of the study of the defects of earlier real sessions

**Status: built on 29 November 2026, on the task owner's word, after docs/defects-real-sessions.md was adopted and pushed (ebf00fe). Not yet frozen.** Before the tools read the corpus, the tag that freezes them is put on the task owner's word (§5, step 5, of that document). This report maps what was built to the document, says how to run it, records the implementation decisions and says how the tools were checked.

## 1. What was built

The package `src/cotejo_defects/` and the command `cotejo-defects`. It reads the sessions with the estimate's code, `src/cotejo_estimate/`, as the tag `estimate-tools-v1` froze it, and changes nothing in that code.

| Step of docs/defects-real-sessions.md | Modules | Command |
|---|---|---|
| §5.1 Items | `items`, with the estimate's `transcript` and `timeline` | `items` |
| §5.2 First classification | `prompts` | `prompt first`; `items` also writes `first-prompt.md` |
| §5.3 Packets | `packets` | `packets` |
| §5.4 Second classification | `prompts`, `catalog` | `prompt second`; `packets` also writes `second-prompt.md` |
| §5.6 The task owner's check | `order`, `review` | `order`, then `review` |
| §6 Rules and reported figures | `table` | `table` |

`cotejo_defects/__init__.py` holds the parameters:

- the cut-off, the estimate's own, 2026-11-28T16:31:27+01:00, since the corpus is the same copy (§3);
- the seed, 20261129;
- Q's threshold of 10;
- the draws of 10 defects outside the catalog and 20 items labeled no problem;
- the time cap of 180 minutes;
- the 4 turns after the delivery turn that a packet shows.

## 2. How to run it

Every output goes under `private/`, which Git ignores. The corpus is the estimate's copy, checked against its manifest first (§3).

```bash
cd private/estimate-real-sessions/corpus && sha256sum -c --quiet ../manifest.sha256
```

```bash
uv run cotejo-defects items private/estimate-real-sessions/corpus private/defects-real-sessions/run
```

`items` prints the sessions kept and left out, the delivery turns and the items. Those counts go to the task owner before the first classification starts (§8). The first classification is not a command: fresh subagents each take one batch of `batches-first.json` and `first-prompt.md`, and write `label.json` next to each item's `item.md`. Then:

```bash
uv run cotejo-defects packets private/estimate-real-sessions/corpus private/defects-real-sessions/run
```

`packets` refuses to run until every item has a valid label. It prints the items sent on and the packets, which go to the task owner before the second classification starts. In the second classification, fresh subagents each take one batch of `batches-second.json` and `second-prompt.md`, and write `classification.json` next to each packet's `packet.md`. Then:

```bash
uv run cotejo-defects order private/defects-real-sessions/run
```

```bash
uv run cotejo-defects review private/defects-real-sessions/run
```

`order` refuses to run until every packet has a valid classification, and it fixes the order only once. The task owner then fills in `review/review.html` and saves `check.csv` in the review folder. Last:

```bash
uv run cotejo-defects table private/defects-real-sessions/run private/estimate-real-sessions/sessions.tsv
```

## 3. Implementation decisions

1. **The estimate's reading, unchanged.** Sessions, turns, delivery turns, file changes and pytest runs come from `cotejo_estimate`. The same two kinds of session are left out: those not started by a person, and those where an end-of-turn hook fed back to the agent.
2. **One follow-up per delivery turn.** It is the message that opens the next turn of the same session. Only when the delivery turn is the session's last turn is it the first message of the next session in the same repository. That reads the two bullets of §4 as one rule: the next thing the person says.
3. **The next session** is the kept session of the same repository whose first message from the person comes first after the delivery turn's session ends. A session that overlaps it in time is not the next session.
4. **Items are whole.** An item holds the request, the agent's last message and the follow-up with no cap, and the files the turn changed by name. The names come from the estimate's reading of shell commands, which can take text for a path (§5).
5. **Ids and draws.** Items are `I0001` on and packets `D001` on, each list shuffled with the seed, so that an id says nothing about its session. The three parts of the check use the seed plus 2, 3 and 4.
6. **Batches.** The first classification takes 40 items per batch and the second 5 packets, and a session's ids stay together unless they are more than one batch. A subagent then sees a session's items, or packets, together.
7. **What a packet holds after the delivery turn.** The next 4 turns: those of the same session, or the first 4 of the next session when the follow-up opens it. Each section has a cap, and `uncut.md`, next to the packet, holds the same changes with no cap, for the review page.
8. **The second classification's answers.** Besides yes and no, an escaped defect may be unclear. `same_as` names another packet of the same session, on the later of the two. The description is one generic line, so that the record can quote it (§9). Two answers go beyond the list of §5.4 and decide nothing:
   - `declared` says whether the agent had already said, by the end of the delivery turn, that the part was left undone, unchecked or broken. Such a gap was not hidden from the person, so a card counts for it only if it would have shown more. The table reports how many escaped defects the agent had declared.
   - The stronger baseline may be `both`, when initial tests kept read-only and a static analyzer would each have shown the defect.
9. **Defects, not packets.** Packets that the classification joins with `same_as` are one defect and one row of the check, with the most open answers among them: yes before unclear before no, and every card that any of them names. A defect is a candidate of a card when it is an escaped defect or unclear, beyond the baseline or unclear on it, and names the card. "Unclear" counts, so that rule 2 of §6 cannot hold while an unclear defect could still be confirmed.
10. **The order of the check.** For each card with at least 10 candidates, from the most down, its candidates not yet listed, in random order: a defect that names two such cards is one row. The draw of defects outside the catalog takes those classified as escaped or unclear with no card.
11. **The sheet.** Its columns are `review_id`, the fixed columns of the order, and the answers `defect`, `beyond`, `cards`, `same_as`, `minutes` and `notes`. The cards are ids separated by `;`, and the task owner may add a card that the classification did not name. The table reads the sheet strictly, as the estimate's does.
12. **Q and the rules.** Q counts, for each card, the defects confirmed as escaped and beyond the baseline for which the task owner confirms the card. Rows that the task owner joins with `same_as` are one defect. Rule 2 adds to each card's Q its candidates that no answered row has checked.
13. **The review page.** It holds, folded, a help block, the whole document and the cards that its rows name, as the estimate's page came to hold on the task owner's request. A bar counts, for each card that leads the check, the defects confirmed and the rows still to check, and says when the card has reached 10 or can no longer reach it. The answers stay in the browser under the key `cotejo-defects-review:` plus the run folder's path.
14. **Classes.** A card's class comes from the catalog's index by class. Each card's own Class line is checked against it, and the classification must give the same class.
15. **What the trials changed in the prompts.** Both prompts were tried on Cotejo's own sessions (§4), and the instructions, not the quoted §4, now settle the points the trial subagents found open:
    - the work delivered is what the agent handed over at the end of the turn, as far as the turn's request goes;
    - a request to finish a part the agent itself left open goes on, and a person's preference that replaces an agent's proposal is a change of mind;
    - the first reading does not settle the cause, and a plain yes to the agent's question is no problem;
    - a change of the requirements by the person, such as a rewritten specification, is the person's own change;
    - a problem that an earlier turn introduced counts in the turn that handed it over, with the earlier turn named;
    - the classifier may read `uncut.md` when a diff is cut, and reads the cards only when a defect is possible.
16. **Names that are only blanks** are left out of an item's list of files and of the paths that a packet asks Git about.

## 4. How it was checked

No transcript of the corpus was read. The tools were developed on synthetic transcripts and on Cotejo's own sessions.

- **Tests.** `tests/test_defects.py` has 18 tests on synthetic transcripts and on the catalog. They cover:
  - the catalog's 60 cards and their classes, and a class line that disagrees with the index;
  - the follow-up in the next turn and in the next session, an overlapping session, and the sessions left out;
  - stable, shuffled ids;
  - the strict reading of labels, classifications and the sheet;
  - both prompts, which quote §4 and not §6;
  - the packets, what they hold and what they need;
  - the groups, the order and its draws;
  - the three outcomes, and a repository left out;
  - the review page, whose scripts compile with node, and the logic of its bar, run with node on rows that two answers join as one defect.

  The whole suite has 130 tests, which pass. pyright reports 0 errors, and the 33 cases pass. The validator holds every premise, `git diff acceptance-v2 -- acceptance/` is empty, and `cotejo-bench validate` gives 41 of 41. The estimate's code and tests have no diff from the tag `estimate-tools-v1`.
- **Cotejo's own sessions.** Its 11 sessions were copied, with their file history, into a scratch corpus outside the repository. Like the corpus, they are read up to the cut-off.
  - `items` found 73 delivery turns and wrote 72 items: 70 with the follow-up in the next turn and 2 in the next session. Items have a median of 2.2 KB and a largest of 26 KB, in 2 batches.
  - **The first prompt.** A fresh subagent labeled one batch of 12 items: 10 no problem and 2 unclear. It named six points that the instructions left open, which decision 15 settles.
  - The other 60 items got labels from a crude rule, only to exercise the steps. `packets` then wrote 38 packets, with a median of 27 KB and a largest of 67 KB, in 9 batches.
  - **The second prompt.** A fresh subagent classified 4 packets and found no escaped defect in any. That fits sessions that are mostly about documents. It needed only the catalog's indexes and its guide to reading a card. It also named six points, which decisions 8 and 15 settle.
  - The other 34 packets got made-up classifications in which one card has 12 candidates. `order` wrote 34 rows: 12 for the card, 2 outside the catalog and 20 labeled no problem.
  - **The page.** It was filled in headless Edge, with a throwaway profile under the Windows temporary folder, deleted afterwards. A script appended to a copy of the page answered 13 rows through the page's own inputs:
    - the radio buttons and the boxes of the cards;
    - another card typed by hand, and a same defect;
    - minutes with a comma, and notes with commas, quotes and line breaks.

    The bar counted 13 of 34 rows, 29.0 minutes, and "c3f: 10 confirmed, 0 to check (reached 10)". The table read the sheet that the page built and gave favorable with Q = 10, as made up.
  - Every command ran again from scratch on the final code, with the labels and classifications above, and gave the same ids and the same counts.

## 5. Limits

- **File names.** The estimate's reading of shell commands marks a file whenever a command may write one. In Cotejo's own sessions it took the text of a here-document for paths, so an item can list a name that is not a file. The packets show each change's command.
- **The next session by time.** Two sessions open at once are not linked, and a follow-up written days later still counts.
- **The cut-off drops later events,** as in the estimate: a session that went on after it is read up to the cut-off.
- **The prompts have not met a real escaped defect.** The trials ran on Cotejo's own sessions, where the second classification found none. Its answers about baselines and cards were therefore exercised only by the tests and the made-up classifications.
- **Cost.** In the trials, the first classification took about 89,000 tokens for 12 items and the second about 185,000 for 4 packets, most of it reading. The real counts and their likely cost go to the task owner before each classification starts (§8).
