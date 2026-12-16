"""Timing and traced-memory measurement helpers."""

from __future__ import annotations

import time
import tracemalloc
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def measure_ns(func: Callable[[], T]) -> tuple[T, int]:
    """Run ``func`` once and return ``(result, elapsed_nanoseconds)``."""
    started = time.perf_counter_ns()
    result = func()
    return result, time.perf_counter_ns() - started


def measure_peak_memory(func: Callable[[], T]) -> tuple[T, int]:
    """Run ``func`` under ``tracemalloc`` and return peak traced bytes.

    Traced memory is the peak Python allocation made while the function runs.
    It excludes interpreter startup, the GUI, and memory owned by C libraries.
    Always run this separately from timing measurements.
    """
    if tracemalloc.is_tracing():
        # Nested measurement would attribute the caller's allocations too.
        previous = tracemalloc.get_traced_memory()[1]
        result = func()
        return result, max(0, tracemalloc.get_traced_memory()[1] - previous)
    tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        result = func()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result, peak
