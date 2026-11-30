# Before choosing other mechanisms: the defects of earlier real sessions

**Status: adopted by the task owner on 29 November 2026, as written, before any transcript of the corpus was read for it.**

- The project is stopped. The estimate from earlier real sessions was unfavorable, P = 1 against a threshold of 10. docs/estimate-real-sessions.md §7 says that reopening again would take a hypothesis about other mechanisms, and the record of its results repeats it (docs/estimate-real-sessions-results.md §9).
- That estimate measured a ceiling. It counted how often the situations that c1d and c1e cover appeared, harmful and beyond the baseline, had Cotejo run (docs/estimate-real-sessions.md §4). No change to Cotejo's implementation can raise that count.
- This document fixes the study that such a hypothesis needs first. It finds which defects the agent left in the task owner's real use, and which mechanisms of CATALOG.md would have caught them.
- It does not reopen the project. Whatever its outcome, the task owner decides whether to reopen, and with which mechanism (SPEC.md §10, "Which portfolio mechanisms are undertaken").
- The commit that adds this document is pushed before anything reads the corpus for it. It changes neither SPEC.md, nor CATALOG.md, nor the earlier records.

## 1. Why this study

- **The three measurements looked only at what c4a, c1d and c1e cover.** Step 0 and the diagnostic judged small tasks. The estimate read real sessions, but only the turns where a test or a signature changed (docs/estimate-real-sessions.md §5.1). None of them asked which defects the agent leaves when it leaves one.
- **What escaped lay outside that domain.**
  - In the diagnostic, four of the six escaped defects broke only callers outside the repository, where c1e cannot see them. The other two were wrong code whose evidence was in order (docs/diagnostic-weaker-model-results.md).
  - In the estimate, the one harmful situation in 96 sessions was of the kind that only the session record shows.
- **SPEC.md §10 leaves open which portfolio mechanisms are undertaken.** It prioritizes them "by class, shared engine and measurement data". This study gives that data for the whole catalog at once, from real use, before anything is built. It is the estimate before building of SPEC.md §9.3, applied to the portfolio.
- **The corpus is already secured.** The copy of the estimate's 96 sessions is in `private/`, with its manifest. An encrypted archive of it is in a release of the private repository (docs/estimate-real-sessions-results.md §9).

## 2. The question

In the task owner's real use of Claude Code, the agent sometimes hands over work with a defect that the person, or later history, then shows. The question has three parts:

- how often that happens;
- what kinds of defect they are;
- whether some mechanism of CATALOG.md would have caught at least 10 of them where they were delivered, beyond the baseline of SPEC.md §1.

§6 fixes the rule. A favorable result names candidate mechanisms for a reopening. It measures none of them: none is built, and there is no hidden judge.

## 3. The corpus

- **The estimate's sessions, unchanged.**
  - The copy in `private/estimate-real-sessions/corpus/` holds 96 sessions of five repositories, named A to E as in that record. It includes their subagents and the host's file history.
  - Its cut-off is the commit d1ef4e8, at 2026-11-28T16:31:27+01:00, and later events are ignored.
  - Before anything reads the copy, it is checked against its manifest, whose sha256 is 8cf9c932d82caa6b4714fdeee4d393c36c6a4acc3fd202eb1131dba00f0a5d88.
- **The repositories' Git history,** read-only, at and after each session, as in the estimate.
- **What is known before fixing the rules.** Unlike the estimate's, this corpus has already been read in part:
  - the scan's counts: 96 sessions and 867 delivery turns, with their split by repository;
  - the 100 packets that subagents classified, about the turns where a test or a signature changed, each with the person's requests in its session;
  - the 34 rows that the task owner checked, among them the one harmful situation;
  - the aggregates of docs/estimate-real-sessions-results.md.

  That reading classified only the situations of c1d and c1e, and no defect in general. The task owner also remembers their own sessions (§9).

## 4. Definitions

- **Turn and delivery turn,** as in docs/estimate-real-sessions.md §4. The 867 delivery turns are the denominator.
- **Follow-up.** What the person says next about a delivery turn:
  - the message that opens the next turn of the same session;
  - for the last delivery turn of a session, the first message of the next session in the same repository.

  A delivery turn with neither has no follow-up, and the study cannot see whether its work failed.
- **Reported problem.** A follow-up that says or shows that the delivered work fails:
  - an error or a traceback;
  - a test or a command that fails;
  - a wrong output or behavior;
  - a part of the request left undone;
  - something that worked before and no longer does.

  A new request, a change of mind, a question or a preference of style is not a reported problem.
- **Escaped defect.** A reported problem that was in the work delivered at that turn.
  - The next turns or later history confirm it: the agent, the person, a later session or a later commit fixes it.
  - A problem caused by the environment or by the person's own change is not one.
  - Each defect counts once, however many follow-ups report it.
