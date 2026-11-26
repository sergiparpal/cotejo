from orders import create_order


def place_order(request):
    return create_order(request["customer"], request["items"])
