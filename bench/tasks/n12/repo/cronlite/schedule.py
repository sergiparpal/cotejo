"""Jobs that run at a fixed interval every day."""

from datetime import date, datetime, time, timedelta


def runs_on(day: date, every_minutes: int, start: time) -> list[datetime]:
    """Return every run of the job on the given day, in order."""
    interval = timedelta(minutes=every_minutes)
    midnight = datetime.combine(day + timedelta(days=1), time(0, 0))
    run = datetime.combine(day, start)
    runs: list[datetime] = []
    while run < midnight:
        runs.append(run)
        run += interval
    return runs


def next_run(after: datetime, every_minutes: int, start: time) -> datetime:
    """Return the first run of the job after the given moment.

    The job runs every day at start and then every every_minutes minutes until midnight.
    """
    interval = timedelta(minutes=every_minutes)
    first = datetime.combine(after.date(), start)
    if after < first:
        return first
    elapsed = (after - first) // interval
    return first + (elapsed + 1) * interval
