"""Bubblewrap sandboxes: what the evaluated agent, and any code it wrote, can see of this machine.

PROMPT.md asks that the agent never be able to read the hidden tests. Claude
Code's permission rules cover its own file tools but not the processes its
Bash tool starts, and its sandbox covers only those processes. So the bench
runs the whole Claude Code process, its hooks included, inside bubblewrap:

- The filesystem is read-only, the user's home is an empty tmpfs, and so are
  /tmp, /run and the Windows drives under /mnt. The checkout of Cotejo, with
  the tasks, their hidden tests and the runs of other tasks, is not there, nor
  are other projects or this machine's sockets.
- Only what a run needs is mounted back, at the same path: the run's own
  directory, read-write; the Claude Code binary, the interpreter, Node.js for
  pyright, and Cotejo's src/ and environment, read-only.
- Claude Code's state directory, ~/.claude, is mounted read-write so that its
  login keeps working, but every entry in it except the credentials is covered
  by an empty one of the run's. Transcripts of other sessions, file history and
  settings are not visible, and the run's transcript lands in the run.

The judge, the bench's own closures and the extraction of the patch run the
agent's code too, so they use the same sandbox without network.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

HOME = Path.home()
CLAUDE_STATE = HOME / ".claude"
# Entries of ~/.claude that stay visible: the login, and the directory where Claude Code stages its writes.
KEEP_IN_CLAUDE_STATE = frozenset({".credentials.json", ".cc-writes"})


@dataclass
class Sandbox:
    cwd: Path
    environment: dict[str, str]
    network: bool = False
    read_only: list[Path] = field(default_factory=list)
    read_write: list[Path] = field(default_factory=list)
    masks: list[tuple[Path, Path]] = field(default_factory=list)  # (source, target): source is mounted on target

    def command(self, argv: list[str]) -> list[str]:
        args = ["bwrap", "--die-with-parent", "--new-session", "--unshare-pid", "--unshare-ipc",
                "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
                "--tmpfs", "/tmp", "--tmpfs", "/run", "--tmpfs", str(HOME)]
        for mounted in hidden_mounts():
            args += ["--tmpfs", str(mounted)]
        if not self.network:
            args.append("--unshare-net")
        for path in self.read_only:
            args += ["--ro-bind", str(path), str(path)]
        for path in self.read_write:
            args += ["--bind", str(path), str(path)]
        for source, target in self.masks:
            args += ["--bind", str(source), str(target)]
        args.append("--clearenv")
        for name, value in sorted(self.environment.items()):
            args += ["--setenv", name, value]
        args += ["--chdir", str(self.cwd), "--", *argv]
        return args


def hidden_mounts() -> list[Path]:
    """Mounts under /mnt to cover, such as WSL's Windows drives. /mnt/wsl stays, since resolv.conf points there."""
    mnt = Path("/mnt")
    if not mnt.is_dir():
        return []
    return [child for child in sorted(mnt.iterdir()) if child.name != "wsl" and child.is_dir()]


def claude_state_masks(mask_dir: Path) -> list[tuple[Path, Path]]:
    """Cover every entry of ~/.claude except the login with an empty entry under mask_dir."""
    if not (CLAUDE_STATE / ".credentials.json").is_file():
        from cotejo_bench.config import BenchError

        raise BenchError(f"{CLAUDE_STATE / '.credentials.json'} is missing: log Claude Code in first")
    mask_dir.mkdir(parents=True, exist_ok=True)
    masks = []
    for entry in sorted(CLAUDE_STATE.iterdir()):
        if entry.name in KEEP_IN_CLAUDE_STATE:
            continue
        cover = mask_dir / entry.name
        if entry.is_dir() and not entry.is_symlink():
            cover.mkdir(exist_ok=True)
        else:
            cover.touch()
        masks.append((cover, entry))
    if not (CLAUDE_STATE / "projects").exists():
        # Claude Code would create it in the real directory: give it the run's instead.
        (mask_dir / "projects").mkdir(exist_ok=True)
        (CLAUDE_STATE / "projects").mkdir()
        masks.append((mask_dir / "projects", CLAUDE_STATE / "projects"))
    return masks


def prune_empty(directory: Path) -> None:
    """Remove the empty files and directories that covered ~/.claude, keeping what the run wrote."""
    for path in sorted(directory.rglob("*"), key=lambda item: len(item.parts), reverse=True):
        try:
            if path.is_file() and path.stat().st_size == 0:
                path.unlink()
            elif path.is_dir() and not any(path.iterdir()):
                path.rmdir()
        except OSError:
            pass
