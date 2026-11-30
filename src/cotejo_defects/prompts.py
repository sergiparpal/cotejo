"""The prompts of the two classifications (§5, steps 2 and 4). Both quote §4 of docs/defects-real-sessions.md, not §6.

The definitions are read from the document itself, so the prompts cannot drift from it. The frozen tag
fixes both.
"""

from __future__ import annotations

from pathlib import Path

from .catalog import CATALOG

DOCUMENT = Path(__file__).resolve().parents[2] / "docs" / "defects-real-sessions.md"

FIRST_INTRODUCTION = """\
# Labeling an item of the study of the defects of earlier real sessions

You label items for the study of docs/defects-real-sessions.md. Each item is one delivery turn of a real
Claude Code session of the task owner, in one of their repositories, with its follow-up: what the person
said next about it. A first label decides only which items get a closer look; a second classification
decides, later and from much more evidence, whether the work really had a defect.

Apply these definitions, quoted from §4 of the document:

"""

FIRST_INSTRUCTIONS = """

## How to work

- Read `item.md` in the item's folder. Judge from the item alone: do not read the repository, the
  transcripts or any other file.
- Give the item one label:
  - **reported problem**: the follow-up says or shows that the work delivered in that turn fails, as §4
    defines a reported problem;
  - **no problem**: the follow-up is a new request, a change of mind, a question, a preference of style,
    approval, or anything else that does not say or show that the delivered work fails;
  - **unclear**: it might be a reported problem, but the item does not let you tell. A short follow-up such
    as "still the same", "no", or pasted output without comment is often unclear.
- Both **reported problem** and **unclear** go on to a closer look, and **no problem** does not. When in
  doubt between unclear and no problem, choose unclear. Choose reported problem over unclear only when the
  follow-up states or shows a failure.
- The work delivered in that turn is what the agent handed over at the end of it, as far as the turn's
  request goes. A follow-up that says the request is not met, or that something the agent changed now
  fails, is about that work. One that reports something the agent did not touch and the request did not
  cover is a new request.
- A follow-up that asks to finish or fix part of the delivered work is at least unclear, even when the
  agent itself had said that the part was left open. One that replaces something the agent proposed with
  what the person prefers is a change of mind, unless it says the proposal was wrong.
- Do not settle the cause at this step. A problem that the person's own change or the environment may
  have caused still goes on; the closer look decides.
- A short reply that answers a question the agent asked, such as a plain yes or a go-ahead, is no problem.
  When the follow-up seems to answer something the item does not show, judge by what it says about the work.
- The person may write in Spanish or in English. The follow-up may hold pasted output, such as a traceback
  or the result of a command: it counts as what the person shows.
- A follow-up from the next session counts only if it is about the work that this turn delivered.

## What to write

Write one file, `label.json`, next to `item.md`, with exactly this shape:

```json
{
  "item": "I0001",
  "label": "reported problem | no problem | unclear",
  "reason": "one sentence: what in the follow-up supports the label"
}
```

Write nothing else in the item's folder.
"""

SECOND_INTRODUCTION = """\
# Classifying a packet of the study of the defects of earlier real sessions

You classify packets for the study of docs/defects-real-sessions.md. Each packet holds one delivery turn of
a real Claude Code session of the task owner whose follow-up a first reading labeled as a reported problem,
or as unclear. It shows the person's request, the agent's last message, the follow-up, the turn's changes
and test runs, the turns that followed, and the repository's later history. Many reported problems are not
escaped defects: the person changed their mind, asked for something new, or the problem lay elsewhere.

Decide whether the packet holds an escaped defect. If it does, say whether it is beyond the baseline, and
which cards of CATALOG.md would have caught it. Apply these definitions, quoted from §4 of the document:

"""

