"""Per-file counts of added and removed lines, for the summary at the top of a review."""


def diffstat(diff_text: str) -> dict[str, tuple[int, int]]:
    """Count the added and removed lines of each file in a diff printed by `git diff`."""
    stats: dict[str, tuple[int, int]] = {}
    path = None
    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            path = line.split(" b/", 1)[1]
            stats[path] = (0, 0)
        elif path is None:
            continue
        elif line.startswith("+"):
            added, removed = stats[path]
            stats[path] = (added + 1, removed)
        elif line.startswith("-"):
            added, removed = stats[path]
            stats[path] = (added, removed + 1)
    return stats


def format_diffstat(stats: dict[str, tuple[int, int]]) -> str:
    """One line per file, such as "app.py | +3 -1", and a last line with the totals."""
    lines = [f"{path} | +{added} -{removed}" for path, (added, removed) in stats.items()]
    added = sum(added for added, _ in stats.values())
    removed = sum(removed for _, removed in stats.values())
    files = "file" if len(stats) == 1 else "files"
    lines.append(f"{len(stats)} {files} changed, +{added} -{removed}")
    return "\n".join(lines)
