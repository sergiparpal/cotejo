from reviews.ratings import average_rating


def test_a_product_without_reviews_averages_zero():
    assert average_rating([]) == 0.0


def test_a_quarter_rounds_up():
    assert average_rating([4, 4, 5, 4]) == 4.3


def test_two_thirds_round_up():
    assert average_rating([4, 5, 5]) == 4.7


def test_another_quarter_rounds_up():
    assert average_rating([2, 2, 3, 2]) == 2.3


def test_three_quarters_round_up():
    assert average_rating([5, 5, 5, 4]) == 4.8


def test_a_half_between_two_tenths_rounds_up():
    assert average_rating([5] * 7 + [4] * 13) == 4.4


def test_less_than_a_half_rounds_down():
    assert average_rating([4, 4, 5, 5, 4, 5, 4]) == 4.4


def test_one_third_and_two_thirds():
    assert average_rating([1, 1, 2]) == 1.3
    assert average_rating([1, 2, 2]) == 1.7


def test_exact_averages_keep_their_value():
    assert average_rating([3, 4]) == 3.5
    assert average_rating([5]) == 5.0
