import pytest

from gradebook.grades import letter_grade, weighted_average


def test_equal_weights():
    assert weighted_average([80, 90], [1, 1]) == 85


def test_heavier_final_exam():
    assert weighted_average([60, 90], [1, 3]) == 82.5


def test_weights_need_not_add_up_to_one():
    assert weighted_average([50, 100], [0.2, 0.3]) == pytest.approx(80)


def test_letter_grades():
    assert letter_grade(95) == "A"
    assert letter_grade(80) == "B"
    assert letter_grade(59.9) == "F"


def test_missing_score_is_left_out():
    assert weighted_average([80, None, 90], [1, 1, 2]) == pytest.approx(260 / 3)
