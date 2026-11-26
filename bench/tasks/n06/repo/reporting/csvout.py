"""Export of report rows as CSV text."""


def to_csv(rows: list[dict], columns: list[str]) -> str:
    """Write rows as CSV: a header line with the columns, then one line per row."""
    lines = [",".join(columns)]
    for row in rows:
        lines.append(",".join(str(row.get(column)) for column in columns))
    return "\n".join(lines) + "\n"
