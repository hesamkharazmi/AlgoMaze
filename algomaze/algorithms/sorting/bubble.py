"""Bubble sort with an early-exit optimisation."""

from __future__ import annotations

from algomaze.algorithms.sorting.base import SortTracer, timed_sort
from algomaze.core.metrics import SortResult


def bubble_sort(
    values: list[int], *, record_events: bool = True
) -> SortResult:
    """Repeatedly swap adjacent out-of-order elements.

    Time: O(n^2) average/worst, O(n) best (already sorted).  Space: O(1).
    Stable and in-place.
    """

    def sorter(tracer: SortTracer) -> None:
        n = len(tracer.values)
        if n == 0:
            return
        for end in range(n - 1, 0, -1):
            swapped = False
            for i in range(end):
                if tracer.compare(i, i + 1):
                    tracer.swap(i, i + 1)
                    swapped = True
            tracer.mark_sorted(end)
            if not swapped:
                for index in range(end):
                    tracer.mark_sorted(index)
                return
        tracer.mark_sorted(0)

    return timed_sort("bubble", values, sorter, record_events=record_events)
