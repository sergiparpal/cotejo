"""Versions of a test and probe assertions (SPEC.md §4.1, §4.4 step 4)."""

from __future__ import annotations

from cotejo import testversions

MODULE = '''import pytest

from cart import count_items

SAMPLE = [("apple", 10)]


@pytest.mark.slow
def test_count():
    assert count_items(SAMPLE) == 10


def test_other():
    assert count_items([]) == 0


class TestCart:
    def test_method(self):
        assert True

    def test_second(self):
        assert True
'''


def test_source_includes_the_decorators():
    source = testversions.source_of(MODULE, "test_cart.py::test_count")
    assert source is not None
    assert source.startswith("@pytest.mark.slow\n")
    assert "== 10" in source
    assert testversions.source_of(MODULE, "test_cart.py::test_missing") is None


def test_editing_another_test_does_not_change_a_version():
    edited = MODULE.replace("count_items([]) == 0", "count_items([]) >= 0")
    added = MODULE + "\n\ndef test_new():\n    assert 1\n"
    version = testversions.version_of(MODULE, "test_cart.py::test_count")
    assert testversions.version_of(edited, "test_cart.py::test_count") == version
    assert testversions.version_of(added, "test_cart.py::test_count") == version
    assert testversions.version_of(edited, "test_cart.py::test_other") != testversions.version_of(
        MODULE, "test_cart.py::test_other")


def test_editing_shared_module_code_changes_every_version():
    edited = MODULE.replace('[("apple", 10)]', '[("apple", 1)]')
    for test in ("test_cart.py::test_count", "test_cart.py::test_other", "test_cart.py::TestCart::test_method"):
        assert testversions.version_of(edited, test) != testversions.version_of(MODULE, test)


def test_methods_and_parameters_are_resolved():
    second = MODULE.replace("    def test_second(self):\n        assert True", "    def test_second(self):\n        assert 0")
    method = "test_cart.py::TestCart::test_method"
    assert testversions.version_of(second, method) == testversions.version_of(MODULE, method)
    assert testversions.version_of(MODULE, "test_cart.py::test_count[1-2]") == testversions.version_of(
        MODULE, "test_cart.py::test_count")
    assert testversions.version_of(MODULE, "test_cart.py::check_count") is None


def test_probe_assertions_have_a_constant_condition():
    text = "def test_x():\n    assert False, price(3)\n    assert price(3) == 42\n    assert not True\n"
    assert testversions.is_probe(text, 2)
    assert not testversions.is_probe(text, 3)
    assert testversions.is_probe(text, 4)
    assert not testversions.is_probe(text, None)
