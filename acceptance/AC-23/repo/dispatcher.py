import orders


def dispatch(kind, *args):
    handler = getattr(orders, f"create_{kind}")
    return handler(*args)
