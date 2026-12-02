# The tools of the study of card c6a on later real sessions

**Status: built on 2 December 2026, on the task owner's word, after docs/observed-outcome-later-sessions.md was adopted and pushed (91b2719), changed the same day to follow its amendment (6d0b017), and frozen with the tag `outcome-tools-v1` (cdafcf7). Changed again the same day to follow the second amendment (f85ecd9): the second classification answers whether a request-blind run would have shown each defect, and each run records the model of its subagents (decisions 18 and 19). Not yet frozen again.** Before the tools read the corpus, the tag `outcome-tools-v2` freezes them, on the task owner's word (§6, step 5, of that document). This report maps what was built to the document, says how to run it, records the implementation decisions and says how the tools were checked.

## 1. What was built

The package `src/cotejo_outcome/` and the command `cotejo-outcome`. It reads the sessions with the estimate's code, `src/cotejo_estimate/`, as the tag `estimate-tools-v1` froze it. Wherever the document does not differ from the defects study, it reuses that study's code, `src/cotejo_defects/`, as the tag `defects-tools-v1` froze it. It changes neither.

| Step of docs/observed-outcome-later-sessions.md | Modules | Command |
|---|---|---|
| §4 The count | `corpus` | `count` |
| §4 The copy at the cut-off | `corpus` | `copy` |
| §6.1 Items | `items`, with the defects study's `items` and the estimate's `transcript` and `timeline` | `items` |
| §6.2 First classification | `prompts` | `prompt first`; `items` also writes `first-prompt.md` |
| §6.3 Packets | `packets`, with the defects study's `packets` | `packets` |
| §6.4 Second classification | `prompts`, `cards`, `order` | `prompt second`; `packets` also writes `second-prompt.md` |
| §6.6 The task owner's check | `order`, `review` | `order`, then `review` |
| §7 Rules and reported figures | `table` | `table` |

`cotejo_outcome/__init__.py` holds the parameters:

- the estimate's cut-off, 2026-11-28T16:31:27+01:00, after which the corpus's sessions start (§4);
- the seed, 20261202;
- c6a's id and Q's threshold of 10;
- the corpus size of 96 session files and the date limit of 31 March 2027;
- the draws of 10 defects not named for c6a and 20 items labeled no problem;
- the time cap of 180 minutes;
- the 4 turns after the delivery turn that a packet shows, as in the defects study;
- the caps on the person's earlier messages in a packet: 3,000 characters each and 24,000 together;
- the cap on each of the agent's messages that a person's message answers: 2,000 characters, kept from its end, where a proposal or a question usually is.

The corpus's own cut-off is not a parameter. The copy records it in `corpus.json`, and the later steps read it from there.

## 2. How to run it

Every output goes under `private/`, which Git ignores. Each step runs on the task owner's word (§10).

The repositories go in a private tab-separated file, `private/observed-outcome/repositories.tsv`, with the columns `letter` and `root`. It lists the repositories that follow the rule of docs/estimate-real-sessions.md §3, and the estimate's five keep the letters A to E. The count reads only file names:

```bash
uv run cotejo-outcome count ~/.claude/projects private/observed-outcome/repositories.tsv private/estimate-real-sessions/manifest.sha256
```

It prints, by repository, the session files that are not in the estimate's copy, and says whether the corpus closes: at 96 files, or on 31 March 2027. When it closes, and on the task owner's word, the copy runs once:

```bash
uv run cotejo-outcome copy ~/.claude/projects ~/.claude/file-history private/observed-outcome/repositories.tsv private/estimate-real-sessions/manifest.sha256 private/observed-outcome/copy
```

It prints the cut-off, the sessions copied by repository, those left out and why, the files, and the manifest's sha256. Before anything reads the copy, the copy is checked against its manifest:

```bash
cd private/observed-outcome/copy/corpus && sha256sum -c --quiet ../manifest.sha256
```

```bash
uv run cotejo-outcome items private/observed-outcome/copy/corpus private/observed-outcome/run
```

`items` prints the sessions kept and left out, the delivery turns and the items. Those counts go to the task owner before the first classification starts (§9). The first classification is not a command: fresh subagents each take one batch of `batches-first.json` and `first-prompt.md`, and write `label.json` next to each item's `item.md`. Then:

