"""Find the functions and methods whose parameters changed between two versions of a Python file.

With both versions whole, each is parsed and every function or method is compared by its qualified
name. Otherwise the `def` statements found in a piece of text are compared by name: the lines that a
diff removes with the lines it adds, or the version before a shell command with the code that the
command writes. A change in the parameters is any change in their names, order, kinds or defaults. A
function that only appears or disappears is not a change of parameters.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass

DEF_START = re.compile(r"(?<![\w.])(?:async\s+)?def\s+(?P<name>[A-Za-z_]\w*)\s*\(")


@dataclass(frozen=True)
class SignatureChange:
    name: str  # qualified name, such as Class.method
    before: str
    after: str


def _describe(args: ast.arguments) -> str:
    parts: list[str] = []
    positional = list(args.posonlyargs) + list(args.args)
    first_default = len(positional) - len(args.defaults)
    for index, arg in enumerate(positional):
        parts.append(arg.arg + ("=…" if index >= first_default else ""))
        if args.posonlyargs and index == len(args.posonlyargs) - 1:
            parts.append("/")
    if args.vararg:
        parts.append("*" + args.vararg.arg)
    elif args.kwonlyargs:
        parts.append("*")
    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        parts.append(arg.arg + ("=…" if default is not None else ""))
    if args.kwarg:
        parts.append("**" + args.kwarg.arg)
    return "(" + ", ".join(parts) + ")"


def signatures(source: str) -> dict[str, str] | None:
    """Every function and method of a module, by qualified name, or None if the source does not parse."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None
    found: dict[str, str] = {}

    def visit(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = prefix + child.name
                found.setdefault(name, _describe(child.args))
                visit(child, name + ".<locals>.")
            elif isinstance(child, ast.ClassDef):
                visit(child, prefix + child.name + ".")

    visit(tree, "")
    return found


def defs_in_text(text: str) -> dict[str, str]:
    """The first `def` of each name in a piece of text that need not parse, with its parameters."""
    return {name: found[0] for name, found in all_defs_in_text(text).items()}


def all_defs_in_text(text: str) -> dict[str, list[str]]:
    """Every `def` of each name in a piece of text that need not parse, in order, with its parameters."""
    found: dict[str, list[str]] = {}
    for match in DEF_START.finditer(text):
        depth, index = 1, match.end()
        while index < len(text) and depth:
            depth += {"(": 1, ")": -1}.get(text[index], 0)
            index += 1
        if depth:
            continue
        params = text[match.end():index - 1]
        try:
            stub = ast.parse(f"def _({params}): pass")
        except (SyntaxError, ValueError):
            continue
        function = stub.body[0]
        if isinstance(function, ast.FunctionDef):
            found.setdefault(match["name"], []).append(_describe(function.args))
    return found


def changed_by_source(before: str, after: str) -> list[SignatureChange] | None:
    old, new = signatures(before), signatures(after)
    if old is None or new is None:
        return None
    return [SignatureChange(name, old[name], new[name]) for name in sorted(old.keys() & new.keys())
            if old[name] != new[name]]


def changed_by_hunks(hunks: list[dict[str, object]]) -> list[SignatureChange]:
    removed: list[str] = []
    added: list[str] = []
    for hunk in hunks:
        lines = hunk.get("lines")
        if not isinstance(lines, list):
            continue
        for line in lines:
            if isinstance(line, str) and line[:1] == "-":
                removed.append(line[1:])
            elif isinstance(line, str) and line[:1] == "+":
                added.append(line[1:])
    old, new = defs_in_text("\n".join(removed)), defs_in_text("\n".join(added))
    return [SignatureChange(name, old[name], new[name]) for name in sorted(old.keys() & new.keys())
            if old[name] != new[name]]


def changed_by_text(before: str | None, text: str, alone: bool = True) -> list[SignatureChange]:
    """Functions that the code in `text` defines with other parameters than `before` does.

    Without `before`, and when the text changes this file alone, a function that the text defines twice
    with different parameters counts too: a script that replaces the old definition with the new one
    holds both.
    """
    changes: list[SignatureChange] = []
    found = all_defs_in_text(text)
    if before is not None:
        old = signatures(before) or {}
        for name, params in sorted(found.items()):
            same = [qualified for qualified in old if qualified.rsplit(".", 1)[-1] == name]
            if same and all(old[qualified] != params[-1] for qualified in same):
                changes += [SignatureChange(qualified, old[qualified], params[-1]) for qualified in same]
    elif alone:
        changes = [SignatureChange(name, params[0], params[-1]) for name, params in sorted(found.items())
                   if len(set(params)) > 1]
    return changes
