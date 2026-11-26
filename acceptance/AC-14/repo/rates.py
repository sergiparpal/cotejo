import os


def fetch_rate(currency):
    """Return the exchange rate for currency, as the rate service reports it."""
    if os.environ.get("RATE_SERVICE_STATE") == "down":
        raise ConnectionError("the rate service is not answering")
    return {"USD": 1.1}[currency]