```bash
uv run cotejo-outcome packets private/observed-outcome/copy/corpus private/observed-outcome/run
```

`packets` refuses to run until every item has a valid label. It prints the items sent on and the packets, which go to the task owner before the second classification starts. In the second classification, fresh subagents each take one batch of `batches-second.json` and `second-prompt.md`, and write `classification.json` next to each packet's `packet.md`. Then:

```bash
uv run cotejo-outcome order private/observed-outcome/run
```

```bash
uv run cotejo-outcome review private/observed-outcome/run
```

`order` refuses to run until every packet has a valid classification, and it fixes the order only once. The task owner then fills in `review/review.html` and saves `check.csv` in the review folder. Last:

```bash
uv run cotejo-outcome table private/observed-outcome/run private/observed-outcome/copy/sessions.tsv
```

**The classifiers' model.** The document asks that both classifications run on the model that tried the tools, where the host still offers it (§6, after step 7). Each classification therefore follows three steps:

1. **Before it starts,** the coordinating session tells the task owner which model its subagents will run on. A subagent runs on the coordinating session's model unless the host's settings or the launch name another one. If that model is not `claude-opus-5-5`, the task owner decides whether to go on.
2. **Once the first subagent has written its first message,** the coordinating session reads the model from that subagent's transcript. If it is not the one it stated, it stops the classification and tells the task owner.
3. **The run's record** names the model of every subagent under the key `models`. It reads them from the `message.model` field of the assistant messages in their transcripts, which the host keeps in the coordinating session's `subagents/` folder.

## 3. Implementation decisions

1. **A new package; the earlier code unchanged.** `cotejo_outcome` imports what it reuses from `cotejo_estimate` and `cotejo_defects`, and it writes anew only what the document changes. The main branch therefore still reproduces both earlier studies. A test checks that `src/cotejo_estimate` and `src/cotejo_defects` have no diff from their tags.
2. **The count.** The host keeps the sessions started in a folder under `~/.claude/projects`, named after the folder's path with every character other than a letter or a digit turned into `-`. For each repository's root, the count lists the `.jsonl` names there and leaves out those in the estimate's copy, as the names in its manifest give them. It reads no transcript, so it also counts sessions that the copy or the exclusions will leave out: §4 counts "before the exclusions".
3. **The copy,** as the estimate's private script made it.
   - It reads the first `cwd` and the first `timestamp` of every transcript under `~/.claude/projects`.
   - It keeps a session when its first `cwd` is a root of the repositories file, its first timestamp comes after the estimate's cut-off and before the copy's, and it is not in the estimate's copy.
   - It copies the transcript, the subagents' folder and the host's file history. It refuses links and files that are not regular, and it makes the files read-only (0400) and the copy's folder private (0700).
   - It writes the manifest; `sessions.tsv`, which gives each session its letter for the table; and `corpus.json`, with the cut-off, what it left out and why, and the manifest's sha256.
   - A file that changed while it was copied is counted. The copy is the corpus.
4. **The cut-off** is the moment the copy starts. The later steps read it from `corpus.json`, and they read the sessions with the estimate's code up to it, so later events are ignored. A session whose first event comes before the estimate's cut-off stops `items`: it belongs to the estimate's corpus.
5. **Items, as in the defects study.** The follow-up, the next session, whole items and batches of 40 are that study's, with this study's seed. Items are `I0001` on and packets `P001` on, so that a packet id is never taken for one of the defects study's `D` packets. As the amendment asks (§6, step 1), each item also holds, before the opening message, the agent's last message before the turn, which the opening message may answer, with the cap above. For a session's first turn, the item says that there is none.
6. **The observable label.** `label.json` has a fourth key, `observable`: yes, no or unclear. It is judged on the opening message, read with the agent's message before the turn, and it sends nothing on. The table reports it, and the task owner checks it on the rows drawn from the items labeled no problem.
7. **The earlier messages.** A packet is the defects study's packet with one more section, after the item and before the delivery turn, as the amendment asks (§6, step 3).
   - It holds the person's messages that opened the earlier turns of the session, oldest first, each after the agent's last message before it. Last comes the agent's message before the delivery turn, which the item's opening message may answer.
   - Each of the person's messages has a cap of 3,000 characters, and each of the agent's 2,000, kept from its end. All of them together have 24,000.
   - The agent's message before the delivery turn always goes in. Then the pairs go in from the latest back, while they fit, and the packet says how many were left out. `packet.json` records how many of the person's messages it shows and how many it leaves out.
