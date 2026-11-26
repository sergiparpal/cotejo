"""Fingerprints identify content per input type, without run artifacts (SPEC.md §4.1)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from cotejo import snapshot


def git_repo(root: Path, files: dict[str, str]) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    return root


def test_input_types_follow_the_declared_classification():
    assert snapshot.input_type("test_cart.py") == "tests"
    assert snapshot.input_type("pkg/cart_test.py") == "tests"
    assert snapshot.input_type("conftest.py") == "tests"
    assert snapshot.input_type("tests/data/sample.json") == "tests"
    assert snapshot.input_type("tests/helpers.py") == "tests"
    assert snapshot.input_type("pytest.ini") == "config"
    assert snapshot.input_type("pyproject.toml") == "config"
    assert snapshot.input_type("tests/pytest.ini") == "config"
    assert snapshot.input_type("cart.py") == "code"
    assert snapshot.input_type("README.md") == "code"


def test_run_artifacts_are_left_out(tmp_path: Path):
    root = git_repo(tmp_path / "repo", {"cart.py": "x = 1\n", "test_cart.py": "def test_x(): pass\n"})
    (root / "__pycache__").mkdir()
    (root / "__pycache__" / "cart.cpython-312.pyc").write_bytes(b"\0")
    (root / ".pytest_cache").mkdir()
    (root / ".pytest_cache" / "README.md").write_text("cache")
    assert sorted(snapshot.manifest(root)) == ["cart.py", "test_cart.py"]
    assert sorted(snapshot.manifest(root, use_git=False)) == ["cart.py", "test_cart.py"]


def test_untracked_files_count_and_ignored_files_do_not(tmp_path: Path):
    root = git_repo(tmp_path / "repo", {"cart.py": "x = 1\n", ".gitignore": "local.db\n"})
    (root / "extra.py").write_text("y = 2\n")
    (root / "local.db").write_text("rows")
    assert sorted(snapshot.manifest(root)) == [".gitignore", "cart.py", "extra.py"]


def test_a_fingerprint_identifies_content_not_events(tmp_path: Path):
    root = git_repo(tmp_path / "repo", {"cart.py": "x = 1\n", "test_cart.py": "def test_x(): pass\n"})
    before = snapshot.fingerprints(snapshot.manifest(root), "env")
    (root / "cart.py").write_text("x = 2\n")
    changed = snapshot.fingerprints(snapshot.manifest(root), "env")
    (root / "cart.py").write_text("x = 1\n")
    undone = snapshot.fingerprints(snapshot.manifest(root), "env")
    assert changed["code"] != before["code"]
    assert changed["tests"] == before["tests"] and changed["config"] == before["config"]
    assert undone == before


def test_each_input_type_has_its_own_fingerprint(tmp_path: Path):
    root = git_repo(tmp_path / "repo", {"cart.py": "x = 1\n", "test_cart.py": "def test_x(): pass\n"})
    before = snapshot.fingerprints(snapshot.manifest(root), "env")
    (root / "test_cart.py").write_text("def test_x(): assert True\n")
    (root / "pytest.ini").write_text("[pytest]\n")
    after = snapshot.fingerprints(snapshot.manifest(root), "env")
    assert after["code"] == before["code"]
    assert after["tests"] != before["tests"]
    assert after["config"] != before["config"]


def test_configuration_options_count_as_configuration():
    files = {"cart.py": "a" * 64}
    plain = snapshot.fingerprints(files, "env")
    with_options = snapshot.fingerprints(files, "env", ["-o", "addopts="])
    assert plain["code"] == with_options["code"]
    assert plain["config"] != with_options["config"]


def test_the_environment_lists_installed_packages():
    description = snapshot.environment_description()
    assert description["implementation"]
    assert any(package.startswith("pytest==") for package in description["packages"])
    assert snapshot.environment_fingerprint(description) == snapshot.environment_fingerprint(dict(description))
