"""What the stopwatch shows on its display."""

from stopwatch.laps import LapTimer


def format_duration(seconds: int) -> str:
    """Format a duration in whole seconds for the display, such as "4:05"."""
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes}:{seconds:02d}"


def lap_lines(timer: LapTimer) -> list[str]:
    """One line per lap, with the fastest lap marked by a star."""
    fastest = timer.fastest()
    lines = []
    for number, length in enumerate(timer.laps, start=1):
        mark = " *" if length == fastest else ""
        lines.append(f"Lap {number}  {format_duration(length)}{mark}")
    return lines