8. **c6a among the cards.** The classification names c6a in `cards` like any card, with the class `counterexample`, and the order, the sheet and the table count it like one. Its card is read from §3 of the adopted document, whose Class line must say Counterexample. The catalog's 60 cards are read as the defects study reads them.
9. **c6a's observation.** The classification adds two answers:
   - `observation_kind`: `command`, `page`, `api`, `document`, `external state`, or `none` when no observation follows from the requests;
   - `observation`: the observation that c6a would have made, or why none follows.

   Both are required when the packet may hold a defect, and they are `n/a` and empty when it does not. A classification that names c6a with the kind `none` is refused.
10. **A gap the agent declared.** For the catalog's cards, the defects study's rule stays: a declared gap counts for a card only if the card would have shown more than the agent said. For c6a, a declared gap counts when its three conditions hold, since §7 counts every escaped defect in c6a's Q and reports the undeclared ones apart (§11, choice 3).
11. **What the prompts quote.** Both quote §4 of docs/defects-real-sessions.md and §5 of the adopted document. The second also quotes the whole of §3, with c6a's card and the nearest cards. Neither quotes the rules (§7) or what each outcome leads to (§8). The second tells the classifier not to read the rest of the documents or the earlier records, so that the rules and the earlier defects stay out of the classification.
12. **The defects study's run-time additions, now in the prompt.** That study's record lists three additions made at run time to its frozen prompt (docs/defects-real-sessions-results.md §7). The second prompt now holds all three:
    - the item's whole text, read from its folder;
    - read-only Git commands only, named one by one, with `--no-optional-locks`;
    - the item id, read from the packet's heading.
13. **The order of the check.**
    1. First, every candidate of c6a, in random order.
    2. Then, for each card of the catalog with at least 10 candidates, its candidates not yet listed.
    3. Then up to 10 defects not named for c6a, drawn from those classified as escaped or unclear and not yet listed.
    4. Last, 20 items labeled no problem.

    A candidate is an escaped defect, or an unclear one, beyond the baseline or unclear on it, as in the defects study. The shuffles and draws use the seed plus 2, 3 and 4.
14. **The sheet.** Its columns are the defects study's, plus `classified_observable` among the fixed ones and `observable` among the answers. The table reads it strictly: only a no-problem row answers `observable`, and that row must answer it once the row is answered.
15. **Q and the rules.** Q counts each card as in the defects study. The outcome looks at c6a alone, and the Q of every other card is reported. c6a's Q among the undeclared defects uses the classification's `declared` answer. The kind of each confirmed catch comes from its group's observation.
16. **The review page.** It is the defects study's page with this study's parts.
    - Folded, it holds the help block, the whole adopted document, the definitions that this study keeps from the defects study, c6a's card and the catalog's cards that the rows name.
    - Every row has a box for c6a, and each no-problem row a choice for the observable label.
    - The bar counts c6a first.
    - The answers stay in the browser under the key `cotejo-outcome-review:` plus the run folder's path.
17. **What the trials changed in the prompts.** Both prompts were tried on Cotejo's own sessions (§4). The instructions, not the quoted definitions, now settle the points that the trial subagents found open:
    - most of the person's messages approve a proposal of the agent, which the first round did not show. That was the task owner's to settle, and the amendment of 6d0b017 settled it: items and packets now show the agent's messages that the person's messages answer, and the prompts read a go-ahead with the proposal it accepts;
    - a go-ahead's observable label is unclear only when neither it nor the proposal says what is asked for, and an accepted proposal to push, tag, publish, release or merge asks for an external state;
    - a request for a document that is handed over, such as a plan saved as a file, asks for a delivered document, while a plan given only in the conversation does not;
    - in an item's folder, the second classification reads only `item.md`, not the first reading in `label.json`;
    - a message may accept an older proposal of the agent, not only the message just before it. When the classifier cannot tell what a message accepts, it does not name c6a for an outcome that rests on it, and says so;
    - the delivered version is the repository's working tree at the end of the delivery turn, with the files that Git ignores as the session left them. An observation may read them and changes nothing. This reads "the delivered version" of the card, which does not say whether ignored files belong to it;
    - the observable label belongs to the first reading, and the second classification does not give it;
    - the ban on reading the earlier records names Cotejo's own `docs/` folder, so that a repository under examination keeps its own documents readable;
    - a follow-up that gives the permission the agent said it was waiting for, to take a step such as a commit or a push, is no problem, while one that asks for a step the agent left undone without saying so is at least unclear;
    - a request to run a command or a step asks for what the command shows or writes, so its observable label is yes.
