"""Top-down merge sort with an auxiliary buffer."""

from __future__ import annotations

from algomaze.algorithms.sorting.base import SortTracer, timed_sort
from algomaze.core.metrics import SortResult


def _merge(tracer: SortTracer, low: int, mid: int, high: int) -> None:
    tracer.merge_start(low, mid, high)
    left = tracer.values[low : mid + 1]
    right = tracer.values[mid + 1 : high + 1]
    i = j = 0
    write_index = low

    while i < len(left) and j < len(right):
        # Values are read from the temporary copies, so the comparison is
        # attributed to the original positions for visualisation.
        if tracer.compare_external(
            low + i, mid + 1 + j, left[i], right[j]
        ):
            tracer.write(write_index, right[j])
            j += 1
        else:
            tracer.write(write_index, left[i])
            i += 1
        write_index += 1

    while i < len(left):
        tracer.write(write_index, left[i])
        i += 1
        write_index += 1
    while j < len(right):
        tracer.write(write_index, right[j])
        j += 1
        write_index += 1


def _merge_sort(tracer: SortTracer, low: int, high: int) -> None:
    if low >= high:
        return
    mid = (low + high) // 2
    tracer.mark_range(low, high, "split")
    _merge_sort(tracer, low, mid)
    _merge_sort(tracer, mid + 1, high)
    _merge(tracer, low, mid, high)


def merge_sort(
    values: list[int], *, record_events: bool = True
) -> SortResult:
    """Recursively split the array and merge sorted halves.

    Time: O(n log n) in all cases.  Space: O(n) auxiliary.  Stable, not
    in-place.
    """

    def sorter(tracer: SortTracer) -> None:
        n = len(tracer.values)
        if n == 0:
            return
        _merge_sort(tracer, 0, n - 1)
        for index in range(n):
            tracer.mark_sorted(index)

    return timed_sort("merge", values, sorter, record_events=record_events)
