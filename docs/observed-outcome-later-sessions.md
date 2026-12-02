# Reopening: a card that observes the requested outcome, judged on later real sessions

**Status: adopted by the task owner on 2 December 2026, as written, before any transcript of the corpus was read for it. Amended by the task owner the same day, also before any transcript of the corpus was read: a message that answers a proposal or a question of the agent asks for what it accepts or chooses (§5, §6 and §11, choice 9). Amended again the same day, still before any transcript of the corpus was read: the record reports what a request-blind run would have shown, and both classifications run on the model that tried the tools where the host offers it (§5 to §10, and §11, choices 10 and 11).**

- On 2 December 2026 the task owner decided to continue. The study of the defects of earlier real sessions was unfavorable: no card of CATALOG.md would have caught any of the 19 escaped defects that it found. Its record says that a reopening would need a mechanism outside the catalog, with a new card and a new hypothesis (docs/defects-real-sessions-results.md §9). This document fixes both.
- The card, c6a, observes the outcome that the person asked for where the person would observe it. It joins two of the three ideas that docs/external-analysis-notes.md §5 finds new relative to the catalog.
- c6a was designed after reading those 19 defects, so it is judged only on sessions recorded after the earlier cut-off (docs/external-analysis-notes.md §4).
- Like the estimate and the defects study, this study measures a ceiling by hand. Nothing is built into Cotejo, and nothing runs in real work.
- The commit that adds this document is pushed before anything reads the new sessions. It changes neither SPEC.md, nor CATALOG.md, nor the earlier records.

## 1. Why this card

- **What escaped lies in the outcome, not in the evidence.** All 19 escaped defects were beyond the baseline, and none fell inside a card of the catalog. By Claude's reading, which decides nothing, 10 are wrong behavior that the tests did not cover, 4 left requested work undone, 2 misuse the host's conventions and 3 are single cases (docs/defects-real-sessions-results.md §6). c4a, c1d and c1e examine the freshness and the integrity of the evidence, and SPEC.md §1 already says that Cotejo cannot establish that a fix is correct (docs/external-analysis-notes.md §1).
- **The threshold calls for a cross-cutting card.** In a corpus like the earlier one, a card reaches a Q of 10 only by catching more than half of the escaped defects. There, only the wrong logic held 10, and no card covered any of them; the other shapes held 1 to 4 each. Short of one card for all the wrong logic, only a mechanism that cuts across the shapes could add up enough (docs/external-analysis-notes.md §2).
- **The cross-cutting line fits SPEC.md as a counterexample.** Observing the requested outcome from outside the code, through the product's entry point or in an end state outside the repository, would break SPEC.md §1 as a verdict. As a counterexample it fits §4.2: a case that anyone can replay, decided by a requirement or, without one, put to the task owner (docs/external-analysis-notes.md §3).
- **New data is accumulating.** The task owner keeps working in the repositories of the earlier corpus. Claude Code on the task owner's machine keeps sessions for ten years, so none is lost while the corpus grows.
- **Real sessions, not bench tasks.** Harder bench tasks built from the 19 defects would share the card's bias, since both would come from the same defects.
- **SPEC.md §9.3 asks for this first.** Before building, closures of earlier real sessions are classified by hand for a first estimate. This study is that estimate for c6a.

## 2. The hypothesis

In the task owner's real use of Claude Code on Python repositories tested with pytest, after the earlier cut-off, the agent often enough delivers work with an escaped defect, beyond the baseline, that c6a would have shown at the end of the delivery turn. §7 says what "often enough" means.

A favorable result is a reason to build c6a and measure it in observation mode, not a measure of it.

## 3. The card

c6a is a new identifier, outside the five batches of ideas that CATALOG.md comes from. The card follows the catalog's format. It enters CATALOG.md only if the task owner decides so after a favorable result (§8).

### c6a · Observe the requested outcome

*Black-box acceptance check* · **Automatic** · Proposed, outside the catalog

**Failure covered.** The agent delivers work whose outcome, seen where the person would see it, is not what the person asked for, while the tests pass. *Unobserved outcome:* the LLM checks its change through tests and through its own reading of the code. It does not look at the result the way the person will: it does not run the command it changed, open the page or look for the release it was asked to publish.

**How the technique applies.** Black-box acceptance testing checks a product through its external interface, against what was asked of it, without reading its code. At the end of a delivery turn, a checker that sees neither the agent's reasoning nor its claims reads the person's requests, with the proposals of the agent that they accept, and the delivered version. It lists the requested outcomes that can be observed from outside the code:

