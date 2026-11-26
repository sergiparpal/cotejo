"""Roman numerals, for the chapter and volume numbers of the catalogue."""

NUMERALS = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
    (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]
SYMBOLS = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def to_roman(n: int) -> str:
    """Write n, from 1 to 3999, in Roman numerals."""
    if not 1 <= n <= 3999:
        raise ValueError(f"{n} has no Roman numeral")
    parts = []
    for value, numeral in NUMERALS:
        count, n = divmod(n, value)
        parts.append(numeral * count)
    return "".join(parts)


def from_roman(s: str) -> int:
    """Read a Roman numeral such as "MCMXCIV"."""
    return sum(SYMBOLS[symbol] for symbol in s)


def volume_label(number: int) -> str:
    """The label on the spine of a volume, such as "Vol. XII"."""
    return f"Vol. {to_roman(number)}"
