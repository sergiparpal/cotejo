"""cotejo-outcome: the steps of docs/observed-outcome-later-sessions.md §4, §6 and §7.

    cotejo-outcome count PROJECTS REPOSITORIES MANIFEST         count the session files, by name only
    cotejo-outcome copy PROJECTS HISTORY REPOSITORIES MANIFEST TARGET   copy the corpus once, at the cut-off
    cotejo-outcome items CORPUS OUT        build the items of the first classification and its prompt
    cotejo-outcome packets CORPUS OUT      after the first classification, build the packets and the second prompt
    cotejo-outcome prompt first|second [FILE]   write one of the two prompts
    cotejo-outcome order OUT               check the second classification, fix the order and write the sheet
    cotejo-outcome review OUT              write the review page for the task owner's check
    cotejo-outcome table OUT LETTERS       apply the rules of §7 to the filled sheet

PROJECTS is the host's folder of sessions, ~/.claude/projects, and HISTORY its file history,
~/.claude/file-history. REPOSITORIES is the private file of letters and roots, and MANIFEST the manifest of
the estimate's copy, whose sessions are left out. TARGET is a new folder under private/; the copy writes
the corpus into TARGET/corpus, with the manifest, sessions.tsv and corpus.json next to it. CORPUS is that
TARGET/corpus. OUT is a folder under private/, which Git ignores. LETTERS is the copy's sessions.tsv.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from . import corpus as stage_corpus
from . import items as stage
from . import order, packets, prompts, review, table


def run_count(projects: Path, repositories: Path, manifest: Path, today: date) -> int:
    result = stage_corpus.count(projects, stage_corpus.read_repositories(repositories),
                                stage_corpus.estimate_sessions(manifest), today)
    print("session files not in the estimate's copy, by repository: "
          + ", ".join(f"{letter} {number}" for letter, number in result["by_letter"].items()))
    print(f"total: {result['total']} of {result['corpus_size']}; today {result['today']}, "
          f"date limit {result['date_limit']}")
    print(f"the corpus closes: {result['reason']}" if result["closes"] else "the corpus does not close yet")
    return 0


def run_copy(projects: Path, history: Path, repositories: Path, manifest: Path, target: Path) -> int:
    result = stage_corpus.copy(projects, history, stage_corpus.read_repositories(repositories),
                               stage_corpus.estimate_sessions(manifest), target)
    print(f"cut-off: {result['cut_off']}")
    print("sessions copied, by repository: "
          + ", ".join(f"{letter} {number}" for letter, number in result["by_letter"].items())
          + f"; total {result['sessions']}")
    print("left out: " + ", ".join(f"{reason} {number}" for reason, number in result["skipped"].items()))
    print(f"files: {result['files']}, bytes: {result['bytes']}, changed while copied: {result['changed_while_copied']}")
    print(f"manifest sha256: {result['manifest_sha256']}")
    return 0


def run_items(corpus: Path, out: Path, check_git: bool) -> int:
    if out.exists() and any(out.iterdir()):
        print(f"{out} is not empty: the items are written into a new folder", file=sys.stderr)
        return 2
    analyses = stage.read_corpus(corpus, check_git)
    out.mkdir(parents=True, exist_ok=True)
    summary = stage.write(out, analyses)
    (out / "first-prompt.md").write_text(prompts.render_first(), encoding="utf-8")
    print(f"sessions: {summary['sessions']}; left out: {summary['excluded']}")
    print(f"delivery turns in the sessions kept: {summary['delivery_turns']}")
    print(f"items: {summary['items']} ({summary['next_session']} with a follow-up in the next session); "
          f"batches: {summary['batches']}")
    return 0


def run_packets(corpus: Path, out: Path, check_git: bool) -> int:
    analyses = stage.read_corpus(corpus, check_git)
    summary = packets.write(out, analyses, check_git)
    (out / "second-prompt.md").write_text(prompts.render_second(), encoding="utf-8")
    print(f"items sent on: {summary['items_on']}; packets: {summary['packets']}; batches: {summary['batches']}")
    print(f"packet sizes: median {summary['median']} characters, largest {summary['largest']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cotejo-outcome", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("count", help="count the session files, by name only")
    for name in ("projects", "repositories", "manifest"):
        one.add_argument(name, type=Path)
    one.add_argument("--today", type=date.fromisoformat, default=None, help="the day of the count (YYYY-MM-DD)")
    one = commands.add_parser("copy", help="copy the corpus once, at the cut-off")
    for name in ("projects", "history", "repositories", "manifest", "target"):
        one.add_argument(name, type=Path)
    for name, text in (("items", "build the items and the first prompt"),
                       ("packets", "build the packets and the second prompt")):
        one = commands.add_parser(name, help=text)
        one.add_argument("corpus", type=Path)
        one.add_argument("out", type=Path)
        one.add_argument("--no-git", action="store_true", help="do not ask the repositories' Git history")
    one = commands.add_parser("prompt", help="write one of the two prompts")
    one.add_argument("which", choices=["first", "second"])
    one.add_argument("file", type=Path, nargs="?")
    for name, text in (("order", "check the second classification and fix the order"),
                       ("review", "write the review page")):
        one = commands.add_parser(name, help=text)
        one.add_argument("out", type=Path)
    one = commands.add_parser("table", help="apply the rules of §7")
    one.add_argument("out", type=Path)
    one.add_argument("letters", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "count":
            return run_count(args.projects, args.repositories, args.manifest, args.today or date.today())
        if args.command == "copy":
            return run_copy(args.projects, args.history, args.repositories, args.manifest, args.target)
        if args.command == "items":
            return run_items(args.corpus, args.out, not args.no_git)
        if args.command == "packets":
            return run_packets(args.corpus, args.out, not args.no_git)
        if args.command == "prompt":
            text = prompts.render_first() if args.which == "first" else prompts.render_second()
            if args.file:
                args.file.write_text(text, encoding="utf-8")
            else:
                sys.stdout.write(text)
            return 0
        if args.command == "order":
            counts = order.write(args.out)
            print(f"rows: {counts['rows']} ("
                  + ", ".join(f"{part} {number}" for part, number in counts["parts"].items())
                  + f"); candidates of c6a: {counts['c6a_candidates']}; leading cards of the catalog: "
                  + (", ".join(f"{card} {number}" for card, number in counts["leading"].items()) or "none"))
            return 0
        if args.command == "review":
            print(review.write(args.out))
            return 0
        result = table.write(args.out, args.letters)
        print(f"outcome: {result['outcome']} (c6a's Q = {result['c6a']['q']}; threshold {result['threshold']})")
        return 0
    except (ValueError, FileExistsError, FileNotFoundError) as error:
        print(f"cotejo-outcome: {error}", file=sys.stderr)
        return 1
