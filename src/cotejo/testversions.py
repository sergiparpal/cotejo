"""Versions of a test, read from the source of its module.

A test's version is the text of its module without the definitions of the
other tests in it. Editing a test, or the module-level code it shares with the
rest of the module, changes its version; adding or editing another test does
not. Endorsements and the adjusted-expectation rule refer to these versions
(SPEC.md §4.1 and §4.4 step 4).
"""

from __future__ import annotations

import ast
import hashlib
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class NodeId:
    path: str
    names: tuple[str, ...]

    @classmethod
    def parse(cls, nodeid: str) -> "NodeId":
        path, *names = nodeid.split("::")
        return cls(path, tuple(re.sub(r"\[.*\]$", "", name) for name in names))


def _span(node: ast.stmt) -> tuple[int, int]:
    decorators = getattr(node, "decorator_list", [])
    start = min([node.lineno, *(decorator.lineno for decorator in decorators)])
    return start, node.end_lineno or node.lineno


def _is_test_function(node: ast.stmt) -> bool:
    return isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test")


def _is_test_class(node: ast.stmt) -> bool:
    return isinstance(node, ast.ClassDef) and node.name.startswith("Test")


def _target(tree: ast.Module, names: tuple[str, ...]) -> tuple[ast.stmt | None, ast.ClassDef | None]:
    """Find the definition of a test and, for a method, its class."""
    body: list[ast.stmt] = tree.body
    owner: ast.ClassDef | None = None
    found: ast.stmt | None = None
    for index, name in enumerate(names):
        match = next(
            (node for node in body
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name),
            None,
        )
        if match is None:
            return None, None
        if index < len(names) - 1:
            if not isinstance(match, ast.ClassDef):
                return None, None
            owner = match
            body = match.body
        found = match
    return found, owner


def source_of(text: str | None, nodeid: str) -> str | None:
    """Return the source of a test's definition, decorators included, or None if it is not there."""
    if text is None:
        return None
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    node, _ = _target(tree, NodeId.parse(nodeid).names)
    if node is None:
        return None
    start, end = _span(node)
    return "".join(text.splitlines(keepends=True)[start - 1:end])


def version_of(text: str | None, nodeid: str) -> str | None:
    """Return the version of a test: a digest of its module without the other tests' definitions."""
    if text is None:
        return None
    names = NodeId.parse(nodeid).names
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return "file:" + hashlib.sha256(text.encode()).hexdigest()[:16]
    node, owner = _target(tree, names)
    if node is None:
        return None
    lines = text.splitlines(keepends=True)

    def segment(statement: ast.stmt) -> str:
        start, end = _span(statement)
        return "".join(lines[start - 1:end]).rstrip()

    pieces = []
    for statement in tree.body:
        if statement is owner and owner is not None:
            first = owner.body[0]
            start = min([first.lineno, *(item.lineno for item in getattr(first, "decorator_list", []))])
            header = "".join(lines[_span(owner)[0] - 1:start - 1]).rstrip()
            members = [segment(item) for item in owner.body if item is node or not _is_test_function(item)]
            pieces.append("\n".join([header, *members]))
        elif statement is node or not (_is_test_function(statement) or _is_test_class(statement)):
            pieces.append(segment(statement))
    return hashlib.sha256("\n".join(pieces).encode()).hexdigest()[:16]


def assertion_at(text: str | None, line: int | None) -> ast.Assert | None:
    if text is None or line is None:
        return None
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert) and node.lineno <= line <= (node.end_lineno or node.lineno):
            return node
    return None


_VARIABLE_NODES = (
    ast.Name, ast.Attribute, ast.Call, ast.Subscript, ast.Starred, ast.NamedExpr, ast.Await,
    ast.Yield, ast.YieldFrom, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp,
    ast.FormattedValue,
)


def is_probe(text: str | None, line: int | None) -> bool:
    """Whether the assertion that failed at line is a probe: one whose condition is a constant."""
    assertion = assertion_at(text, line)
    if assertion is None:
        return False
    return not any(isinstance(node, _VARIABLE_NODES) for node in ast.walk(assertion.test))
