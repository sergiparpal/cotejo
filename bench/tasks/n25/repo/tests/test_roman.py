import pytest

from numerals.roman import from_roman, to_roman, volume_label


def test_to_roman():
    assert to_roman(1994) == "MCMXCIV"
    assert to_roman(3999) == "MMMCMXCIX"


def test_to_roman_rejects_numbers_out_of_range():
    with pytest.raises(ValueError):
        to_roman(0)
    with pytest.raises(ValueError):
        to_roman(4000)


def test_from_roman_reads_additive_numerals():
    assert from_roman("XVI") == 16
    assert from_roman("MDCLXVI") == 1666


def test_volume_label():
    assert volume_label(12) == "Vol. XII"


def test_from_roman_reads_subtractive_pairs():
    assert from_roman("XIV") == 14
