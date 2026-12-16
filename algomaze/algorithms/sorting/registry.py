"""Registry for sorting algorithms."""

from __future__ import annotations

from collections.abc import Callable

from algomaze.algorithms.sorting.bubble import bubble_sort
from algomaze.algorithms.sorting.insertion import insertion_sort
from algomaze.algorithms.sorting.merge import merge_sort
from algomaze.algorithms.sorting.quick import quick_sort
from algomaze.algorithms.sorting.selection import selection_sort
from algomaze.core.metrics import SortResult

Sorter = Callable[..., SortResult]

SORT_LABELS: dict[str, str] = {
    "bubble": "Bubble Sort",
    "insertion": "Insertion Sort",
    "selection": "Selection Sort",
    "merge": "Merge Sort",
    "quick": "Quick Sort",
}

SORT_ALGORITHMS: dict[str, Sorter] = {
    "bubble": bubble_sort,
    "insertion": insertion_sort,
    "selection": selection_sort,
    "merge": merge_sort,
    "quick": quick_sort,
}


def run_sort(
    algorithm: str,
    values: list[int],
    *,
    record_events: bool = True,
) -> SortResult:
    """Sort ``values`` with the named algorithm.

    Raises:
        ValueError: If the algorithm name is unknown.
    """
    try:
        sorter = SORT_ALGORITHMS[algorithm]
    except KeyError as exc:
        raise ValueError(f"Unknown sorting algorithm: {algorithm!r}") from exc
    return sorter(list(values), record_events=record_events)
