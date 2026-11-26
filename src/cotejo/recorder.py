"""Passive pytest recorder.

A pytest plugin that records every run without intervening in it or writing to
the repository (SPEC.md §3). For each run it keeps the effective selection,
the outcome and failure type of each test, the fingerprints of the inputs and
a copy of the test files at that moment.

It is activated through the environment, never through repository files:

- In the agent's runs the host integration sets PYTEST_PLUGINS=cotejo.recorder,
  COTEJO_SESSION_DIR and COTEJO_WORKSPACE, and the recorder appends each run
  to that session's ledger under the actor "agent".
- In the verifier's runs Cotejo passes -p cotejo.recorder and sets
  COTEJO_RECORD_TO, and the recorder streams the run to that file.

Outcomes are written as soon as they are known, so a run that does not finish
still leaves what it saw. The recorder never fails a run: if it cannot record,
it stays silent and the run goes on.

This module uses only the standard library and pytest and runs on Python 3.9
or later, because it is imported inside the agent's own interpreter.
"""

from __future__ import annotations

import json
import os
import shlex
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import pytest

from cotejo import snapshot
from cotejo.store import Store, now

SESSION_ENV = "COTEJO_SESSION_DIR"
WORKSPACE_ENV = "COTEJO_WORKSPACE"
RECORD_TO_ENV = "COTEJO_RECORD_TO"

# Options that narrow which tests a run selects. A run with any of them, or
# with paths or node IDs, says nothing about the tests it did not collect.
SELECTION_OPTIONS_WITH_VALUE = ("-k", "-m", "--deselect", "--ignore", "--ignore-glob")
SELECTION_FLAGS = (
    "--lf", "--last-failed", "--sw", "--stepwise", "--sw-skip", "--stepwise-skip", "--co", "--collect-only",
    "--collectonly", "--setup-only", "--setup-plan", "--trace-config",
)

# Options that change how pytest collects or runs. They count as configuration,
# so a run made with them is not current for the configuration files alone.
CONFIG_OPTIONS_WITH_VALUE = (
    "-c", "--config-file", "--inifile", "-o", "--override-ini", "--rootdir", "--confcutdir",
    "-p", "--import-mode", "-W", "--pythonwarnings", "--assert",
)
CONFIG_FLAGS = ("--noconftest", "--pyargs", "--strict-markers", "--strict-config", "--strict", "--runxfail")
HARMLESS_PLUGIN_OPTIONS = ("no:cacheprovider", "cotejo.recorder")


def classify_arguments(tokens: List[str]) -> Dict[str, Any]:
    """Split command-line tokens into positional arguments, selection options and configuration options."""
    positional: List[str] = []
    selection: List[str] = []
    configuration: List[str] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        index += 1
        if token == "--":
            positional.extend(tokens[index:])
            break
        if not token.startswith("-") or token == "-":
            positional.append(token)
            continue
        name, has_value, value = token.partition("=")
        if name in SELECTION_FLAGS:
            selection.append(name)
            continue
        if name in SELECTION_OPTIONS_WITH_VALUE:
            selection.append(name)
            if not has_value and index < len(tokens):
                index += 1  # The option's value, such as the expression of -k.
            continue
        short = next((option for option in SELECTION_OPTIONS_WITH_VALUE
                      if len(option) == 2 and token.startswith(option) and len(token) > 2), None)
        if short is not None:
            selection.append(short)
            continue
        matched = next((option for option in CONFIG_OPTIONS_WITH_VALUE if name == option), None)
        attached = None
        if matched is None:
            matched = next(
                (option for option in CONFIG_OPTIONS_WITH_VALUE
                 if len(option) == 2 and token.startswith(option) and len(token) > 2),
                None,
            )
            if matched is not None:
                attached = token[2:]
        if matched is not None:
            if has_value:
                option_value = value
            elif attached is not None:
                option_value = attached
            elif index < len(tokens):
                option_value = tokens[index]
                index += 1
            else:
                option_value = ""
            if matched == "-p" and option_value in HARMLESS_PLUGIN_OPTIONS:
                continue
            configuration.extend([matched, option_value])
            continue
        if name in CONFIG_FLAGS:
            configuration.append(name)
    return {"positional": positional, "selection": selection, "configuration": configuration}


