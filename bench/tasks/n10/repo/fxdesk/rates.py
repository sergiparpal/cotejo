"""Exchange rates and currency conversion.

Rates are quoted as units of each currency per 1 EUR.
"""

from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")

RATES = {"EUR": Decimal("1"), "USD": Decimal("1.10"), "GBP": Decimal("0.85"), "JPY": Decimal("160")}


def parse_rates(text: str) -> dict[str, Decimal]:
    """Read the daily rates feed: one "CODE rate" pair per line, such as "USD 1.0842"."""
    rates = {}
    for line in text.splitlines():
        if line.strip():
            code, rate = line.split()
            rates[code] = Decimal(rate)
    return rates


def convert(amount: Decimal, from_ccy: str, to_ccy: str) -> Decimal:
    """Convert an amount from one currency to another, rounded to the cent."""
    euros = amount * RATES[from_ccy]
    return (euros * RATES[to_ccy]).quantize(CENT, rounding=ROUND_HALF_UP)
