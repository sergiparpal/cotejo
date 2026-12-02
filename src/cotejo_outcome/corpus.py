"""Count and copy the corpus (docs/observed-outcome-later-sessions.md §4).

The repositories come in a private tab-separated file with the columns `letter` and `root`: those that
follow the rule of docs/estimate-real-sessions.md §3 at the cut-off. The estimate's five keep their
letters, A to E.

The count reads only file names. In the project folder of each repository it counts the session files that
are not in the estimate's copy, and it says whether the corpus closes: at CORPUS_SIZE files, or on
DATE_LIMIT if that comes first.

The copy runs once, at the cut-off, which is the moment it starts. Like the estimate's copy, it reads only
the first `cwd` and the first `timestamp` of each transcript. It keeps a session when its first `cwd` is a
repository's root, its first timestamp comes after the estimate's cut-off, and it is not in the estimate's
copy. It copies the transcript, its subagents' folder and the host's file history, writes a sha256 manifest,
sessions.tsv and corpus.json, and returns counts, never content.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import shutil
import stat
from datetime import date, datetime
from pathlib import Path
from typing import Any

from . import CORPUS_SIZE, DATE_LIMIT, PREVIOUS_CUT_OFF

MANIFEST_SESSION = re.compile(r"^[0-9a-f]{64}  projects/[^/]+/(?P<session>[^/]+)\.jsonl$")


def project_folder(root: str) -> str:
    """The folder under ~/.claude/projects where the host keeps the sessions started in `root`."""
    return re.sub(r"[^A-Za-z0-9]", "-", root)


def read_repositories(path: Path) -> dict[str, str]:
    """Letter to root, from the private file; each letter and each root once, every root absolute."""
    with open(path, encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    problems: list[str] = []
    found: dict[str, str] = {}
    for number, row in enumerate(rows, 2):
        letter, root = (row.get("letter") or "").strip(), (row.get("root") or "").strip()
        if not re.fullmatch(r"[A-Z]", letter) or not root.startswith("/"):
            problems.append(f"line {number}: a letter from A to Z and an absolute root are needed")
        elif letter in found or root in found.values():
            problems.append(f"line {number}: letter {letter} or its root is repeated")
        else:
            found[letter] = root.rstrip("/")
    if not found and not problems:
        problems.append("no repository")
    if problems:
        raise ValueError(f"{path} cannot be read:\n" + "\n".join(problems))
    return found


def estimate_sessions(manifest: Path) -> set[str]:
    """The sessions in the estimate's copy, from the names in its manifest."""
    found = {match["session"] for match in map(MANIFEST_SESSION.match, manifest.read_text(encoding="utf-8").splitlines())
             if match}
    if not found:
        raise ValueError(f"{manifest} names no session")
    return found


def count(projects: Path, repositories: dict[str, str], copied: set[str], today: date) -> dict[str, Any]:
    by_letter: dict[str, int] = {}
    for letter, root in sorted(repositories.items()):
        folder = projects / project_folder(root)
        names = sorted(path.stem for path in folder.glob("*.jsonl")) if folder.is_dir() else []
        by_letter[letter] = sum(1 for name in names if name not in copied)
    total = sum(by_letter.values())
    reason = ("the count reached the corpus size" if total >= CORPUS_SIZE else
              "the date limit has come" if today >= DATE_LIMIT else "")
    return {"by_letter": by_letter, "total": total, "corpus_size": CORPUS_SIZE, "today": today.isoformat(),
            "date_limit": DATE_LIMIT.isoformat(), "closes": bool(reason), "reason": reason}


def first_fields(path: Path) -> tuple[str | None, str | None]:
    """The first `cwd` and the first `timestamp` that the transcript records."""
    cwd = stamp = None
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            stamp = stamp or event.get("timestamp")
            cwd = cwd or event.get("cwd")
            if cwd and stamp:
                break
    return cwd, stamp


def parse_time(stamp: str | None) -> datetime | None:
    try:
        moment = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else None


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _copy_file(source: Path, target: Path, copied: list[tuple[Path, Path]]) -> None:
    if source.is_symlink() or not stat.S_ISREG(os.lstat(source).st_mode):
        raise ValueError(f"refusing a file that is not regular: {source}")
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    shutil.copy2(source, target)
    copied.append((source, target))