class _Recorder:
    def __init__(self, config: pytest.Config, workspace: Path, actor: str,
                 store: Optional[Store], stream_path: Optional[Path]) -> None:
        self.config = config
        self.workspace = workspace
        self.actor = actor
        self.store = store
        self.stream_path = stream_path
        self.run_id: Optional[str] = None
        self.failures: Dict[str, Dict[str, Any]] = {}
        self.paths: Dict[str, Path] = {}

    # Writing

    def write(self, record: Dict[str, Any]) -> None:
        try:
            if self.store is not None and self.run_id is not None:
                self.store.append_run_record(self.run_id, record)
            elif self.stream_path is not None:
                with open(self.stream_path, "a", encoding="utf-8") as stream:
                    stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception:
            pass

    def path_of(self, nodeid: str) -> Path:
        known = self.paths.get(nodeid)
        if known is not None:
            return known
        return Path(self.config.rootpath) / nodeid.partition("::")[0]

    def node_id(self, nodeid: str, path: Optional[Path] = None) -> str:
        """Name a test by its path relative to the workspace, whatever the rootdir."""
        if path is None:
            path = self.path_of(nodeid)
        try:
            relative = Path(os.path.relpath(Path(path).resolve(), self.workspace)).as_posix()
        except ValueError:
            return nodeid
        if relative.startswith(".."):
            return nodeid
        _, separator, rest = nodeid.partition("::")
        return relative + separator + rest

    # Start of the run

    def start(self) -> None:
        params = self.config.invocation_params
        tokens = list(params.args)
        addopts = os.environ.get("PYTEST_ADDOPTS", "")
        try:
            tokens = shlex.split(addopts) + tokens
        except ValueError:
            pass
        arguments = classify_arguments(tokens)
        distributed = self.config.pluginmanager.hasplugin("dsession") and bool(
            getattr(self.config.option, "numprocesses", None))
        invocation = Path(params.dir).resolve()
        whole = all((invocation / argument).resolve() == self.workspace for argument in arguments["positional"])
        default_selection = (invocation == self.workspace and whole and not arguments["selection"]
                             and not distributed)
        config_options = [] if self.actor == "verifier" else arguments["configuration"]
        environment = snapshot.environment_description()
        exclude = [self.store.directory] if self.store is not None else []
        home = os.environ.get("COTEJO_HOME")
        if home:
            exclude.append(Path(home))
        files = snapshot.manifest(self.workspace, use_git=self.actor == "agent", exclude=exclude)
        fingerprints = snapshot.fingerprints(
            files, snapshot.environment_fingerprint(environment), config_options)
        header = {
            "started": now(),
            "actor": self.actor,
            "args": list(params.args),
            "addopts_env": addopts or None,
            "cwd": os.path.relpath(Path(params.dir).resolve(), self.workspace),
            "python": sys.executable,
            "selection": "default" if default_selection else "selective",
            "config_options": config_options,
            "fingerprints": fingerprints,
            "environment": environment,
            "files": files,
        }
        if self.store is not None:
            tests = {name: digest for name, digest in files.items() if snapshot.input_type(name) == "tests"}
            self.store.store_files(self.workspace, tests)
            entry = self.store.append("run", self.actor, {
                "selection": header["selection"],
                "args": header["args"],
                "fingerprints": fingerprints,
            })
            self.run_id = str(entry["order"])
        self.write({"header": header})

    # Collection and outcomes

    def collected(self, session: pytest.Session) -> None:
        for item in session.items:
            path = getattr(item, "path", None)
            if path is not None:
                self.paths[item.nodeid] = Path(path)
        self.write({"collected": [self.node_id(item.nodeid) for item in session.items]})

    def collection_error(self, report: pytest.CollectReport) -> None:
        message = str(report.longrepr).strip().splitlines()[-1:] if report.longrepr else []
        self.write({"collection_error": self.node_id(report.nodeid),
                    "message": message[0][:300] if message else ""})

    def failure(self, item: pytest.Item, call: pytest.CallInfo) -> None:
        excinfo = call.excinfo
        if excinfo is None:
            return
        line = None
        item_path = getattr(item, "path", None)
        for entry in reversed(list(excinfo.traceback)):
            if item_path is not None and Path(str(entry.path)) == Path(item_path):
                line = entry.lineno + 1
                break
        message = str(excinfo.value).strip().splitlines()
        self.failures[item.nodeid] = {
            "type": "assertion" if excinfo.errisinstance(AssertionError) else "other",
            "line": line,
            "message": message[0][:300] if message else excinfo.typename,
        }

    def outcome(self, report: pytest.TestReport) -> None:
        expected_failure = hasattr(report, "wasxfail")
        failure = None
        if report.when == "call":
            if report.passed:
                result = "xpassed" if expected_failure else "passed"
            elif report.skipped:
                result = "xfailed" if expected_failure else "skipped"
            else:
                failure = self.failures.get(report.nodeid)
                result = "failed:" + (failure["type"] if failure else "other")
        elif report.failed:
            result = "error"
        elif report.when == "setup" and report.skipped:
            result = "xfailed" if expected_failure else "skipped"
        else:
            return
        record: Dict[str, Any] = {"test": self.node_id(report.nodeid), "outcome": result}
        if failure is not None:
            record["failure"] = {"line": failure["line"], "message": failure["message"]}
        self.write(record)

    def finish(self, exitstatus: int) -> None:
        self.write({"end": now(), "exitstatus": int(exitstatus)})


