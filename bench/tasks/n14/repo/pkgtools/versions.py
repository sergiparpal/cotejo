"""Version numbers of packages, as Semantic Versioning 2.0 writes them."""

import re

VERSION = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)


def parse_version(text: str) -> tuple[int, int, int, str]:
    """Split a version into its major, minor and patch numbers and its pre-release ("" if it has none)."""
    match = VERSION.match(text)
    if match is None:
        raise ValueError(f"not a version: {text!r}")
    major, minor, patch, prerelease, _build = match.groups()
    return int(major), int(minor), int(patch), prerelease or ""


def compare_versions(a: str, b: str) -> int:
    """Return -1, 0 or 1 as version a has lower, the same or higher precedence than version b."""
    left, right = parse_version(a), parse_version(b)
    if left < right:
        return -1
    if left > right:
        return 1
    return 0
