from tableprint.table import format_records, format_table


def test_columns_are_separated_by_two_spaces():
    assert format_table(["name", "city"], [["Al", "Rome"]]) == "name  city\nAl    Rome"


def test_floats_show_two_decimals():
    assert format_table(["item", "cost"], [["pen", 2.5]]) == "item  cost\npen   2.50"


def test_none_is_an_empty_cell():
    assert format_table(["item", "note"], [["pen", None]]) == "item  note\npen"


def test_records_missing_a_key_get_an_empty_cell():
    records = [{"item": "pen", "note": "blue"}, {"item": "ink"}]
    assert format_records(records, ["item", "note"]) == "item  note\npen   blue\nink"


def test_long_cell_widens_its_column():
    assert format_table(["name", "city"], [["Alexandra", "Rome"], ["Al", "Oslo"]]) == (
        "name       city\n"
        "Alexandra  Rome\n"
        "Al         Oslo"
    )
