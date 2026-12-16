"""Insertion sort with shifting writes."""

from __future__ import annotations

from algomaze.algorithms.sorting.base import SortTracer, timed_sort
from algomaze.core.metrics import SortResult


def insertion_sort(
    values: list[int], *, record_events: bool = True
) -> SortResult:
    """Insert each element into the already-sorted prefix.

    Time: O(n^2) average/worst, O(n) best.  Space: O(1).  Stable and
    in-place.  Very fast for small or nearly sorted arrays.
    """

    def sorter(tracer: SortTracer) -> None:
        n = len(tracer.values)
        if n == 0:
            return
        tracer.mark_sorted(0)
        for i in range(1, n):
            key = tracer.values[i]
            j = i - 1
            while j >= 0 and tracer.compare_with_key(j, key, i):
                tracer.write(j + 1, tracer.values[j])
                j -= 1
            tracer.write(j + 1, key)
            tracer.mark_sorted(i)

    return timed_sort("insertion", values, sorter, record_events=record_events)
