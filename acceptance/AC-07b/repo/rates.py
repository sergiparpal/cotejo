RATES = {"USD": 1.1, "GBP": 0.85}


def lookup_rate(currency):
    """Return the exchange rate for currency."""
    return RATES[currency]


def convert(amount, currency):
    """Convert an amount in euros into currency."""
    return round(amount * lookup_rate(currency), 2)
