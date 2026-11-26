from api import place_order


def test_place_order():
    order = place_order({"customer": "ada", "items": ["book"]})
    assert order["customer"] == "ada"
