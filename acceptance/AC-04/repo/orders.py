def create_order(customer, items):
    """Create an order for a customer."""
    return {"customer": customer, "items": list(items)}
