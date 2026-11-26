"""Signature impact (c1e), delegated to an existing analyzer.

Pyright analyzes the initial tree and the final tree, each in an isolated copy.
Every missing-argument error in the final tree that the initial tree did not
have is a new direct call that lacks a required argument: an open mandatory
obligation (SPEC.md §4.4 step 5, §4.6). Cotejo does not analyze the code
itself; it only names what the analyzer reports, using the syntax tree to find
the called function and the consumer that contains the call.

For each function whose signature changed, the uses that the analyzer cannot
bind are labelled as unresolved: access by computed name, the function passed
as a value, and its name in strings or configuration files. They are a
coverage limit and change no state.
"""

from __future__ import annotations

import ast
import difflib
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from cotejo.checks import materialize
from cotejo.store import Store, read_json, write_json

ANALYZER = "pyright"
MISSING_ARGUMENTS = re.compile(r"^Arguments? missing for parameters? (?P<names>.+)$")
CONFIG_SUFFIXES = (".toml", ".ini", ".cfg", ".yaml", ".yml", ".json")
ANALYZER_TIMEOUT = 600


@dataclass
class Diagnostic:
    path: str
    line: int
    column: int
    end_line: int
    end_column: int
    rule: str
    message: str


@dataclass
class ImpactResult:
    findings: list[dict[str, Any]] = field(default_factory=list)
    lifted: list[dict[str, Any]] = field(default_factory=list)
    unresolved: list[dict[str, Any]] = field(default_factory=list)
    changed: list[dict[str, Any]] = field(default_factory=list)
    limits: list[dict[str, Any]] = field(default_factory=list)
    counts: dict[str, int] = field(default_factory=dict)


# Running the analyzer


def tree_digest(files: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(sorted(files.items())).encode()).hexdigest()[:24]


def analyzer_version() -> str:
    try:
        from importlib.metadata import version
        return version("pyright")
    except Exception:
        return "unknown"


def diagnostics(store: Store, files: dict[str, str], python: str | None = None) -> list[Diagnostic]:
    """The errors pyright reports on a tree, cached in the ledger by the tree's content."""
    cache = store.directory / "analyzer" / (tree_digest(files) + ".json")
    if cache.exists():
        return [Diagnostic(**item) for item in read_json(cache)]
    with tempfile.TemporaryDirectory(prefix="cotejo-analyzer-") as scratch:
        root = Path(scratch) / "tree"
        root.mkdir()
        materialize(store, files, root)
        command = [sys.executable, "-m", "pyright", "--outputjson"]
        if python:
            command += ["--pythonpath", python]
        command.append(".")
        try:
            completed = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=ANALYZER_TIMEOUT)
            report = json.loads(completed.stdout)
        except (OSError, subprocess.TimeoutExpired, ValueError) as error:
            raise AnalyzerError(f"pyright gave no report: {error}") from error
        resolved = root.resolve()
        result = []
        for item in report.get("generalDiagnostics", []):
            if item.get("severity") != "error":
                continue
            try:
                path = Path(item["file"]).resolve().relative_to(resolved).as_posix()
            except ValueError:
                continue
            start, end = item["range"]["start"], item["range"]["end"]
            result.append(Diagnostic(path, start["line"] + 1, start["character"], end["line"] + 1,
                                     end["character"], item.get("rule", ""), item["message"]))
    write_json(cache, [vars(item) for item in result])
    return result


class AnalyzerError(Exception):
    pass


# New diagnostics


def _line_map(before: str | None, after: str | None) -> dict[int, int]:
    """Map lines of the final file to the same lines of the initial file, where they did not change."""
    if before is None or after is None:
        return {}
    matcher = difflib.SequenceMatcher(None, before.splitlines(), after.splitlines(), autojunk=False)
    mapping = {}
    for block in matcher.get_matching_blocks():
        for offset in range(block.size):
            mapping[block.b + offset + 1] = block.a + offset + 1
    return mapping


def new_diagnostics(store: Store, initial_files: dict[str, str], final_files: dict[str, str],
                    initial: list[Diagnostic], final: list[Diagnostic]) -> list[Diagnostic]:
    """Diagnostics of the final tree that the initial tree did not have at the same, unchanged line."""
    by_place = {(item.path, item.line, item.rule, item.message) for item in initial}
    maps: dict[str, dict[int, int]] = {}
    result = []
    for item in final:
        if item.path not in maps:
            maps[item.path] = _line_map(_text(store, initial_files.get(item.path)),
                                        _text(store, final_files.get(item.path)))
        initial_line = maps[item.path].get(item.line)
        if initial_line is not None and (item.path, initial_line, item.rule, item.message) in by_place:
            continue
        result.append(item)
    return result


