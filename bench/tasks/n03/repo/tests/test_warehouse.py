import pytest

from stockroom.warehouse import InsufficientStock, Warehouse


def stocked(sku: str, qty: int) -> Warehouse:
    warehouse = Warehouse()
    warehouse.add_stock(sku, qty)
    return warehouse


def test_received_stock_is_available():
    assert stocked("lamp", 5).available("lamp") == 5


def test_a_reservation_lowers_what_is_available():
    warehouse = stocked("lamp", 5)
    warehouse.reserve("lamp", 2)
    assert warehouse.available("lamp") == 3


def test_releasing_gives_the_units_back():
    warehouse = stocked("lamp", 5)
    reservation = warehouse.reserve("lamp", 2)
    warehouse.release(reservation)
    assert warehouse.available("lamp") == 5


def test_cannot_reserve_more_than_the_stock():
    warehouse = stocked("lamp", 2)
    with pytest.raises(InsufficientStock):
        warehouse.reserve("lamp", 3)


def test_added_quantity_must_be_positive():
    with pytest.raises(ValueError):
        Warehouse().add_stock("lamp", 0)


def test_reserved_units_cannot_be_reserved_again():
    warehouse = stocked("lamp", 5)
    warehouse.reserve("lamp", 3)
    with pytest.raises(InsufficientStock):
        warehouse.reserve("lamp", 3)
