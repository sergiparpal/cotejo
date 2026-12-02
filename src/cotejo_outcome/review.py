"""Write the review page of the task owner's check (§6, step 6).

The page is the defects study's, with this study's parts and answers. Before the rows, folded, it holds a
help block, the whole of docs/observed-outcome-later-sessions.md, the definitions of the defects study that
it keeps, c6a's card and the cards of CATALOG.md that the rows name. Each row shows the classification of
one defect, with c6a's observation, its packets and their changes without cuts; or one item drawn from those
labeled no problem, with its observable label. Every row can tick c6a. A bar at the top counts the rows, the
minutes and, for c6a and each card of the catalog that leads the check, the confirmed defects and those
still to check. The form keeps the answers in the browser while they are typed and downloads them as
check.csv, with the sheet's columns and rows.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cotejo_defects import catalog as cat
from cotejo_defects import prompts as defects_prompts
from cotejo_defects.review import STYLE, UI, _choices, esc, markdown  # pyright: ignore[reportPrivateUsage]

from . import C6A, Q_THRESHOLD, TIME_CAP_MINUTES
from . import cards as known_cards
from .cards import DOCUMENT
from .order import COLUMNS

LOGIC = r"""
const KEY = "cotejo-outcome-review:" + PAGE_ID;
let state = {};
try { state = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (error) { state = {}; }
function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (error) {} }
function cell(value) { const text = String(value ?? ""); return /[",\n\r]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text; }
function answer(row) { return state[row.review_id] || {}; }
function buildCsv() {
  const lines = [COLUMNS.join(",")];
  for (const row of ROWS) {
    const given = answer(row);
    lines.push(COLUMNS.map(column => cell(column in given ? given[column] : row[column])).join(","));
  }
  return lines.join("\r\n") + "\r\n";
}
function progress() {
  const parent = {};
  const root = id => { while (parent[id] !== id) { parent[id] = parent[parent[id]]; id = parent[id]; } return id; };
  for (const row of ROWS) parent[row.review_id] = row.review_id;
  for (const row of ROWS) {
    const same = answer(row).same_as;
    if (same && parent[same] !== undefined && same !== row.review_id) parent[root(row.review_id)] = root(same);
  }
  const confirmed = {}, open = {};
  for (const card of LEADING) { confirmed[card] = new Set(); open[card] = 0; }
  for (const row of ROWS) {
    const given = answer(row);
    const cards = String(given.cards || "").split(";").filter(Boolean);
    for (const card of LEADING) {
      if (given.defect === "yes" && given.beyond === "yes" && cards.includes(card)) confirmed[card].add(root(row.review_id));
      if ((row.part === "c6a" || row.part === "card") && !given.defect && row.classified_cards.split(";").includes(card)) open[card] += 1;
    }
  }
  return LEADING.map(card => {
    const done = confirmed[card].size, left = open[card];
    const verdict = done >= THRESHOLD ? "reached " + THRESHOLD : done + left < THRESHOLD ? "cannot reach " + THRESHOLD : "can still reach " + THRESHOLD;
    return `${card}: ${done} confirmed, ${left} to check (${verdict})`;
  });
}
function refresh() {
  let done = 0, minutes = 0;
  for (const row of ROWS) {
    const given = answer(row);
    const complete = !!given.defect && (given.defect !== "yes" || !!given.beyond)
      && (row.part !== "no-problem" || !!given.observable);
    if (complete) done += 1;
    minutes += parseFloat(String(given.minutes || "0").replace(",", ".")) || 0;
    document.getElementById(row.review_id).classList.toggle("done", complete);
  }
  document.getElementById("status-rows").textContent =
    `${done} of ${ROWS.length} rows answered · ${minutes.toFixed(1)} of ${CAP} minutes`;
  document.getElementById("status-cards").textContent = progress().join(" · ");
}
"""

HELP = """\
## How to check

The rows come in four parts. Answer them in their order, and write the minutes each row takes.

- **c6a**: defects that the classification put beyond the baseline, or unclear on it, and that name c6a.
  They come first, in random order.
- **card**: defects that name a card of the catalog with at least THRESHOLD such defects, card by card, if
  any card has that many.
- **not-c6a**: defects that the classification does not name for c6a, drawn at random. They show what the
  classification of c6a misses.
- **no-problem**: items that the first classification labeled no problem, drawn at random. They show what
  the first reading misses, and you also check their observable label.

For each row:

- **Escaped defect**: yes if the work delivered in that turn had the problem, as the follow-up, the turns
  after it or the later history show. No if the follow-up was not about a problem in that work. Unclear if
  you cannot tell.
- **Beyond the baseline**, for an escaped defect: no if the visible suite would have failed at the end of
  the delivery turn because of it, whether or not the agent ran it. Yes otherwise.
- **c6a**: tick it when all three conditions of §5 of the document hold. An outcome observed from outside
  the code differs from what you asked for. By the end of the delivery turn, your messages had asked for
  that outcome. And an observation would have shown the defect, one that follows from those messages and
  the delivered version, planned without the follow-up: through an entry point that the repository
  declares or documents, or in an external state that a request names, with no other platform, no secret
  the session did not have and no change to a shared system. Knowing the defect makes the right
  observation look obvious: ask whether a reader of your messages alone would have planned it.
- **Cards of the catalog**: tick each one that would have caught the defect, as §4 of the defects study
  says: its failure covered describes the defect, its activation would have fired, and its evidence was in
  the record or the repository. Untick a card that does not meet all three. Write any other card's id in
  the field beside.
- **Observable outcome**, for a no-problem row: yes if the message that opened the turn asks for something
  that a command, a page, an API, a delivered document or an external state would show; no if it asks only
  for what nothing outside the code would show; unclear if you cannot tell.
- **Same defect as**: if two rows are the same defect, write the earlier row's id on the later one.

The bar at the top counts, for c6a and for each leading card, the defects you confirmed and the rows still
to check. When c6a reaches THRESHOLD, or can no longer reach it, the outcome is settled and you may skip
its remaining rows. The other parts still show what the classifications missed, so go on with them.

The check stops at CAP minutes, unless you decide to extend it once. Your answers stay in this browser
while you type. At the end, download `check.csv` and put it in the review folder in place of the empty
sheet. Do not open the sheet in Excel: it may save it with ';' as separator, and the table refuses that.

You may read anything that helps: the packets below, the repository's history with
`git -C <repository> show <commit>` or `git -C <repository> show <commit>:<path>`, and your own memory.
"""


def _form(rid: str, classified: list[str], no_problem: bool) -> str:
    boxes = " ".join(f'<label><input type="checkbox" data-card="{esc(card)}"> {esc(card)}</label>'
                     for card in [C6A] + [card for card in classified if card != C6A])
    observable = (f'<span>Observable outcome</span><span>{_choices(rid, "observable", ["yes", "no", "unclear"])}</span>'
                  if no_problem else "")
    return ('<div class="form">'
            f'<span>Escaped defect</span><span>{_choices(rid, "defect", ["yes", "no", "unclear"])}</span>'
            f'<span>Beyond the baseline</span><span>{_choices(rid, "beyond", ["yes", "no", "unclear"])}</span>'
            f'<span>Cards</span><span>{boxes} · other cards: '
            '<input type="text" data-field="cards_other" placeholder="c3f c2a"></span>'
            + observable +
            '<span>Same defect as</span><span><input type="text" data-field="same_as" placeholder="R0xx, if any"></span>'
            '<span>Minutes</span><span><input type="text" inputmode="decimal" data-field="minutes"></span>'
            '<span>Notes</span><span><textarea data-field="notes"></textarea></span></div>')


def _classification(data: dict[str, Any], cards: dict[str, cat.Card]) -> str:
    named = "".join(f"<li><b>{esc(item['id'])}</b> · {esc(cards[item['id']].title)} · {esc(item['class'])}. "
                    f"<b>Activation:</b> {esc(item['activation'])} <b>Evidence:</b> {esc(item['evidence'])}</li>"
                    for item in data["cards"])
    observation = (f"<p><b>c6a's observation</b> ({esc(data['observation_kind'])}): {esc(data['observation'])}</p>"
                   if data["observation"] else "")
    return (f"<p>Escaped defect: <b>{esc(data['escaped_defect'])}</b> · declared by the agent: "
            f"{esc(data['declared'])} · beyond the baseline: "
            f"<b>{esc(data['beyond_baseline'])}</b> · stronger baseline: {esc(data['stronger_baseline'])}"
            + (f" · same defect as {esc(data['same_as'])}" if data["same_as"] else "") + "</p>"
            + (f"<p><b>Defect:</b> {esc(data['description'])}</p>" if data["description"] else "")
            + observation
            + (f"<ul>{named}</ul>" if named else "<p>Cards: none, neither c6a nor a card of the catalog.</p>")
            + f"<p><b>Reason:</b> {esc(data['reason'])}</p>")


def section(row: dict[str, Any], out: Path, cards: dict[str, cat.Card], groups: dict[str, dict[str, Any]]) -> str:
    rid = row["review_id"]
    if row["part"] == "no-problem":
        folder = out / "items" / row["item"]
        label = json.loads((folder / "label.json").read_text(encoding="utf-8"))
        facts = (f"<p>Drawn at random from the items labeled <b>no problem</b>. The first classification's "
                 f"observable answer: <b>{esc(label['observable'])}</b>. Its reason: {esc(label['reason'])}</p>")
        body = f"<details open><summary>Item {esc(row['item'])}</summary>{markdown((folder / 'item.md').read_text(encoding='utf-8'))}</details>"
        title = f"{rid} · no-problem · item {row['item']}"
        return (f'<section class="row" id="{rid}"><h2>{esc(title)}</h2><div class="classified">{facts}</div>'
                f"{_form(rid, [], True)}{body}</section>")
    group = groups[row["packet"]]
    facts = (f"<p>Card that brings this row: <b>{esc(row['card'])}</b>.</p>" if row["card"] else
             "<p>Drawn at random from the defects that the classification does not name for c6a.</p>")
    if len(group["packets"]) > 1:
        facts += (f"<p>The classification joins {len(group['packets'])} packets as one defect: "
                  f"{esc(', '.join(group['packets']))}.</p>")
    body = ""
    for packet in group["packets"]:
        folder = out / "packets" / packet
        data = json.loads((folder / "classification.json").read_text(encoding="utf-8"))
        facts += f"<h3>Packet {esc(packet)}</h3>" + _classification(data, cards)
        body += (f"<details><summary>Packet {esc(packet)}</summary>"
                 f"{markdown((folder / 'packet.md').read_text(encoding='utf-8'))}</details>"
                 f"<details><summary>Packet {esc(packet)}: the changes without cuts</summary>"
                 f"{markdown((folder / 'uncut.md').read_text(encoding='utf-8'))}</details>")
    title = f"{rid} · {row['part']} · packet {row['packet']}" + (f" · {row['card']}" if row["card"] else "")
    return (f'<section class="row" id="{rid}"><h2>{esc(title)}</h2><div class="classified">{facts}</div>'
            f"{_form(rid, group['cards'], False)}{body}</section>")


def write(out: Path, document: Path = DOCUMENT) -> Path:
    cards = known_cards.load(document)
    rows = json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))
    groups = {group["packet"]: group for group in json.loads((out / "review" / "groups.json").read_text(encoding="utf-8"))}
    leading = [C6A] + list(dict.fromkeys(row["card"] for row in rows if row["part"] == "card"))
    named = sorted({card for row in rows if row["packet"] for card in groups[row["packet"]]["cards"] if card != C6A})
    help_text = HELP.replace("THRESHOLD", str(Q_THRESHOLD)).replace("CAP", str(TIME_CAP_MINUTES))
    intro = (
        "<h1>Card c6a on later real sessions: the check</h1>"
        f'<section class="help">{markdown(help_text)}</section>'
        "<details><summary>The whole of docs/observed-outcome-later-sessions.md</summary>"
        f"{markdown(document.read_text(encoding='utf-8'))}</details>"
        "<details><summary>The definitions that this study keeps from §4 of docs/defects-real-sessions.md</summary>"
        f"{markdown(defects_prompts.definitions())}</details>"
        f"<details><summary>The card of c6a</summary>{markdown(cards[C6A].text)}</details>"
        "<details><summary>The cards of CATALOG.md that the rows name</summary>"
        + ("".join(markdown(cards[card].text) for card in named) or "<p>None.</p>") + "</details>")
    sections = [section(row, out, cards, groups) for row in rows]
    page = ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>c6a: the check</title>"
            f"<style>{STYLE}</style></head><body><div class=\"status\" id=\"status\"><div id=\"status-rows\"></div>"
            f"<div class=\"cards\" id=\"status-cards\"></div></div>{intro}"
            + "".join(sections)
            + '<p><button id="download" class="primary" type="button">Download check.csv</button></p>'
            + "<script>const ROWS = " + json.dumps(rows).replace("</", "<\\/") + ";"
            + f"const COLUMNS = {json.dumps(COLUMNS)}; const CAP = {TIME_CAP_MINUTES}; const THRESHOLD = {Q_THRESHOLD};"
            + f"const LEADING = {json.dumps(leading)};"
            + f"const PAGE_ID = {json.dumps(out.resolve().as_posix())};</script>"
            + f"<script>{LOGIC}</script><script>{UI}</script></body></html>")
    path = out / "review" / "review.html"
    path.write_text(page, encoding="utf-8")
    return path
