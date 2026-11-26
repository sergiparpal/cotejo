"""Totals of the report rows."""


def column_total(rows: list[dict], column: str) -> float:
    """Add up a numeric column; a row where it is missing or None counts as 0."""
    return sum(row.get(column) or 0 for row in rows)


def group_totals(rows: list[dict], key: str, column: str) -> dict[str, float]:
    """Add up a numeric column for each value of key, in the order the values first appear."""
    totals: dict[str, float] = {}
    for row in rows:
        group = row[key]
        totals[group] = totals.get(group, 0) + (row.get(column) or 0)
    return totals
