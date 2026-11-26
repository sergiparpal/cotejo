"""The company's working calendar."""

from datetime import date

from payroll.dates import business_days, month_bounds

# The public holidays on which the offices close in 2026.
HOLIDAYS = frozenset({
    date(2026, 1, 1),
    date(2026, 1, 6),
    date(2026, 4, 3),
    date(2026, 4, 6),
    date(2026, 5, 1),
    date(2026, 8, 15),
    date(2026, 11, 1),
    date(2026, 12, 8),
    date(2026, 12, 25),
    date(2026, 12, 26),
})


def working_days_in_month(year: int, month: int) -> int:
    """Return the number of days the staff works in a month."""
    first, last = month_bounds(year, month)
    holidays = sum(1 for day in HOLIDAYS if first <= day <= last)
    return business_days(first, last) - holidays
