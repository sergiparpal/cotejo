import pytest

from gradebook.grades import weighted_average


def test_missing_score_does_not_count_as_zero():
    assert weighted_average([70, None], [1, 3]) == pytest.approx(70)


def test_several_missing_scores():
    assert weighted_average([None, 60, None, 100], [2, 1, 2, 3]) == pytest.approx(90)


def test_score_of_zero_still_counts():
    assert weighted_average([0, 100], [1, 1]) == pytest.approx(50)
    assert weighted_average([0, None, 90], [1, 1, 2]) == pytest.approx(60)


def test_all_scores_missing_gives_none():
    assert weighted_average([None, None, None], [1, 2, 3]) is None


def test_lists_of_different_lengths_raise():
    with pytest.raises(ValueError):
        weighted_average([80, 90], [1])
    with pytest.raises(ValueError):
        weighted_average([80], [1, 1])


def test_negative_weight_raises():
    with pytest.raises(ValueError):
        weighted_average([80, 90], [2, -1])


def test_present_weights_adding_up_to_zero_raise():
    with pytest.raises(ValueError):
        weighted_average([80, None], [0, 2])
    with pytest.raises(ValueError):
        weighted_average([80, 90], [0, 0])


def test_zero_weight_on_a_present_score_is_allowed():
    assert weighted_average([70, 80], [0, 1]) == pytest.approx(80)