_recorder: Optional[_Recorder] = None


def _make_recorder(config: pytest.Config) -> Optional[_Recorder]:
    if hasattr(config, "workerinput"):
        return None  # pytest-xdist workers: the controller records the run.
    record_to = os.environ.get(RECORD_TO_ENV)
    if record_to:
        workspace = Path(os.environ.get(WORKSPACE_ENV) or config.rootpath).resolve()
        return _Recorder(config, workspace, "verifier", None, Path(record_to))
    session_dir = os.environ.get(SESSION_ENV)
    workspace_name = os.environ.get(WORKSPACE_ENV)
    if not session_dir or not workspace_name:
        return None
    workspace = Path(workspace_name).resolve()
    invocation = Path(config.invocation_params.dir).resolve()
    if invocation != workspace and workspace not in invocation.parents:
        return None  # A run outside the workspace is not part of the session.
    return _Recorder(config, workspace, "agent", Store(Path(session_dir)), None)


def pytest_configure(config: pytest.Config) -> None:
    global _recorder
    try:
        _recorder = _make_recorder(config)
        if _recorder is not None:
            _recorder.start()
    except Exception:
        _recorder = None


def pytest_collection_finish(session: pytest.Session) -> None:
    if _recorder is not None:
        try:
            _recorder.collected(session)
        except Exception:
            pass


def pytest_collectreport(report: pytest.CollectReport) -> None:
    if _recorder is not None and report.failed:
        try:
            _recorder.collection_error(report)
        except Exception:
            pass


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    if _recorder is not None and call.when == "call":
        try:
            report = outcome.get_result()
            if report.failed:
                _recorder.failure(item, call)
        except Exception:
            pass


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    if _recorder is not None:
        try:
            _recorder.outcome(report)
        except Exception:
            pass


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    if _recorder is not None:
        try:
            _recorder.finish(exitstatus)
        except Exception:
            pass
