from datetime import date

from payroll.dates import business_days, month_bounds


def test_bounds_of_a_long_month():
    assert month_bounds(2026, 3) == (date(2026, 3, 1), date(2026, 3, 31))


def test_bounds_of_february_in_a_leap_year():
    assert month_bounds(2024, 2) == (date(2024, 2, 1), date(2024, 2, 29))


def test_bounds_of_december():
    assert month_bounds(2026, 12) == (date(2026, 12, 1), date(2026, 12, 31))


def test_business_days_skip_the_weekend():
    friday, monday = date(2026, 3, 6), date(2026, 3, 9)
    assert business_days(friday, monday, set()) == 2
