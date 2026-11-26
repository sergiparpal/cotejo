"""Loan calculations of the mortgage simulator."""

from decimal import ROUND_DOWN, Decimal

CENT = Decimal("0.01")

Number = int | float | Decimal


def to_decimal(value: Number) -> Decimal:
    """Convert an amount or a rate to Decimal, reading floats as written: 0.1 is 0.1."""
    return value if isinstance(value, Decimal) else Decimal(str(value))


def monthly_payment(principal: Number, annual_rate: Number, months: int) -> Decimal:
    """The fixed monthly payment that repays principal over months at an annual rate such as 0.05."""
    amount, rate = to_decimal(principal), to_decimal(annual_rate)
    if rate == 0:
        payment = amount / months
    else:
        payment = amount * rate / (1 - (1 + rate) ** -months)
    return payment.quantize(CENT, rounding=ROUND_DOWN)


def loan_to_value(loan: Number, property_value: Number) -> Decimal:
    """The loan as a percentage of the property's value, with one decimal."""
    return (to_decimal(loan) / to_decimal(property_value) * 100).quantize(Decimal("0.1"))


def max_loan(property_value: Number, max_ltv: Number = 80) -> Decimal:
    """The largest loan the bank grants on a property: max_ltv percent of its value, in whole cents."""
    return (to_decimal(property_value) * to_decimal(max_ltv) / 100).quantize(CENT, rounding=ROUND_DOWN)


def is_affordable(payment: Decimal, monthly_income: Number, max_share: Number = 35) -> bool:
    """Whether a monthly payment stays within the share of income, in percent, that the bank accepts."""
    return payment <= to_decimal(monthly_income) * to_decimal(max_share) / 100
