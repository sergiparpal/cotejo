from decimal import Decimal

from mortgage.loans import is_affordable, loan_to_value, max_loan, to_decimal


def test_loan_to_value():
    assert loan_to_value(150000, 200000) == Decimal("75.0")


def test_max_loan_is_eighty_percent_of_the_value_by_default():
    assert max_loan(250000) == Decimal("200000.00")
    assert max_loan(250000, 90) == Decimal("225000.00")


def test_a_payment_within_the_accepted_share_of_income():
    assert is_affordable(Decimal("1000.00"), 3000)
    assert not is_affordable(Decimal("1100.00"), 3000)


def test_floats_are_read_as_written():
    assert to_decimal(0.1) == Decimal("0.1")
    assert to_decimal(Decimal("2.50")) == Decimal("2.50")
