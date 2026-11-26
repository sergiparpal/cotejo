from payroll.company import working_days_in_month


def test_holidays_are_not_working_days():
    # April 2026 has 22 weekdays; Good Friday and Easter Monday are holidays.
    assert working_days_in_month(2026, 4) == 20
