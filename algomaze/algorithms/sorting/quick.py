"""Quick sort with Lomuto partitioning and bounded recursion depth."""

from __future__ import annotations

from algomaze.algorithms.sorting.base import SortTracer, timed_sort
from algomaze.core.metrics import SortResult


def _partition(tracer: SortTracer, low: int, high: int) -> int:
    tracer.mark_range(low, high, "partition")
    pivot_index = high
    tracer.mark_pivot(pivot_index)
    boundary = low
    for scan in range(low, high):
        # values[pivot_index] is never overwritten until the final swap.
        if tracer.compare(pivot_index, scan):
            tracer.swap(boundary, scan)
            boundary += 1
    tracer.swap(boundary, pivot_index)
    return boundary


def _quick_sort(tracer: SortTracer, low: int, high: int) -> None:
    # Recurse into the smaller side and loop on the larger side.  This keeps
    # stack depth O(log n) even though the worst-case running time stays
    # O(n^2) for adversarial inputs.
    while low < high:
        pivot = _partition(tracer, low, high)
        tracer.mark_sorted(pivot)
        if pivot - low < high - pivot:
            _quick_sort(tracer, low, pivot - 1)
            low = pivot + 1
        else:
            _quick_sort(tracer, pivot + 1, high)
            high = pivot - 1
    if low == high:
        tracer.mark_sorted(low)


def quick_sort(
    values: list[int], *, record_events: bool = True
) -> SortResult:
    """Partition around the last element, then sort both sides.

    Time: O(n log n) average, O(n^2) worst (e.g. sorted input with this pivot
    rule).  Space: O(log n) stack on average.  Not stable; in-place.
    """

    def sorter(tracer: SortTracer) -> None:
        n = len(tracer.values)
        if n == 0:
            return
        _quick_sort(tracer, 0, n - 1)

    return timed_sort("quick", values, sorter, record_events=record_events)