- what a command prints or writes;
- what a page shows;
- what an API answers;
- what a delivered document says;
- an end state outside the repository, such as a tag, a published release or a merged branch.

For each one it plans an observation through an entry point that the repository declares or documents. The closure verifier runs the observation on an isolated copy of the delivered version, or reads the external state without changing it, and the result is compared with the request. A difference becomes a case that a deterministic replay shows again: the action, what was observed and what the request asks for. An LLM may plan the observations; the replay establishes the case.

- **Activation.** At the end of a delivery turn whose requests name an outcome that can be observed from outside the code.
- **Evidence needed.** The person's requests in the session, with the proposals of the agent that they accept, the delivered version, an entry point that the repository declares or documents, and read access to the external state that a request names.
- **Expected result.** Observe each requested outcome where the person would observe it, and show each difference as a case that can be replayed.
- **Class.** Counterexample. It exhibits an action and the result observed on the delivered version, which differs from what a request asks for. Whether the difference is a defect depends on a requirement.
- **Decision and limit.** It blocks only against a requirement or a project rule in force. Otherwise the case is a question for the task owner, asked only if the request does not already settle it.
  - The observation follows from the requests and the delivered version, never from what the agent says it did.
  - What needs another platform, a secret that the session did not have or a change to a shared system is not observed, and the report says so.
  - An outcome that no request makes observable, such as an internal refactoring, does not activate it.
  - In the first profile it observes the commands and scripts that the repository declares, the delivered documents and the state of the Git remote. A page or a service needs an adapter, declared per profile.

**Worked example.** The person asks for a `--json` option on a `report` command. The agent adds the option, and its tests call the function that builds the report, which pass. Run on a copy of the delivered version, `report --json` prints the same table as before, because the option is parsed but never passed on. The case shows the command, its output and the line of the request.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | `report --json` prints the old table, and the case shows the command, its output and the request. |
| Legitimate case | The request asks only for an internal change, so nothing can be observed from outside and the card does not activate. |
| Insufficient evidence | The command needs a credential that the session did not have, so the outcome is reported as unobserved. |

**Origin.** Proposed on 2 December 2026, from docs/external-analysis-notes.md §3 and §5, after reading the escaped defects of docs/defects-real-sessions-results.md §6.

- It joins two of the three ideas that the notes find new relative to the catalog: running the product through its entry point, and checking end states outside the repository.
- The third idea, reporting the result per platform, is left out. It concerned one case in 867 delivery turns, and the first profile is a local repository.
- Its technique comes from software testing, not from classical AI like the catalog's.

**The nearest cards.**

- c2j reproduces a reported failure before and after a fix. c6a observes any requested outcome, a new feature or an end state as much as a fix, and needs no failure.
- c2k looks for an input on which two readings of a requirement differ. c6a observes the delivered version against the reading that the request states. Telling two readings apart remains c2k's.
- c1l names what no check executed, and c3k lists what the agent deferred. c6a ignores what the agent says, and it observes the product.

## 4. The corpus

- **Repositories.** Those that follow the rule of docs/estimate-real-sessions.md §3 at the cut-off below, with the same three kinds left out:
  - Cotejo itself and its public copy;
  - repositories whose own settings define an end-of-turn hook that can return feedback to the agent;
  - repositories whose declared test command is not pytest.

  The estimate's five repositories keep their letters, A to E. Any other one gets the next letter.
- **Sessions.** The corpus has every Claude Code session recorded in those repositories that meets two conditions:
  - it is not in the estimate's copy;
  - its first event comes after that copy's cut-off, 2026-11-28T16:31:27+01:00.

  It includes the transcripts of the sessions' subagents and the host's file history. The same two kinds as in the estimate are left out: sessions not started by a person, and sessions where an end-of-turn hook blocked the end of a turn or returned feedback to the agent.
- **Cut-off.** The corpus closes on whichever of these comes first:
  - a count of session files, made on the task owner's word, finds at least 96 in those repositories that are not in the estimate's copy, before the exclusions above. 96 is the size of the earlier corpus. The count reads only file names, so nothing reads the sessions to count them.
  - 31 March 2027.

  At the cut-off, the transcripts and the file history are copied into `private/` with a manifest, and later events are ignored. The record of the results gives the manifest's own sha256, so the corpus cannot change afterwards.
- **What is known before fixing the rules.**
  - On 2 December 2026 Claude compared the names of the session files in the estimate's five repositories with its copy. 17 are not in it, 10 in B and 7 in E, last written between 29 November and 1 December 2026.
  - No other repository was looked at, and no transcript among them was opened.
  - The task owner remembers their own sessions, as before.

