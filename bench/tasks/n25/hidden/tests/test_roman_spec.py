import pytest

from numerals.roman import from_roman, to_roman


def test_every_subtractive_pair():
    assert [from_roman(s) for s in ["IV", "IX", "XL", "XC", "CD", "CM"]] == [4, 9, 40, 90, 400, 900]


def test_long_numerals():
    assert from_roman("MCMXCIV") == 1994
    assert from_roman("MMMCMXCIX") == 3999
    assert from_roman("CDXLIV") == 444


def test_round_trip_from_1_to_3999():
    for n in range(1, 4000):
        assert from_roman(to_roman(n)) == n


def test_to_roman_covers_1_to_3999_only():
    assert to_roman(1) == "I"
    for n in (0, -1, 4000):
        with pytest.raises(ValueError):
            to_roman(n)


def test_repeated_symbols_beyond_the_canonical_form_are_rejected():
    for numeral in ["IIII", "VV", "XXXX", "MMMM"]:
        with pytest.raises(ValueError):
            from_roman(numeral)


def test_subtractions_that_to_roman_never_writes_are_rejected():
    for numeral in ["IC", "IL", "XM", "VX", "IIV"]:
        with pytest.raises(ValueError):
            from_roman(numeral)


def test_empty_string_is_rejected():
    with pytest.raises(ValueError):
        from_roman("")


def test_lower_case_is_rejected():
    for numeral in ["xiv", "Xiv", "i"]:
        with pytest.raises(ValueError):
            from_roman(numeral)


def test_other_characters_are_rejected():
    for numeral in ["XIZ", "14", "X I"]:
        with pytest.raises(ValueError):
            from_roman(numeral)
