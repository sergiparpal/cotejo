from orders import create_order


def import_row(row):
    return create_order(row["customer"], row["items"])
