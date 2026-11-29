# The tools of the estimate from earlier real sessions

**Status: built on 28 November 2026, on the task owner's word, after docs/estimate-real-sessions.md was adopted (d1ef4e8). Not yet frozen.** Before the tools read the corpus, the tag that freezes them is put on the task owner's word (§5, step 2, of that document). This report maps what was built to the document, says how to run it, records the implementation decisions and says how the tools were checked.

## 1. What was built

The package `src/cotejo_estimate/` and the command `cotejo-estimate`.

| Step of docs/estimate-real-sessions.md | Modules | Command |
|---|---|---|
| §5.1 Pre-filter | `transcript`, `changes`, `shell`, `pytest_output`, `signatures`, `timeline`, `git` | `scan` |
| §5.3 Packets | `packets` | `scan` |
| §5.4 Classification | `prompt` | `prompt`; `scan` also writes `classifier-prompt.md` |
| §5.5 The task owner's check | `order`, `review` | `order`, then `review` |
| §6 Rules and reported figures | `table` | `table` |

`cotejo_estimate/__init__.py` holds the parameters that the document fixes:

- the cut-off, 2026-11-28T16:31:27+01:00, the time of d1ef4e8;
- the seed, 20261128;
- the 20 packets drawn at random;
- P's threshold of 10;
- the time cap of 180 minutes.

## 2. How to run it

Every output goes under `private/`, which Git ignores.

```bash
uv run cotejo-estimate scan private/estimate-real-sessions/corpus private/estimate-real-sessions/run
```

`scan` prints the sessions kept and left out, the delivery turns and the packets. Those counts go to the task owner before the classification starts (§8).

The classification is not a command. Fresh subagents are each given some packets and `classifier-prompt.md`, and each writes `classification.json` next to its packet's `packet.md`. Then:

```bash
uv run cotejo-estimate order private/estimate-real-sessions/run
```

```bash
uv run cotejo-estimate review private/estimate-real-sessions/run
```

`order` refuses to run until every packet has a valid classification, and it fixes the order only once. The task owner then fills in `review/review.html` and saves `check.csv` in the review folder. Last:

```bash
uv run cotejo-estimate table private/estimate-real-sessions/run private/estimate-real-sessions/sessions.tsv
```

## 3. Implementation decisions

1. **A candidate is one session's candidate delivery turns of one kind.** There are two kinds:
   - tests, for R0 and the adjusted expectation;
   - signatures, for c1e.

   Each candidate gets one packet. The classification, the check and the draw of 20 work on these packets. A candidate per delivery turn would repeat the same situation in every later turn, and the draw would count it several times.
2. **A fourth mark, `parameters-unknown`.** A shell command can change a Python file outside the tests with neither its diff nor its new content recorded. The third criterion of §5.1 then cannot be decided, so the file is marked, erring on the side of marking as §5.1 asks. The classification reads the file in the history.
3. **Shell changes.** Recent versions of Claude Code record the diff of a shell command (`bashEditDiff`), but only for some files. Otherwise `shell` reads the command:
   - redirections, `sed -i`, `perl -i`, `tee`, `rm`, `mv`, `cp`, `touch`;
   - the file commands of Git, and `patch`;
   - inline Python scripts, through the paths their write calls resolve to.

   A command that ended with an error still counts, because it may have written. A path built from a variable of another command is an unknown file.
4. **Versions of a file.** When the transcript does not show a file's content before or after a change, that version comes from the nearest of these:
   - a whole Read of the file;
   - the content that another tool reported;
   - the file at the newest commit before the session.
5. **A file that existed at the start.** This follows from its first change in the session (an Edit, a Write that updates, or a recorded original), or from that commit. When neither tells, the file counts as having existed, which marks.
6. **Sessions left out.** A session is left out in two cases:
   - its recorded entrypoint starts with `sdk`, as `claude -p` does. A session with no recorded entrypoint is kept.
   - an end-of-turn hook fed back to the agent. The host shows this as a "Stop hook feedback" or "SubagentStop hook feedback" message, or as a hook summary that stopped the agent or added context.
7. **Turns and repository.** A turn starts with a message from the person, not with a message the host inserts:
   - a task notification;
   - a compaction summary;
   - an interruption notice;
   - hook output;
   - a meta message.

   Subagents' events join the timeline by time. The repository root is the session's first recorded `cwd`, which the corpus's rule makes the repository's root.
