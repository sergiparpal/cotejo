"""Plain-text tables for the command-line reports."""


def cell_text(value: object) -> str:
    """How a value shows in a cell: floats with two decimals, None as an empty cell."""
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def format_table(headers: list[str], rows: list[list[object]]) -> str:
    """Lay out rows under headers, in columns separated by two spaces."""
    widths = [len(header) for header in headers]
    lines = [headers] + [[cell_text(value) for value in row] for row in rows]
    return "\n".join("  ".join(text.ljust(width) for text, width in zip(line, widths)).rstrip()
                     for line in lines)


def format_records(records: list[dict[str, object]], columns: list[str]) -> str:
    """A table with one row per record and one column per key in columns."""
    return format_table(columns, [[record.get(column) for column in columns] for record in records])
