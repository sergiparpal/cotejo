from decimal import Decimal

import pytest

from parcels.shipping import shipping_cost


def cost(weight, zone="A"):
    return shipping_cost(Decimal(weight), zone)


def test_each_limit_belongs_to_its_bracket():
    assert cost("1") == Decimal("4.50")
    assert cost("5") == Decimal("7.90")
    assert cost("20") == Decimal("15.00")


def test_just_above_a_limit_is_the_next_bracket():
    assert cost("1.01") == Decimal("7.90")
    assert cost("5.01") == Decimal("15.00")


def test_a_started_kilogram_over_20_counts_in_full():
    assert cost("20.01") == Decimal("15.80")
    assert cost("20.5") == Decimal("15.80")
    assert cost("21") == Decimal("15.80")
    assert cost("21.2") == Decimal("16.60")


def test_whole_kilograms_over_20():
    assert cost("22") == Decimal("16.60")
    assert cost("30") == Decimal("23.00")


def test_zone_b_adds_20_percent_at_the_limits_and_above():
    assert cost("1", "B") == Decimal("5.40")
    assert cost("5", "B") == Decimal("9.48")
    assert cost("20.5", "B") == Decimal("18.96")


def test_prices_have_two_decimals():
    assert str(cost("5")) == "7.90"
    assert str(cost("20", "B")) == "18.00"


def test_zone_a_has_no_surcharge():
    assert cost("0.5", "A") == Decimal("4.50")
    assert cost("12", "A") == Decimal("15.00")


def test_other_zones_raise():
    for zone in ("C", ""):
        with pytest.raises(ValueError):
            cost("2", zone)


def test_weight_must_be_positive():
    for weight in ("0", "-1"):
        with pytest.raises(ValueError):
            cost(weight)