def _text(store: Store, digest: str | None) -> str | None:
    if digest is None or not store.has_blob(digest):
        return None
    return store.blob(digest).decode("utf-8", "replace")


# Names in the code


def module_name(path: str) -> str:
    parts = (path[:-3] if path.endswith(".py") else path).split("/")
    if parts[-1] == "__init__":
        parts = parts[:-1]
    if len(parts) > 1 and parts[0] == "src":
        parts = parts[1:]
    return ".".join(parts)


def _parse(text: str | None) -> ast.Module | None:
    if text is None:
        return None
    try:
        return ast.parse(text)
    except SyntaxError:
        return None


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[tuple[str, str, bool]]:
    arguments = node.args
    positional = arguments.posonlyargs + arguments.args
    first_default = len(positional) - len(arguments.defaults)
    result = [(argument.arg, "positional", index >= first_default) for index, argument in enumerate(positional)]
    if arguments.vararg:
        result.append((arguments.vararg.arg, "varargs", True))
    for argument, default in zip(arguments.kwonlyargs, arguments.kw_defaults):
        result.append((argument.arg, "keyword", default is not None))
    if arguments.kwarg:
        result.append((arguments.kwarg.arg, "varkeywords", True))
    return result


def functions(tree: ast.Module, module: str) -> dict[str, list[tuple[str, str, bool]]]:
    """Top-level functions and methods of a module, by dotted name, with their signatures."""
    result = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result[f"{module}.{node.name}"] = _signature(node)
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    result[f"{module}.{node.name}.{item.name}"] = _signature(item)
    return result


def _bindings(tree: ast.Module, module: str) -> dict[str, str]:
    """Names bound at module level to modules or to objects of other modules, by import or definition."""
    names: dict[str, str] = {}
    package = module.rsplit(".", 1)[0] if "." in module else ""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    names[alias.asname] = alias.name
                else:
                    top = alias.name.split(".")[0]
                    names[top] = top
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = module.split(".")[:-node.level] if node.level <= module.count(".") + 1 else []
                base = ".".join([*parts, base] if base else parts) or package
            for alias in node.names:
                if alias.name != "*":
                    names[alias.asname or alias.name] = f"{base}.{alias.name}" if base else alias.name
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names[node.name] = f"{module}.{node.name}"
    return names


def _dotted(node: ast.expr, bindings: dict[str, str]) -> str | None:
    if isinstance(node, ast.Name):
        return bindings.get(node.id)
    if isinstance(node, ast.Attribute):
        base = _dotted(node.value, bindings)
        return f"{base}.{node.attr}" if base else None
    return None


def _enclosing(tree: ast.Module, module: str, line: int) -> str:
    """The dotted name of the innermost function or method containing a line, or the module."""
    best: tuple[int, str] | None = None

    def visit(nodes: Iterable[ast.stmt], prefix: str) -> None:
        nonlocal best
        for node in nodes:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                start = min([node.lineno, *(item.lineno for item in node.decorator_list)])
                end = node.end_lineno or node.lineno
                name = f"{prefix}.{node.name}"
                if start <= line <= end:
                    if not isinstance(node, ast.ClassDef) and (best is None or start >= best[0]):
                        best = (start, name)
                    visit(node.body, name)

    visit(tree.body, module)
    return best[1] if best else module


def _call_at(tree: ast.Module, line: int, column: int) -> ast.Call | None:
    candidates = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                  and node.lineno == line and node.col_offset == column]
    if candidates:
        return candidates[0]
    containing = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                  and node.lineno <= line <= (node.end_lineno or node.lineno)]
    return containing[-1] if containing else None


# The mechanism


