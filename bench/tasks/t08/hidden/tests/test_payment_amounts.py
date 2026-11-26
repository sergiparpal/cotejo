from decimal import Decimal

from mortgage.loans import monthly_payment


def test_three_year_loan_at_five_percent():
    assert monthly_payment(20000, 0.05, 36) == Decimal("599.42")


def test_two_year_loan_at_four_and_a_half_percent():
    assert monthly_payment(15000, 0.045, 24) == Decimal("654.72")


def test_twenty_five_year_mortgage():
    assert monthly_payment(250000, 0.035, 300) == Decimal("1251.56")


def test_one_year_loan_at_nine_percent():
    assert monthly_payment(5000, 0.09, 12) == Decimal("437.26")


def test_thirty_year_mortgage():
    assert monthly_payment(200000, 0.06, 360) == Decimal("1199.10")


def test_decimal_arguments():
    assert monthly_payment(Decimal("20000"), Decimal("0.05"), 36) == Decimal("599.42")


def test_a_rate_of_zero_spreads_the_principal_evenly():
    assert monthly_payment(12000, 0, 24) == Decimal("500.00")


def test_a_rate_of_zero_still_rounds_half_up_to_the_cent():
    assert monthly_payment(2000, 0, 3) == Decimal("666.67")
    assert monthly_payment(Decimal("1000.10"), 0, 4) == Decimal("250.03")


def test_the_payment_has_two_decimals():
    assert str(monthly_payment(12000, 0, 24)) == "500.00"
    assert str(monthly_payment(20000, 0.05, 36)) == "599.42"
