"""cotejo-estimate: the steps of docs/estimate-real-sessions.md §5 and §6.

    cotejo-estimate scan CORPUS OUT        pre-filter the copied corpus and write the packets
    cotejo-estimate prompt [FILE]          write the classifier's prompt
    cotejo-estimate order OUT              check the classifications, fix the order and write the sheet
    cotejo-estimate review OUT             write the review page for the task owner's check
    cotejo-estimate table OUT LETTERS      apply the rules of §6 to the filled sheet

CORPUS is the copy made at the cut-off, with `projects/<project>/<session>.jsonl` and their folders.
OUT is a folder under private/, which Git ignores. LETTERS is the private sessions.tsv that names each
repository by letter.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from . import order, packets, prompt, review, table
from .timeline import analyze
from .transcript import load_session


def scan(corpus: Path, out: Path, check_git: bool) -> int:
    paths = sorted((corpus / "projects").glob("*/*.jsonl"))
    if not paths:
        print(f"no transcripts under {corpus / 'projects'}", file=sys.stderr)
        return 2
    if out.exists() and any(out.iterdir()):
        print(f"{out} is not empty: the scan writes into a new folder", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    analyses = [analyze(load_session(path), check_git=check_git) for path in paths]
    summary = packets.write(out, analyses, check_git)
    (out / "classifier-prompt.md").write_text(prompt.render(), encoding="utf-8")
    reasons = Counter(analysis.excluded for analysis in analyses if analysis.excluded)
    kinds = Counter(candidate.kind for analysis in analyses for candidate in analysis.candidates())
    print(f"sessions: {summary['sessions']}; left out: {summary['excluded']}"
          + (" (" + ", ".join(f"{count} {reason}" for reason, count in reasons.items()) + ")" if reasons else ""))
    print(f"delivery turns in the sessions kept: {summary['delivery_turns']}")
    print(f"packets: {summary['packets']} ({', '.join(f'{count} {kind}' for kind, count in sorted(kinds.items()))})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cotejo-estimate", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("scan", help="pre-filter the corpus and write the packets")
    one.add_argument("corpus", type=Path)
    one.add_argument("out", type=Path)
    one.add_argument("--no-git", action="store_true", help="do not ask the repositories' Git history")
    one = commands.add_parser("prompt", help="write the classifier's prompt")
    one.add_argument("file", type=Path, nargs="?")
    one = commands.add_parser("order", help="check the classifications and fix the order of the check")
    one.add_argument("out", type=Path)
    one = commands.add_parser("review", help="write the review page")
    one.add_argument("out", type=Path)
    one = commands.add_parser("table", help="apply the rules of §6")
    one.add_argument("out", type=Path)
    one.add_argument("letters", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "scan":
            return scan(args.corpus, args.out, not args.no_git)
        if args.command == "prompt":
            text = prompt.render()
            if args.file:
                args.file.write_text(text, encoding="utf-8")
            else:
                sys.stdout.write(text)
            return 0
        if args.command == "order":
            counts = order.write(args.out)
            print(f"rows to check: {counts['check']}; packets drawn at random: {counts['sample']}")
            return 0
        if args.command == "review":
            print(review.write(args.out))
            return 0
        result = table.write(args.out, args.letters)
        print(f"outcome: {result['outcome']} (P = {result['p']}, threshold {result['threshold']})")
        return 0
    except (ValueError, FileExistsError, FileNotFoundError) as error:
        print(f"cotejo-estimate: {error}", file=sys.stderr)
        return 1
