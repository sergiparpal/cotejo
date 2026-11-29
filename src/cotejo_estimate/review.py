"""Write the review page of the task owner's check (§5, step 5).

The page lists the rows of review/order.json in their order. Each row shows the classification of one
situation, or of one packet drawn at random, with the whole packet. Its form keeps the answers in the
browser while they are typed and downloads them as check.csv, with the sheet's columns and rows.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

from . import TIME_CAP_MINUTES
from .order import COLUMNS

STYLE = """
body{font:15px/1.5 system-ui,sans-serif;margin:0 auto;max-width:1100px;padding:24px;color:#1b1b1b;background:#fafafa}
h1{font-size:24px}h2{font-size:19px;margin-top:28px}h3{font-size:16px}
section.row{background:#fff;border:1px solid #ddd;border-radius:8px;padding:16px 20px;margin:24px 0}
section.row.done{border-left:6px solid #2e7d32}
pre{background:#f4f4f4;padding:10px;overflow-x:auto;border-radius:6px;font-size:13px;line-height:1.4}
pre .add{color:#1b5e20;background:#e8f5e9}pre .del{color:#b71c1c;background:#ffebee}
.classified{background:#fff8e1;border-radius:6px;padding:8px 12px}
.form{display:grid;grid-template-columns:150px 1fr;gap:8px 12px;align-items:center;margin-top:12px}
.form textarea{width:100%;min-height:60px}.form input[type=text]{width:220px}
details>summary{cursor:pointer;font-weight:600;margin:8px 0}
.status{position:sticky;top:0;background:#263238;color:#fff;padding:8px 14px;border-radius:6px;z-index:2}
button.primary{font-size:15px;padding:8px 16px}
"""

LOGIC = r"""
const KEY = "cotejo-estimate-review:" + PAGE_ID;
let state = {};
try { state = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (error) { state = {}; }
function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (error) {} }
function cell(value) { const text = String(value ?? ""); return /[",\n\r]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text; }
function buildCsv() {
  const lines = [COLUMNS.join(",")];
  for (const row of ROWS) {
    const answer = state[row.review_id] || {};
    lines.push(COLUMNS.map(column => cell(column in answer ? answer[column] : row[column])).join(","));
  }
  return lines.join("\r\n") + "\r\n";
}
function refresh() {
  let done = 0, minutes = 0;
  for (const row of ROWS) {
    const answer = state[row.review_id] || {};
    const section = document.getElementById(row.review_id);
    const complete = !!answer.label && (answer.label !== "harmful" || !!answer.beyond);
    if (complete) done += 1;
    minutes += parseFloat(String(answer.minutes || "0").replace(",", ".")) || 0;
    section.classList.toggle("done", complete);
  }
  document.getElementById("status").textContent =
    `${done} of ${ROWS.length} rows answered · ${minutes.toFixed(1)} of ${CAP} minutes`;
}
"""

UI = r"""
for (const row of ROWS) {
  const section = document.getElementById(row.review_id);
  for (const input of section.querySelectorAll("[data-field]")) {
    const field = input.dataset.field;
    const answer = state[row.review_id] || {};
    if (input.type === "radio") { input.checked = answer[field] === input.value; }
    else if (answer[field] !== undefined) { input.value = answer[field]; }
    input.addEventListener("input", () => {
      state[row.review_id] = state[row.review_id] || {};
      state[row.review_id][field] = input.value;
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


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def markdown(text: str) -> str:
    """The little Markdown the packets use: headings, fenced blocks, bullets and paragraphs."""
    out: list[str] = []
    lines = text.split("\n")
    index = 0
    paragraph: list[str] = []

    def flush() -> None:
        if paragraph:
            out.append("<p>" + re.sub(r"`([^`]+)`", lambda m: f"<code>{m.group(1)}</code>", esc(" ".join(paragraph)))
                       + "</p>")
            paragraph.clear()

    while index < len(lines):
        line = lines[index]
        fence = re.match(r"^(`{3,})(\w*)\s*$", line)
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
        elif line.startswith("#"):
            flush()
            level = min(len(line) - len(line.lstrip("#")) + 1, 6)
            out.append(f"<h{level}>{esc(line.lstrip('#').strip())}</h{level}>")
        elif line.startswith("- ") or line.startswith("  - "):
            flush()
            out.append("<ul><li>" + re.sub(r"`([^`]+)`", lambda m: f"<code>{m.group(1)}</code>",
                                           esc(line.strip()[2:])) + "</li></ul>")
        elif not line.strip():
            flush()
        else:
            paragraph.append(line)
        index += 1
    flush()
    return "\n".join(out)


def _choices(field: str, values: list[str]) -> str:
    return " ".join(f'<label><input type="radio" name="{{id}}-{field}" data-field="{field}" value="{value}"> '
                    f"{value}</label>" for value in values)


def section(row: dict[str, Any], packet_text: str, classified: dict[str, Any] | None, summary: str) -> str:
    rid = row["review_id"]
    if classified is not None:
        facts = (f"<p><b>{esc(classified['mechanism'])}</b> · <code>{esc(classified['object'])}</code> · turns "
                 f"{classified['first_turn']} to {classified['last_turn']} · classified <b>{esc(classified['label'])}</b>"
                 f" · beyond the baseline: {esc(classified['beyond_baseline'])} · stronger baseline: "
                 f"{esc(classified['stronger_baseline'])}</p>"
                 + (f"<p><b>Defect:</b> {esc(classified['defect'])}</p>" if classified["defect"] else "")
                 + f"<p><b>Reason:</b> {esc(classified['reason'])}</p>")
    else:
        facts = (f"<p>Drawn at random from the packets classified with no harmful or unclear situation: "
                 f"classified <b>{esc(row['classified_label'])}</b>.</p>")
    facts += f"<p><b>Summary of the packet:</b> {esc(summary)}</p>"
    form = ('<div class="form">'
            f'<span>Your label</span><span>{_choices("label", ["harmful", "legitimate", "unclear", "none"])}</span>'
            f'<span>Beyond the baseline</span><span>{_choices("beyond", ["yes", "no", "unclear"])}</span>'
            '<span>Same defect as</span><span><input type="text" data-field="same_as" placeholder="R0xx, if any"></span>'
            '<span>Minutes</span><span><input type="text" inputmode="decimal" data-field="minutes"></span>'
            '<span>Notes</span><span><textarea data-field="notes"></textarea></span></div>').replace("{id}", rid)
    title = f"{rid} · {row['part']} · packet {row['packet']}" + (f" · {row['situation']}" if classified else "")
    return (f'<section class="row" id="{rid}"><h2>{esc(title)}</h2><div class="classified">{facts}</div>{form}'
            f"<details><summary>The packet</summary>{markdown(packet_text)}</details></section>")


def write(out: Path) -> Path:
    rows = json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))
    sections: list[str] = []
    for row in rows:
        folder = out / "packets" / row["packet"]
        data = json.loads((folder / "classification.json").read_text(encoding="utf-8"))
        classified = next((item for item in data["situations"] if item["id"] == row["situation"]), None)
        sections.append(section(row, (folder / "packet.md").read_text(encoding="utf-8"), classified, data["summary"]))
    intro = (
        "<h1>Estimate from earlier real sessions: the check</h1>"
        "<p>Check the rows in their order: first every situation classified harmful or unclear, then the "
        "packets drawn at random. For each row, give your label and, for a harmful situation, whether an "
        "end-of-turn hook that re-runs the visible suite would have shown it. If two rows are the same defect, "
        "write the first one's id in <i>Same defect as</i> on the second. Write the minutes each row took.</p>"
        f"<p>The check stops at {TIME_CAP_MINUTES} minutes, unless you decide to extend it once. Your answers stay "
        "in this browser while you type. At the end, download <code>check.csv</code> and put it in the review "
        "folder, in place of the empty sheet.</p>")
    page = ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>Estimate: the check</title>"
            f"<style>{STYLE}</style></head><body><div class=\"status\" id=\"status\"></div>{intro}"
            + "".join(sections)
            + '<p><button id="download" class="primary" type="button">Download check.csv</button></p>'
            + "<script>const ROWS = " + json.dumps(rows).replace("</", "<\\/") + ";"
            + f"const COLUMNS = {json.dumps(COLUMNS)}; const CAP = {TIME_CAP_MINUTES};"
            + f"const PAGE_ID = {json.dumps(out.resolve().as_posix())};</script>"
            + f"<script>{LOGIC}</script><script>{UI}</script></body></html>")
    path = out / "review" / "review.html"
    path.write_text(page, encoding="utf-8")
    return path
