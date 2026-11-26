import pytest

from metrics.histograms import histogram


def test_last_edge_counts_in_the_last_bin():
    result = histogram([10, 9.5, 10], [0, 5, 10])
    assert result.counts == [0, 3]
    assert result.below == 0
    assert result.above == 0


def test_first_edge_counts_in_the_first_bin():
    assert histogram([0], [0, 5, 10]).counts == [1, 0]


def test_single_bin_includes_both_edges():
    assert histogram([1, 2, 3], [1, 3]).counts == [3]


def test_values_below_the_first_edge():
    result = histogram([-1, -0.5, 3], [0, 5, 10])
    assert result.counts == [1, 0]
    assert result.below == 2
    assert result.above == 0


def test_values_above_the_last_edge():
    result = histogram([10.01, 99, 4], [0, 5, 10])
    assert result.counts == [1, 0]
    assert result.below == 0
    assert result.above == 2


def test_every_value_is_counted_once():
    result = histogram([-3, 0, 2.5, 5, 7.5, 10, 12, 10], [0, 5, 10])
    assert result.counts == [2, 4]
    assert result.below == 1
    assert result.above == 1


def test_no_values():
    result = histogram([], [0, 1])
    assert result.counts == [0]
    assert result.below == 0
    assert result.above == 0


def test_edges_need_at_least_two_values():
    with pytest.raises(ValueError):
        histogram([1], [5])
    with pytest.raises(ValueError):
        histogram([], [])


def test_edges_must_increase_strictly():
    with pytest.raises(ValueError):
        histogram([1], [0, 5, 5, 10])
    with pytest.raises(ValueError):
        histogram([1], [10, 5, 0])