def _copy_tree(source: Path, target: Path, copied: list[tuple[Path, Path]]) -> None:
    for folder, dirs, files in os.walk(source):
        for name in dirs:
            if os.path.islink(os.path.join(folder, name)):
                raise ValueError(f"refusing a symlink: {os.path.join(folder, name)}")
        for name in sorted(files):
            path = Path(folder) / name
            _copy_file(path, target / path.relative_to(source), copied)


def copy(projects: Path, file_history: Path, repositories: dict[str, str], in_estimate: set[str], target: Path,
         now: datetime | None = None) -> dict[str, Any]:
    """Copy the corpus into `target`, once. Return its counts."""
    if target.exists():
        raise FileExistsError(f"{target} exists: the corpus is copied once")
    cut_off = (now or datetime.now()).astimezone()
    letter_of = {root: letter for letter, root in repositories.items()}
    chosen: list[tuple[str, str, str, str]] = []
    skipped = {"other root": 0, "in the estimate's copy": 0, "started before the estimate's cut-off": 0,
               "started after this cut-off": 0, "no first timestamp": 0}
    for folder in sorted(path for path in projects.iterdir() if path.is_dir()):
        for path in sorted(folder.glob("*.jsonl")):
            cwd, stamp = first_fields(path)
            if cwd is None or cwd.rstrip("/") not in letter_of:
                skipped["other root"] += 1
                continue
            if path.stem in in_estimate:
                skipped["in the estimate's copy"] += 1
                continue
            moment = parse_time(stamp)
            if moment is None:
                skipped["no first timestamp"] += 1
            elif moment <= PREVIOUS_CUT_OFF:
                skipped["started before the estimate's cut-off"] += 1
            elif moment > cut_off:
                skipped["started after this cut-off"] += 1
            else:
                chosen.append((letter_of[cwd.rstrip("/")], folder.name, path.stem, str(stamp)))
    corpus = target / "corpus"
    corpus.mkdir(mode=0o700, parents=True)
    os.chmod(target, 0o700)
    copied: list[tuple[Path, Path]] = []
    rows: list[list[str]] = []
    for letter, project, session, stamp in chosen:
        source = projects / project
        _copy_file(source / f"{session}.jsonl", corpus / "projects" / project / f"{session}.jsonl", copied)
        subfolder = (source / session).is_dir()
        if subfolder:
            _copy_tree(source / session, corpus / "projects" / project / session, copied)
        history = (file_history / session).is_dir()
        if history:
            _copy_tree(file_history / session, corpus / "file-history" / session, copied)
        rows.append([letter, os.path.basename(repositories[letter]), project, session, stamp,
                     "yes" if subfolder else "no", "yes" if history else "no"])
    lines: list[str] = []
    changed = 0
    size = 0
    for source, copy_path in copied:
        digest = sha256(copy_path)
        if sha256(source) != digest:
            changed += 1  # a live session kept writing while it was copied; the copy is the corpus
        size += copy_path.stat().st_size
        lines.append(f"{digest}  {copy_path.relative_to(corpus).as_posix()}")
        os.chmod(copy_path, 0o400)
    lines.sort(key=lambda line: line.split("  ", 1)[1])
    manifest = target / "manifest.sha256"
    manifest.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    with open(target / "sessions.tsv", "w", encoding="utf-8", newline="") as handle:
        handle.write("letter\trepository\tproject_dir\tsession\tfirst_timestamp\tsubfolder\tfile_history\n")
        for row in sorted(rows):
            handle.write("\t".join(row) + "\n")
    per_letter = {letter: sum(1 for row in rows if row[0] == letter) for letter in sorted(repositories)}
    summary = {"cut_off": cut_off.isoformat(), "previous_cut_off": PREVIOUS_CUT_OFF.isoformat(),
               "repositories": dict(sorted(repositories.items())), "sessions": len(rows), "by_letter": per_letter,
               "skipped": skipped, "files": len(copied), "bytes": size, "changed_while_copied": changed,
               "manifest_sha256": sha256(manifest)}
    (target / "corpus.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    return summary


def cut_off_of(corpus: Path) -> datetime:
    """The cut-off that the copy recorded next to the corpus, in corpus.json."""
    path = corpus.parent / "corpus.json"
    if not path.is_file():
        raise FileNotFoundError(f"{path} is missing: the corpus is read only as the copy recorded it")
    moment = parse_time(json.loads(path.read_text(encoding="utf-8")).get("cut_off"))
    if moment is None or moment <= PREVIOUS_CUT_OFF:
        raise ValueError(f"{path} does not hold a cut-off after the estimate's")
    return moment
