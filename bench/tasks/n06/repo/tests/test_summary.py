from reporting.summary import column_total, group_totals


def test_column_total_skips_empty_values():
    assert column_total([{"qty": 3}, {"qty": None}, {}, {"qty": 4}], "qty") == 7


def test_group_totals():
    rows = [{"city": "Leeds", "qty": 2}, {"city": "York", "qty": 1}, {"city": "Leeds", "qty": 5}]
    assert group_totals(rows, "city", "qty") == {"Leeds": 7, "York": 1}