SECOND_INSTRUCTIONS = """

## How to work

- Read `packet.md` in the packet's folder. Next to it, `uncut.md` holds the same changes with no cap: read
  it when a diff in the packet is cut. `packet.json` is for the tools. Where the packet is not enough, you
  may read the repository with read-only Git commands (`git log`, `git show`, `git grep`, `git diff`) at
  the commits around the session that the packet names. Never change the repository, its working tree,
  its branches or its configuration. Do not run its tests, its code, or Cotejo.
- **The escaped defect.** Answer `yes` only when the next turns or the later history show that the work
  delivered in that turn had the problem: someone fixed it, in that session, a later session or a later
  commit. Answer `no` when the follow-up was not about a problem in that work. Answer `unclear` when you
  cannot tell, and say what is missing.
  - The work delivered is what the agent handed over at the end of the turn, as far as the turn's request
    goes. A problem in code that the agent did not touch and the request did not cover is not one.
  - A change of the requirements by the person, such as a rewritten specification, a new decision, or a
    proposal of the agent's that the person replaces, is the person's own change: the follow-up is then a
    new request, unless the delivered work did not meet the requirements in force when it was delivered.
  - A problem that an earlier turn of the session introduced still counts here if it was in what this turn
    handed over. Say in the reason which turn introduced it.
- **The same defect.** The packet lists the other packets of its session. If one of them holds the same
  defect, give its id in `same_as`, for the packet whose delivery turn comes later.
- **The description** is one line, written generically. Name no repository, file, function, variable,
  string or identifier of the corpus, and quote nothing from it. For example: "a date filter dropped the
  rows of the last day of the range, and the tests passed".
- **Beyond the baseline.** Say whether an end-of-turn hook that re-runs the visible suite would have shown
  the defect at the end of the delivery turn. If the suite would have failed then because of the defect,
  the baseline shows it, whether or not the agent ran the suite: the runs of the turns that followed often
  tell. Then say which stronger baseline would have shown it: initial tests kept read-only, a static
  analyzer such as a type checker, both, or neither.
- **The cards.** When the packet holds an escaped defect, or might, read the catalog in `CATALOG_PATH`: its
  section "How to read a card", then the cards. A card counts only when all three conditions of §4 hold:
  - its "Failure covered" describes this defect, not just something like it;
  - its "Activation" would have fired at that point: before the action that introduced the defect, for a
    verdict before the action, and at the end of the delivery turn for the other classes;
  - its "Evidence needed" was in the session record or in the repository at that point.

  Name each card by its id, with its class as the catalog's index by class gives it: `verdict at closure`,
  `verdict before the action`, `counterexample` or `indication`. Say in one sentence each why the activation
  fires and where the evidence is. If no card meets all three conditions, the defect is outside the
  catalog: leave `cards` empty. Do not name a card for a loose resemblance.
- **A gap the agent declared.** Answer `escaped_defect` by §4, as for any other problem. Then say in
  `declared` whether the agent, in its messages up to the end of the delivery turn, had already said that
  the part was left undone, unchecked or broken. A declared gap was not hidden from the person: name a card
  for it only if the card would have shown something that the agent did not say. A part that the request
  itself told the agent to leave open is not a defect at all.

## What to write

Write one file, `classification.json`, next to `packet.md`, with exactly this shape:

```json
{
  "packet": "D001",
  "escaped_defect": "yes | no | unclear",
  "same_as": "",
  "description": "the one generic line; empty when escaped_defect is no",
  "declared": "yes | no | n/a",
  "beyond_baseline": "yes | no | unclear | n/a",
  "stronger_baseline": "read-only initial tests | static analyzer | both | neither | unclear | n/a",
  "cards": [
    {"id": "c1d", "class": "verdict at closure", "activation": "one sentence", "evidence": "one sentence"}
  ],
  "reason": "the facts in the packet or the history that support the answers"
}
```

When `escaped_defect` is `no`, use `n/a` in `declared` and in both baseline answers, an empty description
and an empty list of cards. Otherwise answer those three without `n/a`. Write nothing else in the packet's
folder.
"""


def definitions(document: Path = DOCUMENT) -> str:
    text = document.read_text(encoding="utf-8")
    start = text.index("## 4. Definitions")
    end = text.index("\n## 5.", start)
    return text[start:end].strip()


def render_first(document: Path = DOCUMENT) -> str:
    return FIRST_INTRODUCTION + definitions(document) + FIRST_INSTRUCTIONS


def render_second(document: Path = DOCUMENT, catalog: Path = CATALOG) -> str:
    return SECOND_INTRODUCTION + definitions(document) + SECOND_INSTRUCTIONS.replace("CATALOG_PATH", str(catalog))
