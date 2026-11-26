import pytest

from reviews.ratings import check_stars, count_label, histogram


def test_check_stars_accepts_one_to_five():
    assert [check_stars(value) for value in (1, 3, 5)] == [1, 3, 5]


def test_check_stars_rejects_other_values():
    for value in (0, 6, -1):
        with pytest.raises(ValueError):
            check_stars(value)


def test_histogram_counts_each_number_of_stars():
    assert histogram([5, 4, 5, 1]) == {5: 2, 4: 1, 3: 0, 2: 0, 1: 1}


def test_count_label():
    assert count_label(0) == "No reviews yet"
    assert count_label(1) == "1 review"
    assert count_label(12) == "12 reviews"