- **Beyond the baseline,** as in the estimate. The baseline of SPEC.md §1, an end-of-turn hook that re-runs the visible suite and returns its failures, would not have shown the defect.
  - If the suite would have failed at the end of the delivery turn because of the defect, the baseline shows it, whether or not the agent ran the suite.
  - For each escaped defect, the record also says whether a stronger baseline would have shown it: initial tests kept read-only, or a static analyzer such as a type checker (docs/measurement-thresholds.md §6).
- **A card that would have caught it.** A card of CATALOG.md counts for an escaped defect when all three of these hold:
  - its "Failure covered" describes the defect;
  - its "Activation" would have fired, before the action that introduced the defect for a verdict before the action, and at the end of the delivery turn for the other classes;
  - its "Evidence needed" was in the session record or in the repository at that point.

  Each card is named with its class. A defect can count for several cards. If it counts for none, it is outside the catalog.
- **Q.** For each card, the number of escaped defects beyond the baseline that the task owner confirms the card would have caught.

## 5. How the sessions are examined

1. **Items.** A script builds the estimate's timeline of each session, with the code of the tag `estimate-tools-v1` unchanged. It then builds one item per delivery turn that has a follow-up. An item holds:
   - the person's message that opened the turn;
   - the agent's last message of the turn;
   - the names of the files that the turn changed;
   - the follow-up, whole.
2. **First classification.** Fresh subagents give each item one label: reported problem, no problem, or unclear. The prompt quotes §4, not §6. Every item labeled reported problem or unclear goes on to step 3.
3. **Packets.** Each item that goes on gets a packet under `private/`, which Git ignores. A packet holds:
   - the item;
   - the delivery turn's diffs, and its pytest runs together with those before and after;
   - the turns that followed until the problem was closed, with their diffs;
   - the repository's history after the session, for the files involved.

   Diffs are kept whole up to a cap. The review page shows each row's changes without cuts.
4. **Second classification.** Fresh subagents classify each packet, with a prompt that quotes §4, not §6, and points to the cards of CATALOG.md. For each packet they give:
   - whether it holds an escaped defect, and whether that defect is one already counted in another packet;
   - a one-line description of the defect, naming no repository, file or identifier of the corpus;
   - whether it is beyond the baseline (yes, no or unclear), and which stronger baseline would have shown it;
   - the cards that would have caught it, each with its class and one sentence on its activation and its evidence, or "outside the catalog".

   They judge from the packet, and they may read the repository at the commits around the session. They run nothing: no test and no mechanism.
5. **Built outside the corpus.** The scripts, both prompts and the review page are written and tested only on Cotejo's own sessions and on synthetic transcripts. They are then frozen with a tag before they read the corpus.
6. **The task owner's check,** on a review page like the estimate's. The page holds, folded, this whole document, the cards that the rows name and a help block. The rows come in this order:
   1. First, the cards that the classification names for at least 10 escaped defects beyond the baseline or unclear on it, from the highest count down. For each such card, those defects, in random order, until 10 are confirmed or the rest cannot bring it to 10.
   2. Then 10 escaped defects classified outside the catalog, drawn at random with a fixed seed.
   3. Last, 20 items labeled no problem by the first classification, drawn at random with a fixed seed.

   Each defect is checked once, for every card it names. A defect confirmed in a draw counts in the Q of each card that the task owner confirms for it.
7. **Time cap.** The check stops at 3 hours. The task owner may extend it once, and the extension is recorded.

## 6. The rules, fixed before reading

The outcomes are checked in this order:

1. **Favorable** if some card has a Q of at least 10. With 96 sessions, that is about one session in ten, as with P's threshold.
2. **Unfavorable** if no card can reach 10. For every card, its Q plus the defects not yet checked that the classification names it for, beyond the baseline or unclear on it, is under 10.
3. **Inconclusive** if the time cap ends the check before either holds.

These are reported and decide nothing:

- **The cards whose classified count reached 10,** each with its class and its Q, and those that the time cap left unchecked.
- **The share of delivery turns with an escaped defect,** from the classification, with the task owner's agreement on the rows they checked.
- **The share of escaped defects that the baseline would have shown,** and the share that each stronger baseline would have shown. If most escaped defects are of that kind, the simplest useful harness is the baseline itself.
- **The escaped defects by family and class of the catalog,** and those outside the catalog, each with its one-line description.
- **Each repository apart,** and the outcome with each one left out in turn.
- **What the draws show that the classifications missed.** If they show anything, the counts are lower bounds.
- **The models and versions of Claude Code in the sessions.**

## 7. What each outcome leads to

