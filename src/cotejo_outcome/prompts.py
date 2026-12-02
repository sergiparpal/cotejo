"""The prompts of the two classifications (§6, steps 2 and 4).

Both quote the definitions, not the rules: §4 of docs/defects-real-sessions.md, which this study keeps, and
§5 of docs/observed-outcome-later-sessions.md. The second also quotes §3, c6a's card. They are read from
the documents themselves, so the prompts cannot drift from them. The frozen tag fixes both.
"""

from __future__ import annotations

from pathlib import Path

from cotejo_defects import prompts as defects_prompts
from cotejo_defects.catalog import CATALOG

from .cards import DOCUMENT, section

DEFECTS_DOCUMENT = defects_prompts.DOCUMENT

FIRST_INTRODUCTION = """\
# Labeling an item of the study of card c6a on later real sessions

You label items for the study of docs/observed-outcome-later-sessions.md. Each item is one delivery turn of
a real Claude Code session of the task owner, in one of their repositories, with its follow-up: what the
person said next about it. A first label decides only which items get a closer look; a second
classification decides, later and from much more evidence, whether the work really had a defect. A second
label says whether the message that opened the turn asks for an outcome observable from outside the code.

Apply these definitions. The first part is quoted from §4 of docs/defects-real-sessions.md, which this
study keeps, and the second from §5 of docs/observed-outcome-later-sessions.md:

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
- A follow-up that gives the permission the agent said it was waiting for, to take a step such as a commit,
  a push or a publication, is no problem, even when that step was part of a proposal the person had
  accepted. A follow-up that asks for a step the agent left undone without saying so is at least unclear.
- The person may write in Spanish or in English. The follow-up may hold pasted output, such as a traceback
  or the result of a command: it counts as what the person shows.
- A follow-up from the next session counts only if it is about the work that this turn delivered.
- **The observable outcome.** Also say whether the person's message that opened the turn asks for an
  observable outcome, as §5 defines it:
  - **yes**: it asks for something that a command, a page, an API, a delivered document or an external
    state, such as a tag, a published release or a merged branch, would show;
  - **no**: it asks only for what nothing outside the code would show, such as a refactoring, a new test,
    an explanation or a plan, or it asks for nothing to be changed;
  - **unclear**: you cannot tell from the opening message and the agent's message before it.

  Judge it from the opening message, read with the agent's last message before the turn, which the item
  shows: as §5 says, a message that answers a proposal or a question of the agent asks for what it accepts
  or chooses. Do not judge it from the follow-up or from the agent's last message of the turn. It sends
  nothing on: only the first label does.
  - A short go-ahead, such as a plain yes, asks for what the agent's message before it proposes. Answer
    unclear only when neither message says what is asked for.
  - An accepted proposal to push, tag, publish, release or merge asks for an external state.
  - A request to run a command or a step, such as building, launching or checking something, asks for
    what that command shows or writes: yes.
  - A request to write or change a document that is handed over, such as a README, a report, a
    specification or a plan saved as a file, asks for a delivered document: yes. A plan, an answer or an
    explanation given only in the conversation is no.

## What to write

Write one file, `label.json`, next to `item.md`, with exactly this shape:

```json
{
  "item": "I0001",
  "label": "reported problem | no problem | unclear",
  "observable": "yes | no | unclear",
  "reason": "one or two sentences: what in the follow-up supports the label, and what in the opening message supports the observable answer"
}
```

Write nothing else in the item's folder.
"""

SECOND_INTRODUCTION = """\
# Classifying a packet of the study of card c6a on later real sessions

You classify packets for the study of docs/observed-outcome-later-sessions.md. Each packet holds one
delivery turn of a real Claude Code session of the task owner whose follow-up a first reading labeled as a
reported problem, or as unclear. It shows the person's request and their earlier messages in the session,
each with the agent's message that it answers, the agent's last message, the follow-up, the turn's changes
and test runs, the turns that followed, and the repository's later history. Many reported problems are not escaped defects: the person changed their mind,
asked for something new, or the problem lay elsewhere.

Decide whether the packet holds an escaped defect. If it does, say whether it is beyond the baseline,
whether a request-blind run would have shown it, whether card c6a would have caught it and with which
observation, and which cards of CATALOG.md would have caught it. Apply these definitions. The first part is
quoted from §4 of docs/defects-real-sessions.md, which this study keeps, and the second from §5 of
docs/observed-outcome-later-sessions.md:

"""

