from reporting.csvout import to_csv


def test_header_comes_first():
    assert to_csv([], ["name", "city"]) == "name,city\n"


def test_one_line_per_row():
    rows = [{"name": "Jane", "city": "Leeds"}, {"name": "Amir", "city": "York"}]
    assert to_csv(rows, ["name", "city"]) == "name,city\nJane,Leeds\nAmir,York\n"


def test_columns_follow_the_given_order():
    rows = [{"city": "Leeds", "name": "Jane", "age": 41}]
    assert to_csv(rows, ["name", "city"]) == "name,city\nJane,Leeds\n"


def test_numbers_are_written_as_text():
    assert to_csv([{"qty": 3, "price": 2.5}], ["qty", "price"]) == "qty,price\n3,2.5\n"


def test_a_field_with_a_comma_is_quoted():
    rows = [{"name": "Smith, Jane", "city": "Leeds"}]
    assert to_csv(rows, ["name", "city"]) == 'name,city\n"Smith, Jane",Leeds\n'