## 5. Definitions

- **As in the defects study.** These terms mean what docs/defects-real-sessions.md §4 says: turn, delivery turn, follow-up, reported problem, escaped defect, beyond the baseline, the stronger baselines, a card that would have caught it and Q. The delivery turns of the new corpus are the denominator.
- **At the end of the delivery turn.** For every card, its activation and its evidence are judged with what the session record and the repository held at the end of the delivery turn. The follow-up and later history confirm the defect. They never choose the check.
- **A request.** What the person's messages ask for. A message that answers a proposal or a question of the agent, as a plain yes does, asks for what it accepts or chooses. What the agent says it did or found is never a request.
- **c6a would have caught it** when the three conditions of the defects study hold. For c6a they read:
  - **Failure covered:** the card describes the defect. An outcome observed from outside the code differs from what the person asked for.
  - **Activation:** it would have fired. By the end of the delivery turn, the person's messages in the session had asked for that outcome.
  - **Evidence needed:** it was within reach. An observation would have shown the defect at the end of the delivery turn, and that observation follows from those messages and the delivered version, planned without the follow-up. It goes through an entry point that the repository declares or documents, or it reads an external state that a request names. It needs no other platform, no secret that the session did not have and no change to a shared system.
- **Declared.** By the end of the delivery turn, the agent had said that the part was left undone, unchecked or broken, as in the defects study's record.
- **A request-blind run.** A check that needs no request. At the end of the delivery turn, on the delivered version, it exercises the entry points that the repository declares or documents, as the repository documents them. It flags each one that fails:
  - an exception trace;
  - a non-zero exit status;
  - an error page or answer;
  - a run that never ends.

  It reads neither the person's messages nor the agent's, and it reads no external state. It has the limits of c6a's evidence: no other platform, no secret that the session did not have and no change to a shared system. It is c6a without the requests: the same entry points, with a failure in place of a comparison with a request.
- **A request-blind run would have shown it** when one of those entry points, exercised that way at the end of the delivery turn, would have failed because of the defect. It is reported apart from the stronger baselines of the defects study, which do not change.
- **Observable outcome.** A turn's opening message asks for an observable outcome when it asks for something that a command, a page, an API, a delivered document or an external state would show. It approximates c6a's activation from the opening message alone, read with the agent's message that it answers.

## 6. How the sessions are examined

The steps are those of docs/defects-real-sessions.md §5, on the new corpus, with these differences:

1. **Items,** as before, with one more part: the agent's last message before the turn, which the opening message may answer. The estimate's code reads the sessions as the tag `estimate-tools-v1` froze it.
2. **First classification,** as before, with one more label per item: whether the turn's opening message asks for an observable outcome (yes, no or unclear). That label sends nothing on: as before, only "reported problem" and "unclear" do.
3. **Packets,** as before. Each packet also holds the person's earlier messages in the session, each after the agent's message that it answers, so that c6a's activation can be judged.
4. **Second classification,** as before, with c6a's card from §3 next to the cards of CATALOG.md. For c6a, each classification also gives one of two things:
   - the observation that c6a would have made: the entry point or the external state, the action, and the result that the request asks for;
   - or why no observation follows from the requests.

   For each packet that holds an escaped defect, or might, the classification also says whether a request-blind run would have shown it: yes, no or unclear. It says so whether or not it names c6a.
5. **Built outside the corpus.** The defects study's tools change only where this document differs from that study: the window of sessions, c6a, the new label and question, the request-blind answer, the order of the check and a new seed. They are written and tested only on Cotejo's own sessions and on synthetic transcripts, and they are frozen with a tag before they read the corpus.
6. **The task owner's check,** on a review page like the defects study's. The page holds, folded, this whole document, c6a's card, the cards that the rows name and a help block. The rows come in this order:
   1. First, the escaped defects that the classification names for c6a, beyond the baseline or unclear on it, in random order, until 10 are confirmed or the rest cannot bring c6a to 10.
   2. Then, as in the defects study, the defects of any card of the catalog that the classification names for at least 10.
   3. Then up to 10 escaped defects that the classification does not name for c6a, drawn at random with a fixed seed.
   4. Last, 20 items labeled no problem, drawn at random with a fixed seed. The task owner also checks their observable-outcome label.

   Each defect is checked once, for c6a and for every card that it names.
7. **Time cap.** The check stops at 3 hours. The task owner may extend it once, and the extension is recorded.

