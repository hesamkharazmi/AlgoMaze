"""Admissible heuristics for four-directional grid movement."""

from __future__ import annotations

import math
from collections.abc import Callable

Position = tuple[int, int]
HeuristicFn = Callable[[Position, Position], float]

HEURISTIC_LABELS: dict[str, str] = {
    "manhattan": "Manhattan",
    "euclidean": "Euclidean",
    "chebyshev": "Chebyshev",
    "zero": "Zero (Dijkstra)",
}


def manhattan(a: Position, b: Position) -> float:
    """Sum of absolute row and column differences."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def euclidean(a: Position, b: Position) -> float:
    """Straight-line distance between cell centres."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def chebyshev(a: Position, b: Position) -> float:
    """Maximum axis-aligned distance (the 8-direction grid metric)."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def zero(a: Position, b: Position) -> float:
    """The trivial heuristic; A* reduces to Dijkstra's algorithm."""
    return 0.0


HEURISTICS: dict[str, HeuristicFn] = {
    "manhattan": manhattan,
    "euclidean": euclidean,
    "chebyshev": chebyshev,
    "zero": zero,
}


def get_heuristic(name: str) -> HeuristicFn:
    try:
        return HEURISTICS[name]
    except KeyError as exc:
        raise ValueError(f"Unknown heuristic: {name!r}") from exc
