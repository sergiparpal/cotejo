"""The files that a shell command writes, read from the command itself.

The host does not always record what a shell command changed, so the pre-filter reads the command. It
recognizes:

- redirections (`>`, `>>`), with the content when the command is `cat` with a here-document;
- `sed -i`, `perl -i`, `tee`, `rm`, `touch`, `truncate`, `mv`, `cp`, `install`, `ln`;
- `git checkout -- …`, `git restore`, `git rm`, `git mv`, and `git apply`, `git am`, `git stash` and
  `patch`, whose files are unknown;
- inline Python scripts (a here-document or `-c`): the paths their `open(…, "w")`, `write_text`,
  `unlink`, `rename`, `shutil` and `os` calls write, following simple assignments.

Variables assigned in the same command (`T=/path; cat > $T/x`) are expanded. A file the command names
but whose name it builds in another way is missed, and a script that writes to a path it cannot resolve
counts as one change of an unknown file.
"""

from __future__ import annotations

import ast
import os
import re
import shlex

HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n(.*?)\n[ \t]*\2[ \t]*(?=\n|$)", re.S)
MARK = re.compile(r"^__HEREDOC_(\d+)__$")
VARIABLE = re.compile(r"\$(?:\{(\w+)\}|(\w+))")
ASSIGNMENT = re.compile(r"^([A-Za-z_]\w*)=(.*)$", re.S)
PYTHON = re.compile(r"^python[\d.]*$")
PATH_LITERAL = re.compile(r"""['"]((?:[\w.-]+/)*[\w.-]+\.(?:py|pyi|toml|cfg|ini|txt|md|json|ya?ml|csv))['"]""")
PYTHON_WRITE = re.compile(r"\.write(?:_text|_bytes)?\(|\bopen\([^)\n]*['\"][wax]b?\+?['\"]|shutil\.(?:copy|move)|"
                          r"\bos\.(?:remove|unlink|rename|replace)\(|\.unlink\(|\.rename\(")
SED_SCRIPT_OPTIONS = {"-e", "--expression", "-f", "--file"}
WRITE_METHODS = {"write_text", "write_bytes", "unlink", "touch"}
MOVE_METHODS = {"rename", "replace"}
UNKNOWN = "<unknown file>"


def _tokens(command: str) -> list[str] | None:
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()<>\n")
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        lexer.commenters = ""
        return list(lexer)
    except ValueError:
        return None


def simple_commands(command: str) -> list[list[str]]:
    """The simple commands of a command line, split at operators and at line ends outside quotes."""
    tokens = _tokens(command)
    if tokens is None:  # unbalanced quotes: read it line by line, keeping the lines that parse
        tokens = []
        for line in command.split("\n"):
            tokens += (_tokens(line) or []) + [";"]
    commands: list[list[str]] = [[]]
    for token in tokens:
        if token and set(token) <= set(";&|\n()"):
            commands.append([])
        else:
            commands[-1].append(token)
    return [words for words in commands if words]


def _operands(words: list[str]) -> list[str]:
    operands: list[str] = []
    after_dashes = False
    for word in words:
        if word == "--" and not after_dashes:
            after_dashes = True
        elif after_dashes or not word.startswith("-"):
            operands.append(word)
    return operands


def _in_place_operands(name: str, rest: list[str]) -> list[str]:
    """The files of `sed -i` or `perl -i`: the operands that are not the script."""
    operands: list[str] = []
    script_given = skip_next = False
    for word in rest:
        if skip_next:
            skip_next = False
            continue
        if (name == "sed" and word in SED_SCRIPT_OPTIONS) or (name == "perl" and re.match(r"^-\w*e$", word)):
            script_given = skip_next = True
            continue
        if word.startswith("-"):
            continue
        operands.append(word)
    return operands if script_given else operands[1:]


def _resolve(node: ast.expr, strings: dict[str, str]) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        return strings.get(node.id)
    if isinstance(node, ast.Call) and node.args:
        name = node.func.id if isinstance(node.func, ast.Name) else \
            node.func.attr if isinstance(node.func, ast.Attribute) else ""
        if name in ("Path", "PurePath", "PosixPath", "str", "abspath", "join") and len(node.args) == 1:
            return _resolve(node.args[0], strings)
        if name == "join" and all(_resolve(arg, strings) is not None for arg in node.args):
            return os.path.join(*[_resolve(arg, strings) or "" for arg in node.args])
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        left, right = _resolve(node.left, strings), _resolve(node.right, strings)
        return os.path.join(left, right) if left is not None and right is not None else None
    return None


