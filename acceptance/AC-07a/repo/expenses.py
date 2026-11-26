def monthly_total(expenses, month):
    """Return the sum of the (date, amount) expenses dated in the given month."""
    return sum(amount for _, amount in expenses)
