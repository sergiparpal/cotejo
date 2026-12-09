# Before the next hypothesis: a free exploration on the earlier sessions

**Status: adopted by the task owner on 9 December 2026, as written. It starts after the table of the study of c6a (section 11, choice 3).**

- Every step so far has answered a question fixed in writing beforehand: step 0, the diagnostic, the estimate and the defects study. The study of c6a does the same. After the MVP, each new idea went straight from a reading of the records to a formal study. None was tried as a prototype.
- The records agree on where the escaped defects lie: in the oracle, that is, in what is checked and in whether the requested work was done (docs/external-analysis-notes.md §1). Inside the line that SPEC.md §1 draws, little room is left above re-running the tests (section 1).
- This document fixes a time-boxed exploration on the 96 earlier sessions, which can no longer judge an idea drawn from them (docs/external-analysis-notes.md §4). There, prototypes may cross SPEC.md §1. Nothing that comes out counts as evidence. It only helps choose what to fix in writing next and judge on sessions that nobody has read for it.
- It changes neither SPEC.md, nor CATALOG.md, nor the earlier records. It builds nothing into Cotejo, and it does not touch the study of c6a, its tools or its corpus.

## 1. Why explore

- **Every step tested; none searched.** Each step answered a question fixed beforehand, which kept its answer honest. After the MVP, no new idea was tried as a prototype:
  - the defects study judged every card of the catalog from its text (docs/defects-real-sessions-results.md §8);
  - c6a was written from the one-line descriptions of the 19 escaped defects and from the outside analysis (docs/observed-outcome-later-sessions.md §3), and its study judges it by hand.
- **What escaped needs to know what was asked.** The defects study found 19 escaped defects in 867 delivery turns, all beyond the baseline and outside the catalog. By Claude's reading, which decides nothing, 10 are wrong behavior that the tests did not cover and 4 left requested work undone (docs/defects-real-sessions-results.md §6). SPEC.md §1 asks for deterministic checks that depend neither on the model's context nor on what the model claims. Without a requirement from the task owner, such a check cannot tell whether the code does what was asked. At most, the case becomes a counterexample put to the task owner, which is the shape c6a takes.
- **Inside SPEC.md §1 the room is small.**
  - c4a's rejections are checks that fail on the delivered version, so a hook that re-runs the suite shows them too (docs/estimate-real-sessions.md §4).
  - Initial tests kept read-only would cover R0, and a static analyzer would cover the calls that c1e reports (docs/measurement-thresholds.md §6).
  - The one part that needs the session record is c1d's adjusted expectation. In the 96 earlier sessions it would have caught one harmful situation (docs/estimate-real-sessions-results.md §6).
- **Nearly half of the defects were already known.** The agent had declared 9 of the 19, and the person still had to ask (docs/defects-real-sessions-results.md §9). For those, detection was not what was missing (docs/external-analysis-notes.md §2), and a closure verifier does not change how the warning reaches the person.
- **The earlier corpus is free to explore.** It cannot judge an idea designed after reading its defects. For the same reason, exploring it costs no later judgment anything, as long as that judgment uses sessions that nobody has read for it.

## 2. The question

What, in the task owner's use, would have kept an escaped defect from reaching the person, or made it known at the end of the delivery turn, at a cost in false alarms and minutes that the person would accept?

The question is wider than Cotejo's. An answer may be a check at closure, a second reading of the request, or a change in how the end of a turn reaches the person.

## 3. What it is not

- **Not evidence.** Every prototype is designed and tried on defects that Claude has read, so its results flatter it. The record gives no threshold, and no outcome follows from it.
- **Not a change of scope.** Prototypes live under `private/exploration/`, outside Git, and never enter `src/`. Cotejo does not change. Taking any idea into the scope stays the task owner's decision (SPEC.md §10, "Which portfolio mechanisms are undertaken").
- **Not a change to the study of c6a.** Its corpus, its tools at the tag `outcome-tools-v2`, its procedure and its counts go on as they are. The exploration reads only the estimate's copy, which ends at its cut-off, 2026-11-28T16:31:27+01:00.
- **Not a change in real work.** No prototype runs in the task owner's sessions, as a hook, a standing instruction or a setting. That would change the sessions that c6a's corpus and any later corpus hold (docs/observed-outcome-later-sessions.md §10).

## 4. The material

