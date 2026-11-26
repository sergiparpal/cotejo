"""Star ratings of the products, as the product pages show them."""

from collections import Counter

STARS = range(1, 6)


def check_stars(stars: int) -> int:
    """Return a rating if it is a whole number of stars from 1 to 5, and raise ValueError otherwise."""
    if stars not in STARS:
        raise ValueError(f"a rating is 1 to 5 stars, not {stars}")
    return stars


def average_rating(stars: list[int]) -> float:
    """The average rating of a product, with one decimal, as the product page shows it."""
    average = sum(stars) / len(stars)
    return int(average * 10) / 10


def histogram(stars: list[int]) -> dict[int, int]:
    """How many ratings of each number of stars a product has, from 5 stars down to 1."""
    counts = Counter(stars)
    return {value: counts[value] for value in reversed(STARS)}


def count_label(count: int) -> str:
    """The number of reviews, as the product page shows it next to the average."""
    if count == 0:
        return "No reviews yet"
    return "1 review" if count == 1 else f"{count} reviews"
