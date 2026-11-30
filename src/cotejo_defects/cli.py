"""cotejo-defects: the steps of docs/defects-real-sessions.md §5 and §6.

    cotejo-defects items CORPUS OUT        build the items of the first classification and its prompt
    cotejo-defects packets CORPUS OUT      after the first classification, build the packets and the second prompt
    cotejo-defects prompt first|second [FILE]   write one of the two prompts
    cotejo-defects order OUT               check the second classification, fix the order and write the sheet
    cotejo-defects review OUT              write the review page for the task owner's check
    cotejo-defects table OUT LETTERS       apply the rules of §6 to the filled sheet

CORPUS is the estimate's copy of the corpus, with `projects/<project>/<session>.jsonl` and their folders.
OUT is a folder under private/, which Git ignores. LETTERS is the private sessions.tsv that names each
repository by letter.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import order, packets, prompts, review, table
from . import items as stage


def run_items(corpus: Path, out: Path, check_git: bool) -> int:
    if out.exists() and any(out.iterdir()):
        print(f"{out} is not empty: the items are written into a new folder", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    analyses = stage.read_corpus(corpus, check_git)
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
    parser = argparse.ArgumentParser(prog="cotejo-defects", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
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
    one = commands.add_parser("table", help="apply the rules of §6")
    one.add_argument("out", type=Path)
    one.add_argument("letters", type=Path)
    args = parser.parse_args(argv)
    try:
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
            print(f"rows: {counts['rows']} (card {counts['card']}, outside {counts['outside']}, "
                  f"no-problem {counts['no_problem']}); leading cards: "
                  + (", ".join(f"{card} {number}" for card, number in counts["leading"].items()) or "none"))
            return 0
        if args.command == "review":
            print(review.write(args.out))
            return 0
        result = table.write(args.out, args.letters)
        best = next(iter(result["q"].items()), ("none", 0))
        print(f"outcome: {result['outcome']} (highest Q = {best[1]}, {best[0]}; threshold {result['threshold']})")
        return 0
    except (ValueError, FileExistsError, FileNotFoundError) as error:
        print(f"cotejo-defects: {error}", file=sys.stderr)
        return 1