- **Sessions.** The estimate's copy of the 96 earlier sessions in `private/estimate-real-sessions/corpus/`, checked against its manifest before each use. The manifest's own sha256 is `8cf9c932d82caa6b4714fdeee4d393c36c6a4acc3fd202eb1131dba00f0a5d88`.
- **Repositories.** B and E only (section 11, choice 2). They hold 76 of the 96 sessions, 822 of the 867 delivery turns and 17 of the 19 escaped defects (docs/defects-real-sessions-results.md §8).
- **Positives.** The escaped defects of B and E, each at its delivery turn, as the defects study's classifications in `private/defects-real-sessions/` give them. There are 17, numbered as in docs/defects-real-sessions-results.md §6:
  - 9 that the agent had declared: 1, 3, 5, 6, 10, 12, 14, 16 and 18;
  - 8 that it had not: 2, 4, 7, 9, 11, 15, 17 and 19.

  The one unclear packet, in E, is left out.
- **Negatives.** Items of B and E that the first classification labeled no problem: 762, of which B has 438 and E 324 (docs/defects-real-sessions-results.md §2). Each item is a delivery turn with its follow-up. A random sample of 40 is drawn with a fixed seed.
- **The delivered versions.** B and E are read only, at the commits around each turn. Anything that runs works on an isolated copy under `private/exploration/`, rebuilt from Git and the session record, with the estimate's code where it serves. Where a delivered version cannot be rebuilt, the track works from the record alone, and the record of the exploration says how often.

## 5. The tracks

Three tracks, each a different answer to section 2. Each names the line of SPEC.md that it crosses.

### Track A · A second reading of the request

- **The idea.** A model in a fresh context reads the person's request, with the proposals of the agent that the person accepted, and the repository as it was at the start of the turn. It sees neither the agent's messages nor its changes. From that alone, it writes acceptance checks for what the request asks: pytest tests, or commands with the output they should give. The checks run on the delivered version.
- **What it crosses.** SPEC.md §1, if its checks are to decide, since a model writes them. As unendorsed evidence, it may share the agent's reading of an ambiguous request (docs/external-analysis-notes.md §4).
- **The nearest cards.** c2j reproduces a reported failure before and after a fix, and c2k looks for an input on which two readings of a requirement differ. Track A writes its checks before any failure, from one reading.
- **What is tried.** Which positives make a check fail because of the defect, and which negatives make any check fail.

### Track B · A model that reviews the delivery

- **The idea.** At the end of the delivery turn, a model reads the request, the delivered changes and the results of the turn's test runs. It says whether the requested work is done and right, and lists each doubt with what it rests on. It runs in two variants: without the agent's messages, and with the agent's last message of the turn.
- **What it crosses.** SPEC.md §1 directly: a model's verdict, which in the second variant also reads what the agent claims. Comparing the two variants shows whether reading the claims helps or hurts.
- **The nearest cards.** None. The catalog describes classical-AI mechanisms (CATALOG.md).
- **What is tried.** Which positives it names, on which negatives it raises doubts, and how long its lists are.

### Track C · What the agent already said

- **The idea.** From the agent's messages in the delivery turn, a short list in a fixed form is drawn: what the agent says it left undone, unchecked, broken or deferred. The list is shown apart from the message, where the person cannot miss it.
- **What it crosses.** Nothing in SPEC.md §1, since it decides nothing. It lies outside Cotejo's role: it reads the agent's claims, and it changes only what the person sees.
- **The nearest cards.** c1l names what no check executed, and c3k lists what the agent deferred. Both are checks; Track C is about the person's attention.
- **What is tried.** Whether the list names each declared positive, and on the negatives, how often it is not empty and how long it is. The task owner also says from memory why each declared positive still had to be asked about, in at most 30 minutes (section 11, choice 6).

## 6. How the tracks run

1. **Only what existed then.** A prototype sees what the session record and the repository held at the end of the delivery turn, never the follow-up or later history. That limits hindsight; it does not remove it.
2. **Two halves.** The positives and the negatives are split at random with a fixed seed into two halves, balanced by declared or not. Claude develops each prototype on the first half and runs it unchanged on the second, and both results are reported. The split does not hide the second half from Claude, since the one-line descriptions of all 19 defects are in the record. It only keeps the prompts from being tuned on that half's sessions.
3. **Free iterations, recorded.** Within a track, Claude may change a prototype and run it again without asking, within the caps of section 8. Each change is recorded with its reason, and each result gives the number of changes behind it.
4. **Alarms on negatives are looked at.** No problem was reported on a negative, but a defect that nobody noticed could still be there. Claude labels each alarm on a negative as a false alarm, a possible unnoticed defect or unclear. The task owner checks only the possible unnoticed defects, within their time.
5. **The models.** Prototypes call models only as subagents of the coordinating session, as the earlier classifications did. The record names each model as its transcripts record it.
6. **Safety.** Whatever runs code works on an isolated copy, with no credentials in its environment and, where the machine allows it, no network. An external state is only read. The task owner's repositories and settings do not change.
7. **Private data.** Everything stays under `private/exploration/`. The record gives only aggregates and generic one-line descriptions, names the repositories by letter and quotes nothing from the sessions. The public snapshot follows only on the task owner's word.
8. **The task owner's word** starts the exploration and each track, and changes any cap.