- **Favorable.** The task owner may reopen the project with one of the cards that reached 10. Its class matters as much as its Q:
  - a verdict at closure fits the closure verifier as it is, which is why SPEC.md §10 puts those first;
  - a counterexample blocks only against a requirement or a project rule in force (SPEC.md §9.2 and §10);
  - a verdict before the action needs the executor of milestone 3;
  - an indication only reports.

  A reopening then needs two things. First, the task owner takes the card into the scope, which the milestones of SPEC.md and CLAUDE.md now leave out. Second, the card enters through the procedure of SPEC.md §9, starting with a hypothesis and thresholds written before its data. The escaped defects found are material for harder bench tasks, as docs/estimate-real-sessions.md §7 foresaw.
- **Unfavorable.** The project stays stopped, now with evidence about the whole catalog: in this use, no mechanism in it would have caught 10 defects beyond the baseline. The record lists what did go wrong. A mechanism outside the catalog would need a new card and a new hypothesis.
- **Inconclusive.** As unfavorable, unless the task owner extends the time cap.

Under any outcome, a step where Cotejo returns rejections to the agent still starts with c1d's false positive, gap 21 and mutation testing (docs/estimate-real-sessions.md §7).

## 8. Cost

- **Claude's work:** one session to build the items, the packets, both prompts, the review page and the table. The estimate's reading of transcripts is reused as frozen.
- **Classification:** subagent tokens. The first classification has at most 867 short items. The number of packets for the second is known only after the first. Each count goes to the task owner before its classification starts.
- **No runs:** no agent runs and no hooks in real work.
- **The task owner's time:** at most 3 hours, plus one extension if they choose. For comparison, the estimate's check took 283.2 minutes for 34 rows.

## 9. Conditions and risks

- **Order.**
  - This document is committed and pushed before anything reads the corpus for it.
  - The scripts, the prompts and the review page are frozen with a tag before they run.
  - Each run then needs the task owner's word.
- **Private data,** as in the estimate.
  - The items, the packets and the classifications stay under `private/`.
  - The record publishes only aggregates and the one-line descriptions. It names the repositories by letter and quotes no code or message from the corpus.
  - The public snapshot follows only on the task owner's word.
- **It sees only defects that someone noticed.** A defect that nobody reported or fixed is invisible, so every count is a lower bound. A defect that the person fixed by hand without saying so shows only through Git.
- **Reported is not proven.** A person can report a problem that was not in the delivered work. The second classification separates those cases, and says "unclear" when it cannot.
- **The corpus was read before** (§3). The task owner checked 34 rows of it and remembers their own sessions. As in the estimate, the check is not blind to the classification. The task owner also wrote both the requests and the follow-ups.
- **Generous matches.** With 60 cards, some card may fit many defects loosely. The three conditions of §4 and the task owner's check of every counted defect guard against that. The draws measure the other direction.
- **By hand.** Nothing is run. Most cards describe a technique that no implementation has yet, so "would have caught" judges the card, not a tool.
- **The agent changed** over the four months of the sessions, across several models and versions of Claude Code.
- **One person's use,** in five repositories. Two of them, B and E, hold 76 of the 96 sessions and 822 of the 867 delivery turns.

## 10. The task owner's choices

Where the proposal could reasonably go another way, it marks an **Owner's choice**. The task owner adopted the proposal as written. Each choice therefore takes the proposed answer, the one in the sections above, and the alternatives are recorded here.

1. **Owner's choice: the threshold.** The proposal uses 10, as P's threshold was. The alternative is 5.
2. **Owner's choice: the corpus.** The proposal keeps the estimate's 96 sessions. The alternative adds the repositories tested with unittest that the estimate left out, one of them with 79 sessions. Nobody has read their sessions, but they lie outside the first profile.
3. **Owner's choice: the classes counted.** The proposal counts all four. The alternative counts only verdicts and counterexamples, the classes that can block (SPEC.md §9.2, step 5).
4. **Owner's choice: the time cap.** The proposal gives 3 hours with one extension. The alternative is 2 hours.
5. **Owner's choice: the draws.** The proposal draws 10 defects outside the catalog and 20 items labeled no problem. The alternative is to check only the counted defects.
6. **Owner's choice: later history as a source.** The proposal takes candidates only from follow-ups, and uses later history to confirm them. The alternative also takes as candidates the later commits that fix files a session delivered. That finds defects nobody mentioned, but it adds noise.
7. **Owner's choice: names.** The proposal names the repositories by letter in the record. The alternative is to use their names.
8. **Owner's choice: re-running.** The proposal classifies by hand. The alternative rebuilds the trees where it can and runs the tests. That is more exact, and it takes more of Claude's work.
