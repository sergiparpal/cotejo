from expenses import monthly_total


def test_no_expenses():
    assert monthly_total([], "2026-11") == 0


def test_monthly_total_ignores_other_months():
    expenses = [("2026-11-02", 30), ("2026-10-31", 5), ("2026-11-20", 12)]
    assert monthly_total(expenses, "2026-11") == 42
