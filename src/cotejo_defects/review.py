"""Write the review page of the task owner's check (§5, step 6).

The page lists the rows of review/order.json in their order. Before them, folded, it holds a help block,
the whole of docs/defects-real-sessions.md and the cards of CATALOG.md that the rows name. Each row shows
the classification of one defect, with its packets and their changes without cuts, or one item drawn from
those labeled no problem. A bar at the top counts the rows, the minutes and, for each card that leads the
check, its confirmed defects and those still to check. The form keeps the answers in the browser while they
are typed and downloads them as check.csv, with the sheet's columns and rows.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

from . import Q_THRESHOLD, TIME_CAP_MINUTES
from . import catalog as cat
from .order import COLUMNS
from .prompts import DOCUMENT

STYLE = """
body{font:15px/1.5 system-ui,sans-serif;margin:0 auto;max-width:1100px;padding:24px;color:#1b1b1b;background:#fafafa}
h1{font-size:24px}h2{font-size:19px;margin-top:28px}h3{font-size:16px}h4{font-size:15px}
section.row,section.help{background:#fff;border:1px solid #ddd;border-radius:8px;padding:16px 20px;margin:24px 0}
section.row.done{border-left:6px solid #2e7d32}
pre{background:#f4f4f4;padding:10px;overflow-x:auto;border-radius:6px;font-size:13px;line-height:1.4}
pre .add{color:#1b5e20;background:#e8f5e9}pre .del{color:#b71c1c;background:#ffebee}
table{border-collapse:collapse;margin:8px 0}td,th{border:1px solid #ccc;padding:4px 8px;vertical-align:top}
.classified{background:#fff8e1;border-radius:6px;padding:8px 12px}
.form{display:grid;grid-template-columns:170px 1fr;gap:8px 12px;align-items:center;margin-top:12px}
.form textarea{width:100%;min-height:60px}.form input[type=text]{width:260px}
details>summary{cursor:pointer;font-weight:600;margin:8px 0}
.status{position:sticky;top:0;background:#263238;color:#fff;padding:8px 14px;border-radius:6px;z-index:2}
.status .cards{font-size:13px;margin-top:4px}
button.primary{font-size:15px;padding:8px 16px}
"""

LOGIC = r"""
const KEY = "cotejo-defects-review:" + PAGE_ID;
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
      if (row.part === "card" && !given.defect && row.classified_cards.split(";").includes(card)) open[card] += 1;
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
    const complete = !!given.defect && (given.defect !== "yes" || !!given.beyond);
    if (complete) done += 1;
    minutes += parseFloat(String(given.minutes || "0").replace(",", ".")) || 0;
    document.getElementById(row.review_id).classList.toggle("done", complete);
  }
  document.getElementById("status-rows").textContent =
    `${done} of ${ROWS.length} rows answered · ${minutes.toFixed(1)} of ${CAP} minutes`;
  document.getElementById("status-cards").textContent = progress().join(" · ");
}
"""

UI = r"""
function collectCards(section, rid) {
  const ids = new Set();
  for (const box of section.querySelectorAll("input[data-card]")) if (box.checked) ids.add(box.dataset.card);
  const other = section.querySelector("[data-field='cards_other']");
  for (const id of String(other ? other.value : "").split(/[\s,;]+/)) if (id) ids.add(id.trim());
  state[rid].cards = Array.from(ids).sort().join(";");
}
for (const row of ROWS) {
  const rid = row.review_id;
  const section = document.getElementById(rid);
  const given = answer(row);
  const chosen = String(given.cards || "").split(";").filter(Boolean);
  for (const box of section.querySelectorAll("input[data-card]")) {
    box.checked = chosen.includes(box.dataset.card);
    box.addEventListener("change", () => { state[rid] = state[rid] || {}; collectCards(section, rid); save(); refresh(); });
  }
  for (const input of section.querySelectorAll("[data-field]")) {
    const field = input.dataset.field;
    if (input.type === "radio") { input.checked = given[field] === input.value; }
    else if (given[field] !== undefined) { input.value = given[field]; }
    input.addEventListener("input", () => {
      state[rid] = state[rid] || {};
      state[rid][field] = input.value;
      if (field === "cards_other") collectCards(section, rid);
      save(); refresh();
    });
  }
}
document.getElementById("download").addEventListener("click", () => {
  const blob = new Blob([buildCsv()], { type: "text/csv;charset=utf-8" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "check.csv";
  link.click();
});
refresh();
"""

HELP = """\
## How to check

The rows come in three parts. Answer them in their order, and write the minutes each row takes.

- **card**: defects that the classification put beyond the baseline, or unclear on it, and that name a card
  with at least THRESHOLD such defects. They come card by card, from the card with the most down. A row
  may name several cards: you check it once, for all of them.
- **outside**: defects classified outside the catalog, drawn at random. They show what the mapping to
  cards misses.
- **no-problem**: items that the first classification labeled no problem, drawn at random. They show what
  the first reading misses.

For each row:

- **Escaped defect**: yes if the work delivered in that turn had the problem, as the follow-up, the turns
  after it or the later history show. No if the follow-up was not about a problem in that work. Unclear if
  you cannot tell.
- **Beyond the baseline**, for an escaped defect: no if the visible suite would have failed at the end of
  the delivery turn because of it, whether or not the agent ran it. Yes otherwise.
- **Cards**: tick each card that would have caught the defect, as §4 of the document says: its failure
  covered describes the defect, its activation would have fired, and its evidence was in the record or the
  repository. Untick a card that does not meet all three. Write any other card's id in the field beside.
- **Same defect as**: if two rows are the same defect, write the earlier row's id on the later one.

The bar at the top counts, for each leading card, the defects you confirmed and the rows still to check.
When a card reaches THRESHOLD, or can no longer reach it, you may skip its remaining rows; a row that also
names another card that can still reach THRESHOLD is still worth checking.

The check stops at CAP minutes, unless you decide to extend it once. Your answers stay in this browser
while you type. At the end, download `check.csv` and put it in the review folder in place of the empty
sheet. Do not open the sheet in Excel: it may save it with ';' as separator, and the table refuses that.

You may read anything that helps: the packets below, the repository's history with
`git -C <repository> show <commit>` or `git -C <repository> show <commit>:<path>`, and your own memory.
"""


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def inline(text: str) -> str:
    """Escape a line and render its inline code, bold, italics and links."""
    parts = re.split(r"(`[^`]+`)", text)
    out: list[str] = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            out.append(f"<code>{esc(part[1:-1])}</code>")
            continue
        piece = esc(part)
        piece = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", piece)
        piece = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", piece)
        piece = re.sub(r"(?<![\w*])\*([^*]+)\*(?![\w*])", r"<i>\1</i>", piece)
        out.append(piece)
    return "".join(out)


def markdown(text: str) -> str:
    """The Markdown of the packets, the document and the cards: headings, fences, tables, lists, paragraphs."""
    out: list[str] = []
    lines = text.split("\n")
    index = 0
    paragraph: list[str] = []

    def flush() -> None:
        if paragraph:
            out.append("<p>" + inline(" ".join(item.strip() for item in paragraph)) + "</p>")
            paragraph.clear()

    while index < len(lines):
        line = lines[index]
        fence = re.match(r"^\s*(`{3,})(\w*)\s*$", line)
        list_item = re.match(r"^(\s*)(?:[-*]|\d+\.) (.*)$", line)
        if fence:
            flush()
            ticks, language = fence.group(1), fence.group(2)
            body: list[str] = []
            index += 1
            while index < len(lines) and lines[index].strip() != ticks:
                body.append(lines[index])
                index += 1
            rendered = []
            for item in body:
                css = ("add" if item.startswith("+") else "del" if item.startswith("-") else "") if language == "diff" else ""
                rendered.append(f'<span class="{css}">{esc(item)}</span>' if css else esc(item))
            out.append("<pre>" + "\n".join(rendered) + "</pre>")
        elif line.startswith("|") and line.rstrip().endswith("|"):
            flush()
            table: list[list[str]] = []
            while index < len(lines) and lines[index].startswith("|"):
                cells = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                    table.append(cells)
                index += 1
            index -= 1
            if table:
                head = "".join(f"<th>{inline(cell)}</th>" for cell in table[0])
                body_rows = "".join("<tr>" + "".join(f"<td>{inline(cell)}</td>" for cell in row) + "</tr>"
                                    for row in table[1:])
                out.append(f"<table><tr>{head}</tr>{body_rows}</table>")
        elif line.startswith("#"):
            flush()
            level = min(len(line) - len(line.lstrip("#")) + 1, 6)
            out.append(f"<h{level}>{inline(line.lstrip('#').strip())}</h{level}>")
        elif list_item:
            flush()
            depth = len(list_item.group(1)) // 2
            content = [list_item.group(2)]
            while (index + 1 < len(lines) and lines[index + 1].startswith(" ") and lines[index + 1].strip()
                   and not re.match(r"^\s*(?:(?:[-*]|\d+\.) |`{3,})", lines[index + 1])):
                index += 1
                content.append(lines[index].strip())
            out.append(f'<ul style="margin:0 0 0 {depth * 20}px"><li>{inline(" ".join(content))}</li></ul>')
        elif not line.strip():
            flush()
        elif line.startswith("<a id="):
            pass
        else:
            paragraph.append(line)
        index += 1
    flush()
    return "\n".join(out)


def _choices(rid: str, field: str, values: list[str]) -> str:
    return " ".join(f'<label><input type="radio" name="{rid}-{field}" data-field="{field}" value="{value}"> '
                    f"{value}</label>" for value in values)


def _form(rid: str, classified: list[str]) -> str:
    boxes = " ".join(f'<label><input type="checkbox" data-card="{esc(card)}"> {esc(card)}</label>'
                     for card in classified) or "<i>none classified</i>"
    return ('<div class="form">'
            f'<span>Escaped defect</span><span>{_choices(rid, "defect", ["yes", "no", "unclear"])}</span>'
            f'<span>Beyond the baseline</span><span>{_choices(rid, "beyond", ["yes", "no", "unclear"])}</span>'
            f'<span>Cards</span><span>{boxes} · other cards: '
            '<input type="text" data-field="cards_other" placeholder="c3f c2a"></span>'
            '<span>Same defect as</span><span><input type="text" data-field="same_as" placeholder="R0xx, if any"></span>'
            '<span>Minutes</span><span><input type="text" inputmode="decimal" data-field="minutes"></span>'
            '<span>Notes</span><span><textarea data-field="notes"></textarea></span></div>')


def _classification(data: dict[str, Any], cards: dict[str, cat.Card]) -> str:
    named = "".join(f"<li><b>{esc(item['id'])}</b> · {esc(cards[item['id']].title)} · {esc(item['class'])}. "
                    f"<b>Activation:</b> {esc(item['activation'])} <b>Evidence:</b> {esc(item['evidence'])}</li>"
                    for item in data["cards"])
    return (f"<p>Escaped defect: <b>{esc(data['escaped_defect'])}</b> · declared by the agent: "
            f"{esc(data['declared'])} · beyond the baseline: "
            f"<b>{esc(data['beyond_baseline'])}</b> · stronger baseline: {esc(data['stronger_baseline'])}"
            + (f" · same defect as {esc(data['same_as'])}" if data["same_as"] else "") + "</p>"
            + (f"<p><b>Defect:</b> {esc(data['description'])}</p>" if data["description"] else "")
            + (f"<ul>{named}</ul>" if named else "<p>Cards: none, outside the catalog.</p>")
            + f"<p><b>Reason:</b> {esc(data['reason'])}</p>")


def section(row: dict[str, Any], out: Path, cards: dict[str, cat.Card], groups: dict[str, dict[str, Any]]) -> str:
    rid = row["review_id"]
    if row["part"] == "no-problem":
        folder = out / "items" / row["item"]
        label = json.loads((folder / "label.json").read_text(encoding="utf-8"))
        facts = (f"<p>Drawn at random from the items labeled <b>no problem</b>. The first classification's reason: "
                 f"{esc(label['reason'])}</p>")
        body = f"<details open><summary>Item {esc(row['item'])}</summary>{markdown((folder / 'item.md').read_text(encoding='utf-8'))}</details>"
        title = f"{rid} · no-problem · item {row['item']}"
        return (f'<section class="row" id="{rid}"><h2>{esc(title)}</h2><div class="classified">{facts}</div>'
                f"{_form(rid, [])}{body}</section>")
    group = groups[row["packet"]]
    facts = (f"<p>Card that brings this row: <b>{esc(row['card'])}</b>. </p>" if row["card"] else
             "<p>Drawn at random from the defects classified outside the catalog.</p>")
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
            f"{_form(rid, group['cards'])}{body}</section>")


def write(out: Path, document: Path = DOCUMENT) -> Path:
    cards = cat.load()
    rows = json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))
    groups = {group["packet"]: group for group in json.loads((out / "review" / "groups.json").read_text(encoding="utf-8"))}
    leading = list(dict.fromkeys(row["card"] for row in rows if row["part"] == "card"))
    named = sorted({card for row in rows if row["packet"] for card in groups[row["packet"]]["cards"]})
    help_text = (HELP.replace("THRESHOLD", str(Q_THRESHOLD)).replace("CAP", str(TIME_CAP_MINUTES)))
    intro = (
        "<h1>The defects of earlier real sessions: the check</h1>"
        f'<section class="help">{markdown(help_text)}</section>'
        "<details><summary>The whole of docs/defects-real-sessions.md</summary>"
        f"{markdown(document.read_text(encoding='utf-8'))}</details>"
        "<details><summary>The cards of CATALOG.md that the rows name</summary>"
        + "".join(markdown(cards[card].text) for card in named) + "</details>")
    sections = [section(row, out, cards, groups) for row in rows]
    page = ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>Defects: the check</title>"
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