## 7. What comes out

A record that gives, for each track:

- what it is and which line of SPEC.md it crosses;
- the positives it showed, in each half and among the undeclared ones;
- the alarms on the negatives, with Claude's labels and the task owner's answers;
- its cost per delivery turn, in tokens and seconds, and the task owner's minutes;
- where it needs the delivered version, how many it could rebuild;
- the number of changes it took;
- Claude's view, which decides nothing: whether the track deserves a hypothesis fixed in writing and judged on sessions that nobody has read for it.

Every number carries the warning that it was designed and tried on the same defects.

The task owner then decides whether to drop every track or to have one fixed in writing. A track that crosses SPEC.md §1 would also need the task owner either to change §1, or to take the track as a counterexample under SPEC.md §4.2, as c6a does.

## 8. Cost and limits

- **Claude's work:** at most three sessions.
- **Subagent tokens:** at most 20 million across the three tracks. Each track's estimate goes to the task owner before it starts. For comparison, the estimate used 6,755,652 and the defects study 7,646,380.
- **The task owner's time:** at most 2 hours in all, for the check of possible unnoticed defects, the talk of Track C and the reading of the record.
- **Calendar:** four weeks from the start. It ends earlier if a cap runs out or the task owner stops it.
- **Nothing else:** no agent runs outside the coordinating session, and no API budget.

## 9. Conditions and risks

- **Flattery.** Claude has read the 19 defects, so every result flatters the idea. That is why none counts as evidence.
- **The second half is not unseen.** The split only guards against tuning on its sessions.
- **Labels that miss defects.** The negatives rest on reported problems, so a negative can hold a defect that nobody noticed. Section 6 looks at each alarm for that reason.
- **Rebuilding the delivered version.** A change made by a shell command is seen only through the command, and the tree at a session's start is rebuilt, so it may be inexact (docs/estimate-real-sessions-results.md §8). Some delivered versions may not be rebuildable, which limits Track A.
- **The study of c6a comes first.**
  - The exploration starts only after c6a's table has run (section 11, choice 3). Nothing that it shows then reaches the task owner before their check of c6a.
  - It leaves out c6a and the request-blind run, whose counts on the earlier corpus would flatter them (docs/observed-outcome-later-sessions.md §10).
  - Nothing of it runs in real work, which would change the later sessions.
- **One person's use,** with the limits of the earlier records.

## 10. What it leaves out

- c6a and the request-blind run (section 9).
- Changes to the agent itself, such as a standing instruction to check each part of the request before ending the turn. Recorded sessions cannot show their effect without being run again, and running them in real work would change c6a's corpus.
- c1d's false positive, gap 21 and mutation testing. They matter only before Cotejo returns rejections (docs/estimate-real-sessions.md §7).
- Repositories A, C and D (section 11, choice 2).

## 11. The task owner's choices

Where the proposal could reasonably go another way, it marks an **Owner's choice**. The task owner adopted the proposal as written. Each choice therefore takes the proposed answer, the one in the sections above, and the alternatives are recorded here.

1. **Owner's choice: the tracks.** The proposal runs A, B and C. The alternative keeps a subset.
2. **Owner's choice: the repositories.** The proposal keeps B and E, with 17 of the 19 escaped defects and all 9 declared ones. The alternative adds A and D, with one escaped defect each, and C, with none.
3. **Owner's choice: when.** The proposal starts after c6a's table. Any idea that comes out is then judged on sessions after c6a's corpus, which accumulate meanwhile and which nobody reads before its rules are fixed. The alternative starts now, so that an idea could be fixed in writing before anything reads c6a's corpus and be judged on the same sessions. The task owner would then see the exploration before checking c6a, and c6a's runs would wait for it.
4. **Owner's choice: the negatives.** The proposal samples 40. The alternative samples 100, which sharpens the false-alarm counts at about twice the tokens.
5. **Owner's choice: the halves.** The proposal develops on one half and runs the other unchanged. The alternative develops on all the cases and reports one result.
6. **Owner's choice: the talk of Track C.** The proposal includes it: for each declared positive, the task owner says from memory why they still had to ask, in at most 30 minutes. The alternative leaves it out.
7. **Owner's choice: the caps.** The proposal sets three sessions of Claude's work, 20 million subagent tokens, 2 hours of the task owner's time and four weeks. The alternative sets 10 million tokens and two weeks.
8. **Owner's choice: the record.** The proposal commits a record of aggregates as `docs/exploration-earlier-sessions-notes.md`, next to the earlier records. The alternative keeps it under `private/` only.
