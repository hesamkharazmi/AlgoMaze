"""Tests for small utilities used across the application."""

from __future__ import annotations

import tracemalloc

from algomaze.utils.environment import environment_info
from algomaze.utils.formatting import (
    format_bytes,
    format_duration_ns,
    format_number,
    format_percent,
)
from algomaze.utils.rng import new_seed, parse_seed
from algomaze.utils.timing import measure_ns, measure_peak_memory


def test_duration_formatting() -> None:
    assert format_duration_ns(None) == "—"
    assert format_duration_ns(0) == "0 ns"
    assert format_duration_ns(999) == "999 ns"
    assert format_duration_ns(1_500) == "1.5 µs"
    assert format_duration_ns(2_000_000) == "2.00 ms"
    assert format_duration_ns(1_500_000_000) == "1.50 s"
    assert format_duration_ns(90_000_000_000) == "1.50 min"


def test_byte_formatting() -> None:
    assert format_bytes(None) == "—"
    assert format_bytes(512) == "512 B"
    assert format_bytes(1024) == "1.0 KiB"
    assert format_bytes(1536) == "1.5 KiB"
    assert format_bytes(1024**3) == "1.0 GiB"


def test_number_and_percent_formatting() -> None:
    assert format_number(None) == "—"
    assert format_number(1234) == "1,234"
    assert format_number(3.14159) == "3.14"
    assert format_percent(None) == "—"
    assert format_percent(0.256) == "25.6%"
    assert format_percent(1.0, 0) == "100%"


def test_seed_parsing() -> None:
    assert parse_seed("") is None
    assert parse_seed("   ") is None
    assert parse_seed("42") == 42
    assert parse_seed(" 42 ") == 42
    assert parse_seed("algomaze") == parse_seed("algomaze")
    assert isinstance(parse_seed("algomaze"), int)
    assert 1 <= new_seed() <= 999_999


def test_measure_ns_returns_result_and_positive_duration() -> None:
    result, elapsed = measure_ns(lambda: 6 * 7)
    assert result == 42
    assert elapsed > 0


def test_measure_peak_memory_reports_allocations() -> None:
    def allocate() -> int:
        values = [str(index) for index in range(5000)]
        return len(values)

    length, peak = measure_peak_memory(allocate)
    assert length == 5000
    assert peak > 0
    assert not tracemalloc.is_tracing()


def test_nested_memory_measurement_stays_non_negative() -> None:
    tracemalloc.start()
    try:
        _, peak = measure_peak_memory(lambda: [0] * 1000)
        assert peak >= 0
    finally:
        tracemalloc.stop()


def test_environment_info_has_expected_keys() -> None:
    info = environment_info()
    for key in (
        "timestamp_utc",
        "python_version",
        "python_implementation",
        "platform",
        "machine",
        "processor",
        "cpu_count",
        "total_memory_bytes",
        "git_commit",
    ):
        assert key in info
    assert info["python_version"]
    assert info["python_implementation"]
