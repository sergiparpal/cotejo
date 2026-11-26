def order_total(lines):
    """Return the total price of a list of (unit_price, quantity) lines."""
    total = 0
    for unit_price, quantity in lines:
        total += unit_price * quantity
    return total
