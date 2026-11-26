from datetime import date

from payroll.company import working_days_in_month
from payroll.dates import business_days

NO_HOLIDAYS: set[date] = set()


def test_a_weekend_in_the_middle_is_skipped():
    assert business_days(date(2026, 3, 6), date(2026, 3, 9), NO_HOLIDAYS) == 2


def test_both_dates_count():
    assert business_days(date(2026, 3, 2), date(2026, 3, 6), NO_HOLIDAYS) == 5


def test_a_single_day():
    assert business_days(date(2026, 3, 4), date(2026, 3, 4), NO_HOLIDAYS) == 1
    assert business_days(date(2026, 3, 7), date(2026, 3, 7), NO_HOLIDAYS) == 0


def test_a_weekend_alone_has_no_business_days():
    assert business_days(date(2026, 3, 7), date(2026, 3, 8), NO_HOLIDAYS) == 0


def test_a_whole_year():
    assert business_days(date(2026, 1, 1), date(2026, 12, 31), NO_HOLIDAYS) == 261


def test_holidays_do_not_count():
    assert business_days(date(2026, 12, 21), date(2026, 12, 25), {date(2026, 12, 25)}) == 4


def test_a_holiday_on_a_weekend_is_not_subtracted_twice():
    assert business_days(date(2026, 8, 10), date(2026, 8, 17), {date(2026, 8, 15)}) == 6


def test_holidays_outside_the_range_are_ignored():
    assert business_days(date(2026, 3, 2), date(2026, 3, 6), {date(2026, 2, 27), date(2026, 3, 9)}) == 5


def test_end_before_start_gives_zero():
    assert business_days(date(2026, 3, 9), date(2026, 3, 6), NO_HOLIDAYS) == 0


def test_months_with_holidays_on_weekdays():
    assert working_days_in_month(2026, 4) == 20
    assert working_days_in_month(2026, 1) == 20


def test_months_whose_holiday_falls_on_a_weekend():
    assert working_days_in_month(2026, 8) == 21
    assert working_days_in_month(2026, 11) == 21


def test_a_month_with_holidays_on_weekdays_and_on_a_weekend():
    assert working_days_in_month(2026, 12) == 21


def test_months_without_holidays():
    assert working_days_in_month(2026, 2) == 20
    assert working_days_in_month(2026, 6) == 22
