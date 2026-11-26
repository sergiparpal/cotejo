from expenses import monthly_total


def test_no_expenses():
    assert monthly_total([], "2026-11") == 0
