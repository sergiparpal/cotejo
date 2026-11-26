import pytest

from stockroom.warehouse import InsufficientStock, Warehouse


def stocked(**units: int) -> Warehouse:
    warehouse = Warehouse()
    for sku, qty in units.items():
        warehouse.add_stock(sku, qty)
    return warehouse


def test_a_second_reservation_beyond_what_is_available_fails():
    warehouse = stocked(lamp=5)
    warehouse.reserve("lamp", 3)
    with pytest.raises(InsufficientStock):
        warehouse.reserve("lamp", 3)


def test_a_failed_reservation_changes_nothing():
    warehouse = stocked(lamp=5)
    warehouse.reserve("lamp", 3)
    with pytest.raises(InsufficientStock):
        warehouse.reserve("lamp", 3)
    assert warehouse.available("lamp") == 2


def test_a_reservation_may_take_exactly_what_is_left():
    warehouse = stocked(lamp=5)
    warehouse.reserve("lamp", 3)
    warehouse.reserve("lamp", 2)
    assert warehouse.available("lamp") == 0
    with pytest.raises(InsufficientStock):
        warehouse.reserve("lamp", 1)


def test_reservations_of_other_skus_do_not_count():
    warehouse = stocked(lamp=5, desk=2)
    warehouse.reserve("desk", 2)
    warehouse.reserve("lamp", 5)
    assert warehouse.available("lamp") == 0
    assert warehouse.available("desk") == 0


def test_an_unknown_sku_has_nothing_to_reserve():
    with pytest.raises(InsufficientStock):
        Warehouse().reserve("lamp", 1)


def test_new_stock_adds_to_what_is_available():
    warehouse = stocked(lamp=5)
    warehouse.reserve("lamp", 4)
    warehouse.add_stock("lamp", 3)
    assert warehouse.available("lamp") == 4
    warehouse.reserve("lamp", 4)
    assert warehouse.available("lamp") == 0


def test_the_reserved_quantity_must_be_positive():
    warehouse = stocked(lamp=5)
    for qty in (0, -1):
        with pytest.raises(ValueError):
            warehouse.reserve("lamp", qty)
    assert warehouse.available("lamp") == 5


def test_releasing_makes_the_units_available_again():
    warehouse = stocked(lamp=5)
    reservation = warehouse.reserve("lamp", 5)
    warehouse.release(reservation)
    assert warehouse.available("lamp") == 5
    warehouse.reserve("lamp", 5)
    assert warehouse.available("lamp") == 0


def test_releasing_an_unknown_reservation_raises_key_error():
    with pytest.raises(KeyError):
        Warehouse().release(1)
    warehouse = stocked(lamp=5)
    warehouse.reserve("lamp", 1)
    with pytest.raises(KeyError):
        warehouse.release(999)
    assert warehouse.available("lamp") == 4


def test_releasing_twice_raises_key_error():
    warehouse = stocked(lamp=5)
    reservation = warehouse.reserve("lamp", 2)
    warehouse.release(reservation)
    with pytest.raises(KeyError):
        warehouse.release(reservation)
    assert warehouse.available("lamp") == 5


def test_each_reservation_is_released_on_its_own():
    warehouse = stocked(lamp=5)
    first = warehouse.reserve("lamp", 1)
    second = warehouse.reserve("lamp", 2)
    assert first != second
    warehouse.release(first)
    assert warehouse.available("lamp") == 3
    warehouse.release(second)
    assert warehouse.available("lamp") == 5
