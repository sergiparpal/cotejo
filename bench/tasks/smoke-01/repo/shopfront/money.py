"""Formatting of amounts of money for the shop's pages."""


def format_price(cents: int) -> str:
    """Format an amount in cents as dollars, such as "$12.5"."""
    dollars = cents / 100
    if dollars == int(dollars):
        return f"${int(dollars)}"
    return f"${dollars:g}"


def format_total(prices: list[int]) -> str:
    """Format the sum of several prices in cents."""
    return format_price(sum(prices))