**The classifiers' model.** The tools were tried on 2 December 2026 with `claude-opus-5-5`, the model that the four trial subagents' transcripts record. Both classifications run on that model where the host still offers it. Before each classification starts, the task owner hears which model its subagents will run on. If it is another one, the task owner decides whether to go on. Each run's record names the model of its subagents, as their transcripts record it.

## 7. The rules, fixed before reading

The outcomes are checked in this order:

1. **Favorable** if c6a's Q is at least 10. That is the minimum count of docs/measurement-thresholds.md §5, as in both earlier studies. With 96 sessions it is about one session in ten. At the earlier rate, 19 escaped defects in 96 sessions, it means catching more than half.
2. **Unfavorable** if c6a cannot reach 10: its Q, plus the escaped defects not yet checked that the classification names it for, beyond the baseline or unclear on it, is under 10.
3. **Inconclusive** if the time cap ends the check before either holds.

These are reported and decide nothing:

- **The share of delivery turns with an escaped defect,** from the classification, next to the earlier 19/867, with the task owner's agreement on the rows they checked.
- **c6a's Q among the escaped defects that the agent had not declared.** The person already had the warning for the declared ones.
- **The kind of observation behind each defect that c6a catches:** a command, a page, an API, a document or an external state.
- **The share of delivery turns whose opening message asks for an observable outcome,** from the first classification. It says how often c6a would run.
- **The Q of each card of the catalog that the classification names,** with its class.
- **The share of escaped defects that the baseline would have shown,** and the share for each stronger baseline.
- **What a request-blind run would have shown,** from the classification: the share of escaped defects that it would have shown, and how many of c6a's confirmed catches it would also have shown. The catches that it would not have shown are what c6a adds over a check that needs no request.
- **Each repository apart,** and the outcome with each one left out in turn.
- **What the draws show that the classifications missed.** If they show anything, the counts are lower bounds.
- **The models and versions of Claude Code in the sessions.**
- **The model of the subagents that classified,** next to the model that tried the tools.

## 8. What each outcome leads to

- **Favorable.** The task owner may take c6a into the scope and into CATALOG.md (SPEC.md §10, "Which portfolio mechanisms are undertaken"). A favorable result bounds c6a's catches from above. It measures neither its false alarms nor its cost. The next step is fixed in writing before its data, through the procedure of SPEC.md §9.2:
  - c6a is built in observation mode, so that its cases go only to the report;
  - on held-out tasks or in real work, the step measures the defects that c6a shows, the correct work it would flag, its cost per delivery turn and the task owner's minutes, against thresholds fixed beforehand;
  - the step weighs c6a against a request-blind run, which needs neither the requests nor an LLM. Where the classification says that such a run would also have shown c6a's catches, the cheaper check may be enough;
  - the comparison of three conditions in docs/external-analysis-notes.md §4 is one form of that step.

  As a counterexample, c6a blocks only once the task owner records requirements or project rules (SPEC.md §10). A step where Cotejo returns rejections to the agent still starts with c1d's false positive, gap 21 and mutation testing (docs/estimate-real-sessions.md §7).
- **Unfavorable.** The project stays stopped. In this use, neither the catalog nor this cross-cutting card would have caught 10 escaped defects beyond the baseline. The record lists what went wrong.
- **Inconclusive.** As unfavorable, unless the task owner extends the time cap.

## 9. Cost

- **Claude's work:** one session to change the tools and freeze them, and one more to follow the second amendment and freeze them again, both before the corpus closes. Then the runs, each on the task owner's word.
- **Waiting:** until the corpus closes (§4).
- **Classification:** subagent tokens. For 867 delivery turns, the defects study used 7,646,380: 3,457,355 in the first classification and 4,189,025 in the second. Each count goes to the task owner before its classification starts.
- **No runs:** no agent runs and no hooks in real work. Nothing observes any product.
- **The task owner's time:** at most 3 hours, plus one extension if they choose. The defects study's check took 114.4 minutes for 30 rows.

## 10. Conditions and risks

- **Order.**
  - This document is committed and pushed before anything reads the new sessions.
  - The tools are frozen with a tag before they read the copy.
  - Each run needs the task owner's word.