18. **The request-blind answer,** as the second amendment asks (§5 and §6, step 4, of the document).
    - The second prompt asks it after the baseline, and `classification.json` has a twelfth key, `request_blind`: yes, no or unclear, and `n/a` exactly when the packet holds no escaped defect. The check refuses any other answer. It also refuses a classification written for `outcome-tools-v1`, which lacks the key.
    - The prompt asks for a judgment, not a run. Only a failure counts for it: an exception trace, a non-zero exit status, an error page or answer, or a run that never ends. A wrong result that runs without one is `no`, because only a reading of the request tells it apart.
    - A group of packets with the same defect answers yes if any of them does, then unclear, then no. The record then never credits c6a with a catch that one of the group's packets gives to the request-blind run.
    - The table reports two figures from the classification:
      - the answers of the escaped defects;
      - the answers of c6a's confirmed catches. Each catch is counted once, as Q counts it, with the most open answer of its rows. A catch whose rows hold no packet, as a drawn item has none, is "not classified", so these answers add up to c6a's Q.
    - Each escaped defect's line in the table also gives its answer.
    - The order, the review page and the sheet do not change, since the task owner does not check the answer (§11, choice 10, of the document).
    - Both prompts quote §5, so both quote the new definitions. The first prompt changes only in that quote.
19. **The classifiers' model.** The four trial subagents of §4 ran on `claude-opus-5-5`. Every assistant message in their transcripts, in the trial session's `subagents/` folder, names that model. The tools do not launch the subagents, so they neither read nor check the model. §2 says how each classification states it, checks it and records it.

## 4. How it was checked

No transcript of the corpus was read. The tools were developed on synthetic transcripts and on Cotejo's own sessions.

- **Tests.** `tests/test_outcome.py` has 26 tests on synthetic data, on the catalog and on the adopted document. They cover:
  - that the earlier studies' code has no diff from its tags;
  - the 61 cards, c6a's class, and a document whose Class line for c6a is wrong;
  - the count, which reads names, and its two ways of closing; the repositories file;
  - the copy: which sessions it keeps and why it leaves out the others, the manifest, the modes, `corpus.json`, and a second copy refused;
  - the cut-off read from `corpus.json`, the events after it, and a session that starts before the estimate's cut-off;
  - stable ids, the sessions left out, and the strict reading of labels, classifications and the sheet;
  - both prompts, which quote the definitions and not the rules;
  - the agent's message that an opening message answers, in the items, and the pairs of messages in the packets, with their caps;
  - the groups, the order and its four parts, and the order rebuilt the same;
  - the request-blind answer: its check, the join of a group's answers, the table's two figures, and a catch found only in a drawn item;
  - the three outcomes, decided by c6a alone, and a repository left out;
  - the task owner's observable answers;
  - the review page, whose scripts compile with node, and the logic of its bar, run with node.

  The whole suite has 156 tests, which pass. pyright reports 0 errors. The acceptance validator holds every premise, `git diff acceptance-v2 -- acceptance/` is empty, and `cotejo-bench validate` gives 41 of 41. The estimate's and the defects study's code and tests have no diff from their tags.
