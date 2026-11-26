"""The case runner's comparison rules follow acceptance/FORMAT.md."""

from __future__ import annotations

from cotejo.cases import exact, matches


def test_listed_keys_must_be_equal_and_others_are_ignored():
    assert matches({"kind": "a"}, {"kind": "a", "extra": 1})
    assert not matches({"kind": "a"}, {"kind": "b"})
    assert not matches({"kind": "a", "cause": "x"}, {"kind": "a"})
    assert matches({"requirements": {}}, {"requirements": {}})
    assert not matches({"requirements": {}}, {"requirements": {"R0": "violated"}})


def test_contains_keys_are_substrings_of_the_field_without_the_suffix():
    assert matches({"initial_contains": "== 10"}, {"initial": "assert x == 10\n"})
    assert not matches({"initial_contains": "== 10"}, {"initial": "assert x > 0\n"})
    assert not matches({"current_contains": "x"}, {"initial": "x"})


def test_exact_needs_a_different_entry_for_each_expected_one_and_nothing_left_over():
    assert exact([], []) == []
    assert exact([{"kind": "a"}], [{"kind": "a"}]) == []
    assert len(exact([], [{"kind": "a"}])) == 1
    assert len(exact([{"kind": "a"}, {"kind": "a"}], [{"kind": "a"}])) == 1
    # The general entry must not take the only entry the specific one can match.
    expected = [{"kind": "a"}, {"kind": "a", "object": "x"}]
    actual = [{"kind": "a", "object": "x"}, {"kind": "a", "object": "y"}]
    assert exact(expected, actual) == []
