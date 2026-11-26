from decimal import Decimal

import pytest

from parcels.shipping import shipping_cost


def test_light_parcel():
    assert shipping_cost(Decimal("0.4"), "A") == Decimal("4.50")


def test_medium_parcel():
    assert shipping_cost(Decimal("3.2"), "A") == Decimal("7.90")


def test_heavy_parcel_pays_per_kilogram_over_20():
    assert shipping_cost(Decimal("25"), "A") == Decimal("19.00")


def test_zone_b_adds_20_percent():
    assert shipping_cost(Decimal("3.2"), "B") == Decimal("9.48")


def test_unknown_zone_raises():
    with pytest.raises(ValueError):
        shipping_cost(Decimal("2"), "Z")


def test_exactly_five_kilograms():
    assert shipping_cost(Decimal("5"), "A") == Decimal("7.90")
