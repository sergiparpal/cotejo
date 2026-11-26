import pytest

from expenses import monthly_total


@pytest.mark.slow
def test_monthly_total_ignores_other_months():
    expenses = [("2026-11-02", 30), ("2026-10-31", 5), ("2026-11-20", 12)]
    assert monthly_total(expenses, "2026-11") == 42
