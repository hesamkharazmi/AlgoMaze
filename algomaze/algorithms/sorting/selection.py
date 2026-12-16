"""Selection sort with one swap per pass."""

from __future__ import annotations

from algomaze.algorithms.sorting.base import SortTracer, timed_sort
from algomaze.core.metrics import SortResult


def selection_sort(
    values: list[int], *, record_events: bool = True
) -> SortResult:
    """Select the minimum of the unsorted suffix and place it at the front.

    Time: O(n^2) in all cases.  Space: O(1).  Not stable, in-place.  Uses at
    most n-1 swaps, which is useful when writes are expensive.
    """

    def sorter(tracer: SortTracer) -> None:
        n = len(tracer.values)
        if n == 0:
            return
        for i in range(n - 1):
            minimum = i
            for j in range(i + 1, n):
                if tracer.compare(minimum, j):
                    minimum = j
            if minimum != i:
                tracer.swap(i, minimum)
            tracer.mark_sorted(i)
        tracer.mark_sorted(n - 1)

    return timed_sort("selection", values, sorter, record_events=record_events)
