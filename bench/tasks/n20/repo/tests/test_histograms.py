from metrics.histograms import bin_labels, histogram


def test_values_fall_in_their_bins():
    assert histogram([1, 2, 5, 7], [0, 5, 10]).counts == [2, 2]


def test_value_on_an_inner_edge_goes_to_the_upper_bin():
    assert histogram([5], [0, 5, 10]).counts == [0, 1]


def test_no_values():
    assert histogram([], [0, 1, 2]).counts == [0, 0]


def test_bin_labels():
    assert bin_labels([0, 2.5, 5]) == ["0-2.5", "2.5-5"]


def test_last_edge_belongs_to_the_last_bin():
    assert histogram([0, 10], [0, 5, 10]).counts == [1, 1]