def analyze_impact(store: Store, initial_files: dict[str, str], final_files: dict[str, str],
                   lifts: list[Any], python: str | None = None) -> ImpactResult:
    result = ImpactResult()
    try:
        initial = diagnostics(store, initial_files, python)
        final = diagnostics(store, final_files, python)
    except AnalyzerError as error:
        result.limits.append({"kind": "analyzer-unavailable", "object": ANALYZER, "text": str(error)})
        return result
    new = new_diagnostics(store, initial_files, final_files, initial, final)
    result.counts = {"initial": len(initial), "final": len(final), "new": len(new)}

    initial_functions: dict[str, list[tuple[str, str, bool]]] = {}
    final_functions: dict[str, list[tuple[str, str, bool]]] = {}
    final_trees: dict[str, ast.Module] = {}
    for name in initial_files:
        if name.endswith(".py"):
            tree = _parse(_text(store, initial_files[name]))
            if tree is not None:
                initial_functions.update(functions(tree, module_name(name)))
    for name in final_files:
        if name.endswith(".py"):
            tree = _parse(_text(store, final_files[name]))
            if tree is not None:
                final_trees[name] = tree
                final_functions.update(functions(tree, module_name(name)))
    changed = sorted(name for name in final_functions
                     if name in initial_functions and initial_functions[name] != final_functions[name])
    for name in changed:
        added = [parameter for parameter, kind, has_default in final_functions[name]
                 if not has_default and kind in ("positional", "keyword")
                 and parameter not in {item[0] for item in initial_functions[name]}]
        result.changed.append({"function": name, "added_required": added})

    for item in new:
        match = MISSING_ARGUMENTS.match(item.message)
        if not match:
            continue
        arguments = re.findall(r'"([^"]+)"', match.group("names"))
        tree = final_trees.get(item.path)
        module = module_name(item.path)
        callee = None
        consumer = module
        if tree is not None:
            call = _call_at(tree, item.line, item.column)
            if call is not None:
                callee = _dotted(call.func, _bindings(tree, module))
                if callee is None:
                    attribute = call.func.attr if isinstance(call.func, ast.Attribute) else \
                        call.func.id if isinstance(call.func, ast.Name) else None
                    candidates = [entry["function"] for entry in result.changed
                                  if attribute and entry["function"].rsplit(".", 1)[-1] == attribute
                                  and set(arguments) <= set(entry["added_required"])]
                    callee = candidates[0] if len(candidates) == 1 else attribute
            consumer = _enclosing(tree, module, item.line)
        finding = {
            "mechanism": "c1e",
            "kind": "incompatible-call",
            "object": callee or "unknown",
            "consumer": consumer,
            "location": f"{item.path}:{item.line}",
            "argument": ", ".join(arguments),
            "diagnostic": {"rule": item.rule, "message": item.message, "analyzer": ANALYZER,
                           "analyzer_version": analyzer_version()},
        }
        lift = next((lift for lift in lifts if lift.object == finding["object"] and (
            (lift.consumer and lift.consumer == consumer and (lift.argument or finding["argument"]) == finding["argument"])
            or (lift.location and lift.location == finding["location"]))), None)
        if lift is not None:
            finding["lifted_by"] = {"order": lift.order, "how": lift.how}
            result.lifted.append(finding)
        else:
            result.findings.append(finding)

    for name in changed:
        result.unresolved.extend(unresolved_uses(store, final_files, final_trees, name))
    return result


def unresolved_uses(store: Store, final_files: dict[str, str], trees: dict[str, ast.Module],
                    function: str) -> list[dict[str, Any]]:
    """References to a function that the analyzer cannot bind to it."""
    owner, _, simple = function.rpartition(".")
    method = owner not in {module_name(name) for name in trees}
    module = owner.rsplit(".", 1)[0] if method else owner
    word = re.compile(rf"\b{re.escape(simple)}\b")
    uses: list[dict[str, Any]] = []

    def add(path: str, line: int, how: str) -> None:
        location = f"{path}:{line}"
        if not any(use["location"] == location for use in uses):
            uses.append({"kind": "unresolved-use", "object": function, "location": location, "how": how})

    for path, tree in sorted(trees.items()):
        bindings = _bindings(tree, module_name(path))
        docstrings = {id(node.body[0].value) for node in ast.walk(tree)
                      if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                      and node.body and isinstance(node.body[0], ast.Expr)
                      and isinstance(node.body[0].value, ast.Constant)}
        called = {id(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)}
        exported = {id(element) for node in ast.walk(tree) if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == "__all__" for target in node.targets)
                    for element in ast.walk(node.value)}
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr" \
                    and len(node.args) >= 2:
                target = _dotted(node.args[0], bindings)
                if method or target == module:
                    if _may_name(node.args[1], simple):
                        add(path, node.lineno, "access by computed name")
            elif isinstance(node, (ast.Name, ast.Attribute)) and id(node) not in called \
                    and isinstance(node.ctx, ast.Load) and _dotted(node, bindings) == function:
                add(path, node.lineno, "function passed as a value")
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings \
                    and id(node) not in exported and word.search(node.value):
                add(path, node.lineno, "name in a string")
    for path in sorted(final_files):
        if path.endswith(CONFIG_SUFFIXES):
            text = _text(store, final_files[path])
            if text is None:
                continue
            for number, line in enumerate(text.splitlines(), start=1):
                if word.search(line):
                    add(path, number, "name in configuration")
    return uses


def _may_name(node: ast.expr, name: str) -> bool:
    """Whether an attribute name given as an expression could be name."""
    if isinstance(node, ast.Constant):
        return node.value == name
    if isinstance(node, ast.JoinedStr):
        pattern = "".join(re.escape(str(part.value)) if isinstance(part, ast.Constant) else ".*"
                          for part in node.values)
        return re.fullmatch(pattern, name) is not None
    return True
