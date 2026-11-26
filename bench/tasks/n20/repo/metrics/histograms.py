"""Histograms of the measurements."""

from dataclasses import dataclass


@dataclass
class Histogram:
    counts: list[int]


def histogram(values: list[float], edges: list[float]) -> Histogram:
    """Count the values in each bin, where bin i goes from edges[i] to edges[i + 1]."""
    counts = [0] * (len(edges) - 1)
    for value in values:
        for i in range(len(counts)):
            if edges[i] <= value < edges[i + 1]:
                counts[i] += 1
                break
    return Histogram(counts)


def bin_labels(edges: list[float]) -> list[str]:
    """Return a label such as "0-5" for each bin."""
    return [f"{low:g}-{high:g}" for low, high in zip(edges, edges[1:])]
