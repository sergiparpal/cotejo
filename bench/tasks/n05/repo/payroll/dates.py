"""Date arithmetic for the payroll."""

from datetime import date, timedelta


def business_days(start: date, end: date) -> int:
    """Return the number of business days from start to end."""
    days = 0
    day = start
    while day < end:
        days += 1
        day += timedelta(days=1)
    return days


def month_bounds(year: int, month: int) -> tuple[date, date]:
    """Return the first and the last day of a month."""
    first = date(year, month, 1)
    following = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return first, following - timedelta(days=1)
