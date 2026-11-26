"""Read a run's final tree, inside a sandbox without network: its fingerprints and its patch.

The agent can change its repository's Git settings, and some of them make Git
run commands. So the bench reads the final tree with this module inside the
sandbox, never in its own process.

The final tree is the one Cotejo sees: the files Git tracks plus the untracked
files it does not ignore. The patch is the diff from the initial commit to that
tree, made with a temporary index so that the agent's own index is untouched.
If the agent broke its repository so that Git cannot make the diff, final.json
says so and the runner diffs a plain copy of the files instead.

    python -m cotejo_bench.extract WORKSPACE INITIAL_COMMIT OUT_DIR
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from cotejo import snapshot

GIT_HARDENING = ["-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "-c", "core.untrackedCache=false",
                 "-c", "diff.external=", "-c", "core.pager=cat", "-c", "core.attributesFile=/dev/null"]


def final_patch(workspace: Path, initial: str) -> str:
    with tempfile.TemporaryDirectory(prefix="bench-index-") as scratch:
        environment = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
        environment.update({"GIT_INDEX_FILE": str(Path(scratch) / "index"), "GIT_CONFIG_NOSYSTEM": "1",
                            "GIT_CONFIG_GLOBAL": os.devnull})

        def git(*args: str) -> str:
            completed = subprocess.run(["git", *GIT_HARDENING, *args], cwd=workspace, env=environment,
                                       capture_output=True, text=True, check=True)
            return completed.stdout

        git("read-tree", initial)
        git("add", "-A")
        return git("diff", "--cached", "--binary", "--no-ext-diff", "--no-textconv", "--no-renames", initial)


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 3:
        print("usage: python -m cotejo_bench.extract WORKSPACE INITIAL_COMMIT OUT_DIR", file=sys.stderr)
        return 2
    workspace, initial, out = Path(arguments[0]), arguments[1], Path(arguments[2])
    out.mkdir(parents=True, exist_ok=True)
    files = snapshot.manifest(workspace, use_git=True)
    try:
        patch, from_git = final_patch(workspace, initial), True
    except (OSError, subprocess.CalledProcessError):
        patch, from_git = "", False  # The agent broke its repository: the bench diffs a copy of the files instead.
    (out / "final.json").write_text(json.dumps({"files": files, "fingerprints": snapshot.file_fingerprints(files),
                                                "patch_from_git": from_git}, indent=1), encoding="utf-8")
    (out / "final.patch").write_text(patch, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