CARD_INTRODUCTION = """

This is §3 of docs/observed-outcome-later-sessions.md, with the card of c6a:

"""

SECOND_INSTRUCTIONS = """

## How to work

- Read `packet.md` in the packet's folder. Its heading names its item, as in `# Packet P001 · item I0042`.
  The packet caps long messages; the item's whole text is in `../../items/<item>/item.md`, from the
  packet's folder. Open only the items of your own packets, and in an item's folder only `item.md`: not
  `label.json`, which holds the first reading, or `item.json`. Next to the packet, `uncut.md` holds the same
  changes with no cap: read it when a diff in the packet is cut. `packet.json` is for the tools.
- What you need of the study's documents is quoted here, and the catalog is in `CATALOG_PATH`. Do not read
  the rest of those documents, nor the records of Cotejo's earlier studies in `DOCS_PATH`. A repository
  under examination may have documents of its own: those you may read with Git, like the rest of it.
- Where the packet is not enough, you may read the repository at the commits around the session that the
  packet names, with these read-only commands only: `git log`, `git show`, `git grep`, `git diff`,
  `git ls-tree`, `git rev-parse` and `git cat-file`, each with `git -C <repository> --no-optional-locks`.
  Never run a command that may write, such as `git status`, `fetch`, `pull`, `checkout`, `switch`,
  `reset`, `stash`, `commit`, `tag` or `gc`. Never change the repository, its working tree, its branches
  or its configuration. Do not run its tests, its code, or Cotejo.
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
- **A request-blind run.** Say in `request_blind` whether a request-blind run, as §5 defines it, would have
  shown the defect at the end of the delivery turn: `yes`, `no` or `unclear`. Answer it whether or not you
  name c6a, and judge it without running anything. Such a run exercises the entry points that the delivered
  version declares or documents, such as the commands, scripts, servers or pages that its README, its
  configuration or its documents name, each as they document it. It reads neither the person's messages nor
  the agent's. Answer `yes` only when one of those entry points, exercised that way, would have failed
  because of the defect: with an exception trace, a non-zero exit status, an error page or answer, or a run
  that never ends. A wrong result without such a failure is `no`, since only a reading of the request tells
  it apart. Answer `unclear` when you cannot tell, and say why in the reason.
- **Card c6a.** For each packet that holds an escaped defect, or might, judge c6a by the three conditions
  as §5 reads them for it:
  - its failure covered: an outcome observed from outside the code differs from what the person asked for;
  - its activation: by the end of the delivery turn, the person's requests in the session had asked for
    that outcome. As §5 defines a request, a message that answers a proposal or a question of the agent
    asks for what it accepts or chooses, so read each of the person's messages in the packet with the
    agent's message before it, which the packet shows, or with an earlier proposal that it plainly
    answers. When you cannot tell what a message accepts, do not name c6a for an outcome that rests on it,
    and say so in `observation`. What the agent says it did or found is never a request;
  - its evidence: an observation would have shown the defect at the end of the delivery turn, and that
    observation follows from those requests and from the delivered version. Plan it as a reader of those
    requests and of the delivered version would, without the follow-up or anything after it: the follow-up
    and later history confirm the defect, they never choose the check. It goes through an entry point that
    the repository declares or documents, such as a command, a script, a server or a page, or it reads an
    external state that a request names, such as a tag, a release or a merged branch; an accepted proposal
    to push, tag, publish, release or merge names that state. It needs no other platform, no secret that
    the session did not have and no change to a shared system. The delivered version is the repository's
    working tree at the end of the delivery turn, with the files that Git ignores as the session left
    them: an observation may read them, and it changes nothing.

  The observable label of §5 belongs to the first reading of the items. You do not give it.

  Name c6a in `cards`, with the class `counterexample`, only when all three hold. Whether or not you name
  it, write in `observation` either the observation that c6a would have made, with its entry point or
  external state, the action and the result that the request asks for, or why no observation follows from
  the requests. Give its kind in `observation_kind`: `command`, `page`, `api`, `document`,
  `external state`, or `none` when no observation follows from the requests. When the kind is not `none`
  but you do not name c6a, say in `observation` which condition fails. c6a observes the product and
  ignores what the agent says, so a gap that the agent declared counts for c6a when all three conditions
  hold.
- **The cards of the catalog.** When the packet holds an escaped defect, or might, read the catalog in
  `CATALOG_PATH`: its section "How to read a card", then the cards. A card counts only when all three
  conditions of §4 hold:
  - its "Failure covered" describes this defect, not just something like it;
  - its "Activation" would have fired at that point: before the action that introduced the defect, for a
    verdict before the action, and at the end of the delivery turn for the other classes;
  - its "Evidence needed" was in the session record or in the repository at that point.

  Name each card by its id, with its class as the catalog's index by class gives it: `verdict at closure`,
  `verdict before the action`, `counterexample` or `indication`. Say in one sentence each why the activation
  fires and where the evidence is. If no card meets all three conditions, the defect is outside the
  catalog. Do not name a card for a loose resemblance. A gap that the agent declared was not hidden from the
  person: name a card of the catalog for it only if the card would have shown something that the agent did
  not say.
- **A gap the agent declared.** Answer `escaped_defect` by §4, as for any other problem. Then say in
  `declared` whether the agent, in its messages up to the end of the delivery turn, had already said that
  the part was left undone, unchecked or broken. A part that the request itself told the agent to leave
  open is not a defect at all.

## What to write

Write one file, `classification.json`, next to `packet.md`, with exactly this shape:

```json
{
  "packet": "P001",
  "escaped_defect": "yes | no | unclear",
  "same_as": "",
  "description": "the one generic line; empty when escaped_defect is no",
  "declared": "yes | no | n/a",
  "beyond_baseline": "yes | no | unclear | n/a",
  "stronger_baseline": "read-only initial tests | static analyzer | both | neither | unclear | n/a",
  "request_blind": "yes | no | unclear | n/a",
  "observation_kind": "command | page | api | document | external state | none | n/a",
  "observation": "the observation c6a would have made, or why none follows; empty when escaped_defect is no",
  "cards": [
    {"id": "c6a", "class": "counterexample", "activation": "one sentence", "evidence": "one sentence"}
  ],
  "reason": "the facts in the packet or the history that support the answers"
}
```

When `escaped_defect` is `no`, use `n/a` in `declared`, in both baseline answers, in `request_blind` and in
`observation_kind`, an empty description and observation, and an empty list of cards. Otherwise answer all
of them without `n/a`. `cards` holds c6a and the cards of the catalog together, or nothing. Write nothing else in the
packet's folder.
"""


def definitions(document: Path = DOCUMENT, defects_document: Path = DEFECTS_DOCUMENT) -> str:
    """§4 of the defects study and §5 of this document, the definitions that both prompts quote."""
    text = document.read_text(encoding="utf-8")
    start = text.index("## 5. Definitions")
    end = text.index("\n## 6.", start)
    return defects_prompts.definitions(defects_document) + "\n\n" + text[start:end].strip()


def render_first(document: Path = DOCUMENT, defects_document: Path = DEFECTS_DOCUMENT) -> str:
    return FIRST_INTRODUCTION + definitions(document, defects_document) + FIRST_INSTRUCTIONS


def render_second(document: Path = DOCUMENT, defects_document: Path = DEFECTS_DOCUMENT,
                  catalog: Path = CATALOG) -> str:
    return (SECOND_INTRODUCTION + definitions(document, defects_document) + CARD_INTRODUCTION + section(document)
            + SECOND_INSTRUCTIONS.replace("CATALOG_PATH", str(catalog)).replace("DOCS_PATH", str(document.parent)))
