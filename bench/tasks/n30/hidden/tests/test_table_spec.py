import pytest

from tableprint.table import format_table


def lines(headers, rows):
    return format_table(headers, rows).splitlines()


def test_a_column_is_as_wide_as_its_longest_cell():
    assert lines(["code", "city"], [["X", "Reykjavik"], ["LONGCODE", "Oslo"]]) == [
        "code      city",
        "X         Reykjavik",
        "LONGCODE  Oslo",
    ]


def test_the_statement_example():
    assert lines(["item", "qty"], [["notebook", 12], ["pen", 3]]) == [
        "item      qty",
        "notebook   12",
        "pen         3",
    ]


def test_ints_and_floats_are_right_aligned_and_text_left_aligned():
    assert lines(["code", "price", "label"], [["A1", 9.5, "x"], ["B22", 120.0, "long label"]]) == [
        "code  price   label",
        "A1      9.50  x",
        "B22   120.00  long label",
    ]


def test_alignment_follows_the_type_of_each_cell():
    assert lines(["value", "unit"], [[42, "kg"], ["n/a", "kg"], [-3.5, "kg"]]) == [
        "value  unit",
        "   42  kg",
        "n/a    kg",
        "-3.50  kg",
    ]


def test_headers_stay_left_aligned_over_numbers():
    assert lines(["n", "name"], [[1000, "pen"], [7, "ink"]]) == [
        "n     name",
        "1000  pen",
        "   7  ink",
    ]


def test_none_is_an_empty_cell_that_does_not_widen_its_column():
    assert lines(["a", "b", "c"], [["x", None, "z"]]) == ["a  b  c", "x     z"]


def test_short_rows_are_padded_with_empty_cells():
    assert lines(["item", "qty", "note"], [["pen", 3, "blue"], ["eraser"], ["ink", 12]]) == [
        "item    qty  note",
        "pen       3  blue",
        "eraser",
        "ink      12",
    ]


def test_a_row_longer_than_the_headers_raises():
    with pytest.raises(ValueError):
        format_table(["a", "b"], [["x", "y"], ["x", "y", "z"]])


def test_no_line_ends_in_whitespace():
    text = format_table(["name", "note", "qty"], [["pen", "", 1], ["ink", None, None], ["a long name", "x", 2.0]])
    assert len(text.splitlines()) == 4
    assert all(line == line.rstrip() for line in text.splitlines())