- **Cotejo's own sessions.** Its project folder was linked alone into a scratch folder outside the repository, so that no other repository's transcript was opened.
  - `count` found 15 session files, none in the estimate's copy. `copy` kept the 5 that started after the estimate's cut-off: 414 files and 79.5 MB, which matched their manifest. It left out the 10 that started before. Read up to the copy's cut-off, the 5 sessions have 29 delivery turns. `items` wrote 28 items, 1 with the follow-up in the next session, in 1 batch.
  - **First round, before the amendment.** A fresh subagent labeled the whole batch of 28 items with the first prompt: all no problem, with the observable label yes for 10, no for 2 and unclear for 16. Four items were then sent on by a crude rule, only to exercise the steps. `packets` wrote 4 packets, with a median of 36 KB and a largest of 65 KB. Another fresh subagent classified them with the second prompt and found no escaped defect: each follow-up only approved the agent's closing question. It found that most of the person's messages approve a proposal that the packet did not show, which led to the amendment (decision 17).
  - **Second round, after the amendment.**
    - `items` rebuilt the 28 items, now each with the agent's message before the turn. In 9 of them that message was cut from its start.
    - A fresh subagent labeled them: 27 no problem and 1 unclear, with the observable label yes for 24, no for 2 and unclear for 2.
    - The same crude rule sent 4 items on. Their packets, now with the agent's messages, have a median of 58 KB and a largest of 89 KB.
    - A fresh subagent classified them and found no escaped defect. Reading each of the person's messages with the agent's message that it answers, it could say what each request asked for, in one case only from an older proposal. It ran only read-only Git commands, with `--no-optional-locks`.
    - Decision 17 settles the points that both subagents raised. The clarifications made after this round were not tried again.
  - **The page,** with the first round's code, which differs from the final code only in what items and packets hold. A second scratch run sent 16 items on by the same crude rule, and gave the 16 packets made-up classifications: 12 name c6a, and two of those are the same defect. `order` wrote 25 rows: 11 for c6a, 2 not named for c6a and 12 labeled no problem. The page was filled in headless Edge, with a throwaway folder under the Windows temporary folder, deleted afterwards. A script appended to a copy of the page answered 15 rows through the page's own inputs:
    - the radio buttons, the box of c6a and the observable choice;
    - another card typed by hand, and a same defect;
    - minutes with a comma, and notes with commas, quotes and a line break.

    The bar counted 15 of 25 rows, 25.0 minutes, and "c6a: 10 confirmed, 0 to check (reached 10)". The table refused the sheet that the page built, because one no-problem row was answered without its observable label. With that answer added, it gave favorable with c6a's Q = 10, as made up, and Q = 1 for the card typed by hand.
- **After the second amendment.** No new trial ran. The trials' packets hold no escaped defect, so the new answer would be `n/a` in all of them and would exercise nothing. The tests cover it with made-up classifications. These were run again after the change, with the results given above:
  - the whole suite and pyright;
  - the acceptance validator, and the diff of `acceptance/` from `acceptance-v2`;
  - `cotejo-bench validate`;
  - the diffs of the earlier studies' code from their tags.

## 5. Limits

- **Approvals.** A request is often a proposal of the agent that the person accepted. As the amended document says (§10), a misreading that the task owner approved is then the request, and c6a cannot catch it. A message may also accept an older proposal whose text a cap cut. Then the classifier does not name c6a.
- **The count is a proxy.** It counts names, not the sessions that the copy keeps. A session whose first `cwd` is not the root, or that started before the estimate's cut-off without being in its copy, is counted and not copied. The copy prints both numbers.
- **The copy reads the first lines of every transcript** under the host's folder, to find each session's root and start, as the estimate's copy did. It reads nothing else.
- **File names, the next session by time, and the cut-off,** as in the defects study (docs/defects-tools.md §5).
- **The observable label** approximates c6a's activation from the opening message, read with the agent's message before it. In the trials it was unclear for 2 of 28 items, against 16 of 28 before the amendment.
- **The prompts have not met a real escaped defect.** The trials ran on Cotejo's own sessions. The answers about c6a, its observation, the baselines, the request-blind run and the cards were therefore exercised by the tests and by the made-up classifications.
- **The request-blind run is judged, not run.** Like c6a's observation, it is what a reading of the packet and of the repository says such a run would have shown.
- **Cost.** In the trials, the first classification took about 150,000 tokens for 28 items in the first round and 163,000 in the second. The second classification took about 146,000 and 168,000 for 4 packets, most of it reading. The real counts and their likely cost go to the task owner before each classification starts (§9).