- **Designed after the defects.** c6a was written after reading the 19 escaped defects of the earlier corpus, and those defects would flatter it. That is why it is judged only on new sessions, and why this document gives no count of it on the earlier corpus.
- **The task owner knows the card while the sessions are recorded.** The task owner keeps working as usual. A hook or a standing instruction that makes the agent observe its own outcomes would lower what c6a can add. If one is added, the record says from when.
- **Hindsight.** Knowing the defect makes the right observation look obvious. Two things guard against that: the condition that the observation follows from the requests, planned without the follow-up, and the task owner's check of every counted defect. The draws measure the other direction.
- **Approvals.** Most of the task owner's messages approve a proposal of the agent, which then counts as the request (§5). A proposal carries the agent's reading of what was asked. A misreading that the task owner approved is therefore the request, and c6a cannot catch it.
- **By hand.** Nothing is observed. "Would have shown it" judges what the observation would have found, so a favorable result is a ceiling. The request-blind run is judged the same way.
- **It sees only defects that someone noticed,** so every count is a lower bound. Reported is not proven either, and the second classification separates those cases.
- **Private data,** as in the earlier studies.
  - The items, the packets and the classifications stay under `private/`.
  - The record gives only aggregates and the one-line descriptions. It names the repositories by letter and quotes nothing from the corpus.
  - The public snapshot follows only on the task owner's word.
- **One person's use, in few repositories.** In the earlier corpus, B and E held 76 of the 96 sessions. The 17 new session files counted on 2 December 2026 are all in B and E.
- **The agent changes** with the models and versions of Claude Code.
- **So do the classifiers.** The prompts were tried with one model, and the classifications may run months later. A model can read the same frozen prompt differently. §6 therefore keeps the trials' model where the host offers it, and the record names it.
- **A smaller corpus.** If the date limit comes first, the corpus has fewer than 96 sessions. The rules apply unchanged, and the record gives the size.

## 11. The task owner's choices

Where the proposal could reasonably go another way, it marks an **Owner's choice**. The task owner adopted the proposal as written. Each choice therefore takes the proposed answer, the one in the sections above, and the alternatives are recorded here.

1. **Owner's choice: the card.** The proposal joins the entry point and the external end states in one card. The alternative splits them into two cards, each with its own Q. Reporting per platform stays out in both.
2. **Owner's choice: the threshold.** The proposal uses 10, as before. The alternative is 5.
3. **Owner's choice: what Q counts.** The proposal counts every escaped defect beyond the baseline, as before, and reports the undeclared ones apart. The alternative counts only the undeclared ones, those that the person did not already know about. At the earlier rate, about half were declared, so it would need about twice the sessions.
4. **Owner's choice: the size.** The proposal waits for 96 new session files, or until 31 March 2027 if that comes first. The alternative waits for 96 with no date limit.
5. **Owner's choice: the catalog.** The proposal judges its cards again on the new corpus and reports them. The alternative leaves them out, which shortens the second classification.
6. **Owner's choice: the observable-outcome label.** The proposal adds it to the first classification, to report how often c6a would run. The alternative leaves the first classification as it was.
7. **Owner's choice: re-running.** The proposal judges by hand. The alternative rebuilds the delivered version of each counted defect where it can and makes the observation. For those defects, that turns "would have shown it" into "showed it", at the cost of more of Claude's work.
8. **Owner's choice: the time cap.** The proposal gives 3 hours with one extension, as before. The alternative is 2 hours.
9. **Owner's choice, made after the adoption: approvals.** On 2 December 2026, after the trials of the tools and before any transcript of the corpus was read, the task owner decided two things. A message that answers a proposal or a question of the agent asks for what it accepts or chooses (§5). Items and packets show the agent's message that the person's messages answer (§6). The alternative was to count only the person's own words. That leaves most turns of sessions led by approvals without a request that c6a could observe.
10. **Owner's choice, made after the adoption: a request-blind run.** On 2 December 2026, before any transcript of the corpus was read, the task owner decided that the record reports, for each escaped defect, whether a request-blind run would have shown it (§5 to §8 and §10).
    - A review of neuro-symbolic AI that the task owner brought finds that gains credited to a learned part often shrink against a simple baseline that keeps the checker and drops that part.
    - In c6a the learned part is the reading of the requests, and the request-blind run drops it.
    - The answer comes from the classification and decides nothing.

    The alternatives were to leave it out, or to have the task owner check it on the rows where they confirm c6a. That adds one answer to those rows and changes the sheet.
11. **Owner's choice, made after the adoption: the classifiers' model.** On the same day, the task owner decided two things (§6, §7 and §10):
    - both classifications run on the model that tried the tools, where the host offers it;
    - the record names the model of every subagent.

    The same review reports that results resting on a language model change with the model under the same prompt. The alternative was to name the model and leave it free.
