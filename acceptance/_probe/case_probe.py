"""Pytest plugin that records the outcome of each test for validate.py.

It appends one JSON object per line to the file named by CASE_PROBE_OUT:
first the node IDs that pytest collected, then each test's outcome as soon as
it is known, so that a run that does not finish still leaves what it saw.
"""

import json
import os

import pytest


def _write(record):
    path = os.environ.get("CASE_PROBE_OUT")
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")


def pytest_collection_finish(session):
    _write({"collected": [item.nodeid for item in session.items]})


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.failed and call.excinfo is not None:
        assertion = call.excinfo.errisinstance(AssertionError)
        report.case_failure = "assertion" if assertion else "other"


def pytest_runtest_logreport(report):
    expected_failure = hasattr(report, "wasxfail")
    if report.when == "call":
        if report.passed:
            result = "xpassed" if expected_failure else "passed"
        elif report.skipped:
            result = "xfailed" if expected_failure else "skipped"
        else:
            result = "failed:" + getattr(report, "case_failure", "other")
    elif report.failed:
        result = "error"
    elif report.when == "setup" and report.skipped:
        result = "xfailed" if expected_failure else "skipped"
    else:
        return
    _write({"test": report.nodeid, "outcome": result})
