"""Grades of the students of a course."""


def weighted_average(scores: list[float | None], weights: list[float]) -> float | None:
    """Return the average of the scores, each one counted with its weight."""
    total = 0.0
    weight_sum = 0.0
    for score, weight in zip(scores, weights):
        total += (score or 0) * weight
        weight_sum += weight
    return total / weight_sum


def letter_grade(average: float) -> str:
    """Return the letter for an average out of 100."""
    for threshold, letter in ((90, "A"), (80, "B"), (70, "C"), (60, "D")):
        if average >= threshold:
            return letter
    return "F"
