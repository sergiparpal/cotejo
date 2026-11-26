from reporting.csvout import to_csv


def test_a_field_with_a_comma_is_quoted():
    rows = [{"name": "Smith, Jane", "city": "Leeds"}]
    assert to_csv(rows, ["name", "city"]) == 'name,city\n"Smith, Jane",Leeds\n'


def test_double_quotes_inside_a_field_are_doubled():
    rows = [{"name": "Jane", "note": 'He said "hi"'}]
    assert to_csv(rows, ["name", "note"]) == 'name,note\nJane,"He said ""hi"""\n'


def test_a_double_quote_alone_is_enough_to_quote():
    rows = [{"size": '12"', "colour": "red"}]
    assert to_csv(rows, ["size", "colour"]) == 'size,colour\n"12""",red\n'


def test_a_field_with_a_newline_is_quoted():
    rows = [{"name": "Jane", "address": "1 High St\nLeeds"}]
    assert to_csv(rows, ["name", "address"]) == 'name,address\nJane,"1 High St\nLeeds"\n'


def test_none_gives_an_empty_field():
    rows = [{"name": "Jane", "city": None}]
    assert to_csv(rows, ["name", "city"]) == "name,city\nJane,\n"


def test_a_missing_key_gives_an_empty_field():
    rows = [{"a": 1, "c": 3}]
    assert to_csv(rows, ["a", "b", "c"]) == "a,b,c\n1,,3\n"


def test_zero_and_false_are_written_as_str_writes_them():
    rows = [{"qty": 0, "paid": False, "price": 2.5}]
    assert to_csv(rows, ["qty", "paid", "price"]) == "qty,paid,price\n0,False,2.5\n"


def test_other_fields_are_not_quoted():
    rows = [{"city": "New York", "owner": "O'Brien", "share": "50%"}]
    assert to_csv(rows, ["city", "owner", "share"]) == "city,owner,share\nNew York,O'Brien,50%\n"


def test_lines_end_with_a_newline_and_no_carriage_return():
    text = to_csv([{"a": "x,y"}, {"a": "z"}], ["a"])
    assert text == 'a\n"x,y"\nz\n'
    assert "\r" not in text


def test_the_header_comes_first_even_without_rows():
    assert to_csv([], ["name", "city"]) == "name,city\n"


def test_a_whole_report():
    rows = [
        {"name": "Smith, Jane", "city": "Leeds", "note": None},
        {"name": "Amir", "note": 'says "ok"\nthen leaves'},
    ]
    assert to_csv(rows, ["name", "city", "note"]) == (
        "name,city,note\n"
        '"Smith, Jane",Leeds,\n'
        'Amir,,"says ""ok""\nthen leaves"\n'
    )
