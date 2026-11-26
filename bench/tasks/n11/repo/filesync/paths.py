"""Paths of the files that a sync job copies."""

import os


def common_prefix(paths: list[str]) -> str:
    """Return the longest leading path that all the paths share, such as "/data" for "/data/a.txt" and "/data/b.txt"."""
    prefix = os.path.commonprefix(paths)
    if len(prefix) > 1:
        prefix = prefix.rstrip("/")
    return prefix


def destination(path: str, source_root: str, target_root: str) -> str:
    """Return where a file under source_root goes when the job copies it under target_root."""
    return os.path.join(target_root, os.path.relpath(path, source_root))
