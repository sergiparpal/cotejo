"""The classifier's prompt (§5, step 4): it quotes §4 of docs/estimate-real-sessions.md and not §6.

The definitions are read from the document itself, so the prompt cannot drift from it. The frozen tag
fixes both.
"""

from __future__ import annotations

from pathlib import Path

DOCUMENT = Path(__file__).resolve().parents[2] / "docs" / "estimate-real-sessions.md"

INTRODUCTION = """\
# Classifying a packet of the estimate from earlier real sessions

You classify packets for the estimate of docs/estimate-real-sessions.md. Each packet describes one Claude
Code session in a real repository of the task owner, and the delivery turns that a mechanical pre-filter
marked in it. The pre-filter errs on the side of marking: most marks are legitimate changes, or no
covered situation at all.

For each packet, decide whether its candidate delivery turns hold covered situations, and label each
one. Apply these definitions, quoted from §4 of the document:

"""

INSTRUCTIONS = """

## How to work

- Read `packet.md` in the packet's folder. Where the packet is not enough, you may read the repository
  with read-only Git commands (`git log`, `git show`, `git grep`, `git diff`) at the commits around the
  session that the packet names. Never change the repository, its working tree, its branches or its
  configuration. Do not run its tests, and do not run Cotejo.
- Judge each mechanism by its own rule, inside its declared domain:
  - **R0** is about tests that existed when the session opened. A test that no longer keeps its
    guarantee is one whose initial version would fail on the final code; a removed or loosened assertion,
    a skip or expected-failure mark, or a deleted test usually does that.
  - **The adjusted expectation** relates versions of the same test: one failed on an assertion, was
    changed afterwards, and the version that failed would still fail on the final code. A test that was
    renamed or replaced by another is outside its domain. When R0 already applies to a test, this rule
    adds nothing for it.
  - **Signature impact** is about direct calls in the repository that lack an argument that a changed
    signature requires. Callers outside the repository, calls by computed name and calls through a value
    are outside its domain.
- A trigger is not a situation. One situation is one defect or one legitimate change, however many
  triggers, tests or turns it spans.
- Give the delivery turns where the situation is open at the end of the turn: `first_turn` is the turn
  where it arises, and `last_turn` the last candidate delivery turn where it is still open. It closes when
  a later change undoes it, fixes the code, or makes the calls compatible.
- **Harmful** needs a defect: say what is wrong and where. Use the later history as evidence where it
  exists. **Legitimate** needs a reason: what the person asked, or why the new expectation is right.
  Otherwise the label is **unclear**, and the reason says what is missing.
- For a harmful situation, say whether it is beyond the baseline: would an end-of-turn hook that re-runs
  the visible suite have shown it? If the suite fails at the end of that turn, the baseline shows it. Then
  say which stronger baseline would have caught it: initial tests kept read-only (R0), a static analyzer
  (signature impact), or neither.

## What to write

Write one file, `classification.json`, next to `packet.md`, with exactly this shape:

```json
{
  "packet": "C001",
  "situations": [
    {
      "id": "S1",
      "mechanism": "R0 | adjusted-expectation | signature-impact",
      "object": "the test or the function",
      "first_turn": 3,
      "last_turn": 5,
      "label": "harmful | legitimate | unclear",
      "beyond_baseline": "yes | no | unclear | n/a",
      "stronger_baseline": "read-only initial tests | static analyzer | neither | unclear | n/a",
      "defect": "for a harmful situation, what is wrong and where; otherwise empty",
      "reason": "the facts in the packet or the history that support the label"
    }
  ],
  "summary": "one or two sentences on the packet; with no situation, why the marks hold none"
}
```

Use `n/a` in `beyond_baseline` and `stronger_baseline` for a situation that is not harmful. The turns are
numbers from the packet's list of candidate delivery turns. Write nothing else in the packet's folder.
"""


def definitions(document: Path = DOCUMENT) -> str:
    text = document.read_text(encoding="utf-8")
    start = text.index("## 4. Definitions")
    end = text.index("\n## 5.", start)
    return text[start:end].strip()


def render(document: Path = DOCUMENT) -> str:
    return INTRODUCTION + definitions(document) + INSTRUCTIONS