def python_writes(script: str) -> list[str]:
    """The paths that a Python script writes, as written in it."""
    try:
        tree = ast.parse(script)
    except (SyntaxError, ValueError):
        if not PYTHON_WRITE.search(script):
            return []
        return sorted(set(PATH_LITERAL.findall(script))) or [UNKNOWN]
    strings: dict[str, str] = {}
    targets: list[str] = []
    unresolved = 0
    nodes = sorted((node for node in ast.walk(tree) if isinstance(node, (ast.Assign, ast.Call))),
                   key=lambda node: (node.lineno, node.col_offset))
    for node in nodes:
        if isinstance(node, ast.Assign):
            value = _resolve(node.value, strings)
            for target in node.targets:
                if isinstance(target, ast.Name):
                    if value is None:
                        strings.pop(target.id, None)
                    else:
                        strings[target.id] = value
            continue
        func = node.func
        name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
        owner = func.value.id if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) else ""
        found: list[ast.expr] = []
        if name == "open" and node.args:
            mode = node.args[1] if len(node.args) > 1 else next(
                (keyword.value for keyword in node.keywords if keyword.arg == "mode"), None)
            if isinstance(mode, ast.Constant) and isinstance(mode.value, str) and set(mode.value) & set("wax+"):
                found = [node.args[0]]
        elif isinstance(func, ast.Attribute) and name in WRITE_METHODS | MOVE_METHODS and owner not in ("os", "str"):
            found = [func.value] + (list(node.args[:1]) if name in MOVE_METHODS else [])
        elif owner == "shutil" and name.startswith(("copy", "move")) and len(node.args) >= 2:
            found = [node.args[1]] + ([node.args[0]] if name == "move" else [])
        elif owner == "os" and name in ("remove", "unlink") and node.args:
            found = [node.args[0]]
        elif owner == "os" and name in ("rename", "replace") and len(node.args) >= 2:
            found = list(node.args[:2])
        for path in (_resolve(expr, strings) for expr in found):
            if path:
                targets.append(path)
            else:
                unresolved += 1
    if unresolved:  # a write to a path the script builds: take every path it names
        targets += PATH_LITERAL.findall(script) or [UNKNOWN]
    return sorted(set(targets))


def shell_writes(command: str, cwd: str) -> list[tuple[str, str | None]]:
    """The paths that a shell command writes, resolved against cwd, each with its new content if known."""
    bodies: list[str] = []

    def keep(match: re.Match[str]) -> str:
        bodies.append(match.group(4))
        return f"<< __HEREDOC_{len(bodies) - 1}__{match.group(3)}"

    text = HEREDOC.sub(keep, command)
    writes: list[tuple[str, str | None]] = []
    variables: dict[str, str] = {}
    here = cwd

    def expand(word: str) -> str:
        return VARIABLE.sub(lambda match: variables.get(match.group(1) or match.group(2), match.group(0)), word)

    def place(word: str) -> str:
        if word.startswith("<"):
            return word
        if "$" in word or "`" in word:
            return UNKNOWN  # a variable from another command: the file is unknown
        return os.path.join(here, word)

    for words in simple_commands(text):
        if all(ASSIGNMENT.match(word) for word in words):
            for word in words:
                match = ASSIGNMENT.match(word)
                if match:
                    variables[match.group(1)] = expand(match.group(2))
            continue
        heredoc = next((bodies[int(match.group(1))] for match in map(MARK.match, words) if match), None)
        words = [expand(word) for word in words if not MARK.match(word)]
        redirects = [index for index, word in enumerate(words) if word in (">", ">>", ">|")]
        name = os.path.basename(next((word for word in words if not ASSIGNMENT.match(word)), ""))
        for index in redirects:
            if index + 1 < len(words):
                target = words[index + 1]
                if not target.startswith("&") and target != "/dev/null" and not target.isdigit():
                    content = heredoc if name == "cat" and words[index] == ">" else None
                    writes.append((place(target), content))
        skip = set(redirects) | {index + 1 for index in redirects}
        words = [word for index, word in enumerate(words) if index not in skip and not set(word) <= set("<>&|")]
        while words and ASSIGNMENT.match(words[0]):
            words = words[1:]  # VAR=value before the command
        while words and words[0] in ("sudo", "env", "command", "time", "nohup", "exec"):
            words = words[1:]
        if not words:
            continue
        name, rest = os.path.basename(words[0]), words[1:]
        found: list[str] = []
        if name == "cd" and rest:
            here = os.path.join(here, rest[0])
        elif PYTHON.match(name) or (name in ("uv", "poetry") and "python" in rest[:3]):
            script = heredoc if heredoc is not None and ("-" in rest or not _operands(rest)) else None
            if "-c" in rest and rest.index("-c") + 1 < len(rest):
                script = rest[rest.index("-c") + 1]
            found = python_writes(script) if script is not None else []
        elif name in ("sed", "perl") and any(re.match(r"^-[a-zA-Z]*i|^--in-place", word) for word in rest):
            found = _in_place_operands(name, rest)
        elif name in ("tee", "rm", "touch", "truncate", "unlink", "shred"):
            found = [word for word in _operands(rest) if not re.match(r"^\d+[KMG]?$", word)]
        elif name == "mv":
            found = _operands(rest)
        elif name in ("cp", "install", "ln"):
            found = _operands(rest)[-1:]
        elif name == "git" and rest:
            sub, args = rest[0], rest[1:]
            if sub in ("checkout", "restore") and "--" in args:
                found = args[args.index("--") + 1:]
            elif sub == "restore":
                found = [word for word in args if not word.startswith("-")]
            elif sub in ("rm", "mv"):
                found = _operands(args)
            elif sub in ("apply", "am", "stash"):
                found = [UNKNOWN]
        elif name == "patch":
            found = [UNKNOWN]
        writes += [(place(word), None) for word in found]
    return writes