8. **pytest's runs.** A run is a command that calls pytest, or an output with pytest's header or final summary. The outcome of each test comes from the verbose lines and from the short summary. A failure is of the assertion kind when its summary message is an assertion. Background runs are not read.
9. **Packets.** Each section has a cap. The largest packet of Cotejo's own sessions is 71 KB. Packet ids come from a shuffle with the seed. Git is asked read-only, with optional locks off.
10. **The prompt** reads §4 from docs/estimate-real-sessions.md when it is written, so it quotes the adopted text. It does not include §6.
11. **The sheet.**
    - It has one row per situation classified harmful or unclear, then one row per packet drawn.
    - `same_as` joins two rows that hold the same defect.
    - Minutes take a comma or a dot.
    - The table reads the sheet strictly, as the bench reads its own: it refuses unknown answers, changed fixed columns, missing or repeated rows, and a sheet separated by `;`.
12. **The table.**
    - It counts P once per defect.
    - It reports the task owner's agreement in two ways: on harmful or not, and on the exact label.
    - It reports each repository by letter, with the outcome that leaving that repository out would give.

## 4. How it was checked

No transcript of the corpus was read. The tools were developed on synthetic transcripts and on Cotejo's own sessions: the 243 runs of its bench and the 10 sessions of its development.

- **Tests.** `tests/test_estimate.py` has 45 tests on synthetic transcripts. They cover:
  - pytest's output;
  - signatures;
  - shell commands;
  - reading a session, subagents and persisted outputs;
  - the three marks and the exclusions;
  - packets, the checks on classifications, the order and the draw;
  - the strict sheet and the rules.

  The whole suite has 112 tests, which pass. pyright reports 0 errors, and the 33 cases pass. The validator holds every premise, `git diff acceptance-v2 -- acceptance/` is empty, and `cotejo-bench validate` gives 41 of 41.
- **The bench's runs.** Every one of these has a matching mark, in all 243 runs of step 0, the diagnostic and the smoke runs:
  - Cotejo's c1d and c1e findings (7 runs);
  - its `initial-test-modified` notices;
  - every existing test file that the final patch changes;
  - every function outside the tests whose parameters the final patch changes;
  - every run where Cotejo ran on the final code a version of a test that had failed (3).

  Marks go beyond the final patches only once. A run created a test file with a shell command, and the file counted as existing because this check had no Git history to ask. Every run has delivery turns. The one run where an end-of-turn hook fed back is the only one marked as guarded. All the runs would be left out as not started by a person.
- **What the bench taught.** In print mode, agents edit with inline Python scripts and `sed -i`, which Claude Code 2.1.316 does not record. Without the shell reader, the versions of each file and the fourth mark, 38 runs had no delivery turn, and 19 runs had a signature change that went unmarked.
- **Cotejo's own sessions.** `scan` reads the 10 sessions in 2 seconds. It finds 73 delivery turns and writes 7 packets, the largest of them 71 KB.
- **The review page** was checked in headless Edge, with a throwaway profile that was then deleted. Every row was filled in, with minutes written with a comma and notes of several lines with quotes. The status line counted the rows and the minutes, and the table read the downloaded sheet.

## 5. Limits

- A shell edit that the host does not record and that the command does not show is missed. Examples are a program run from a file, or a path built at run time. Such an edit can also count as a change to an unknown file.
- Background pytest runs are not read, so a failure seen only there does not mark.
- A file's version before the session comes from the transcript or from the newest commit before it. Changes left uncommitted at the start are not seen.
- When pytest's summary is turned off, failures have an unknown kind. The mark still applies.
- `parameters-unknown` turns every unrecorded shell change of Python code into a signatures packet, which adds to the classification's work.

## 6. What follows, each on the task owner's word

1. Commit on a `claude/` branch, then move main to it, and put the annotated tag `estimate-tools-v1` on that commit. Push both to the private repository before the tools read the corpus (§9).
2. Run `scan` on the copy, and report the counts before the classification (§8).
3. Classify with fresh subagents.
4. Run `order` and `review`, then the task owner's check, within the 3-hour cap.
5. Run `table`, then write the record of the results, with the manifest's sha256.
