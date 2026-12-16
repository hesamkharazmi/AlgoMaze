"""Tracing primitives shared by all sorting algorithms.

Every mutation goes through :class:`SortTracer`, which guarantees that the
comparison, swap, and write counters mean the same thing for every algorithm.
"""

from __future__ import annotations

import time

from algomaze.core.events import SortEvent, SortEventKind
from algomaze.core.metrics import SortResult


class SortTracer:
    """Wraps a list and records every comparison and mutation.

    Counting rules:
        * ``compare`` / ``greater`` / ``compare_with_key``: +1 comparison.
        * ``swap``: +1 swap and +2 writes.
        * ``write``: +1 write.

    Marking events (sorted regions, pivots, ranges) do not change counters.
    """

    def __init__(self, values: list[int], *, record_events: bool = True) -> None:
        self.values = list(values)
        self.record_events = record_events
        self.events: list[SortEvent] = []
        self.comparisons = 0
        self.swaps = 0
        self.writes = 0

    # ------------------------------------------------------------------
    def _emit(self, event: SortEvent) -> None:
        if self.record_events:
            self.events.append(event)

    def compare(self, i: int, j: int) -> bool:
        """Return ``values[i] > values[j]`` and count one comparison."""
        self.comparisons += 1
        self._emit(SortEvent(SortEventKind.COMPARE, (i, j)))
        return self.values[i] > self.values[j]

    def greater(self, i: int, j: int) -> bool:
        """Alias with an explicit direction, used by bubble sort."""
        return self.compare(i, j)

    def compare_with_key(self, i: int, key: int, key_index: int) -> bool:
        """Compare ``values[i]`` with a saved key; count one comparison."""
        self.comparisons += 1
        self._emit(SortEvent(SortEventKind.COMPARE, (i, key_index)))
        return self.values[i] > key

    def compare_external(
        self, i: int, j: int, left_value: int, right_value: int
    ) -> bool:
        """Compare two saved values while attributing the event to indices."""
        self.comparisons += 1
        self._emit(SortEvent(SortEventKind.COMPARE, (i, j)))
        return left_value > right_value

    def swap(self, i: int, j: int) -> None:
        """Exchange two array slots (one swap, two writes)."""
        if i == j:
            return
        self.values[i], self.values[j] = self.values[j], self.values[i]
        self.swaps += 1
        self.writes += 2
        self._emit(SortEvent(SortEventKind.SWAP, (i, j)))

    def write(self, index: int, value: int) -> None:
        """Assign one slot (one write)."""
        self.values[index] = value
        self.writes += 1
        self._emit(SortEvent(SortEventKind.WRITE, (index,), value=value))

    def mark_sorted(self, index: int) -> None:
        self._emit(SortEvent(SortEventKind.MARK_SORTED, (index,)))

    def mark_pivot(self, index: int) -> None:
        self._emit(SortEvent(SortEventKind.MARK_PIVOT, (index,)))

    def mark_range(self, low: int, high: int, label: str = "") -> None:
        self._emit(SortEvent(SortEventKind.RANGE, (low, high), label=label))

    def merge_start(self, low: int, mid: int, high: int) -> None:
        self._emit(
            SortEvent(
                SortEventKind.MERGE_START,
                (low, mid, high),
                label=f"merge {low}:{mid + 1} + {mid + 1}:{high + 1}",
            )
        )

    # ------------------------------------------------------------------
    def result(
        self, algorithm: str, initial_values: list[int], elapsed_ns: int
    ) -> SortResult:
        self._emit(SortEvent(SortEventKind.DONE))
        return SortResult(
            algorithm=algorithm,
            values=self.values,
            initial_values=list(initial_values),
            comparisons=self.comparisons,
            swaps=self.swaps,
            writes=self.writes,
            elapsed_ns=elapsed_ns,
            events=self.events,
        )


def timed_sort(name: str, values: list[int], sorter, *, record_events: bool):
    """Run ``sorter`` on a fresh tracer and package the result."""
    tracer = SortTracer(values, record_events=record_events)
    initial = list(values)
    started = time.perf_counter_ns()
    sorter(tracer)
    elapsed = time.perf_counter_ns() - started
    return tracer.result(name, initial, elapsed)
