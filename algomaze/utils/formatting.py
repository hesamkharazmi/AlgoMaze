"""Human-readable formatting for metrics."""

from __future__ import annotations


def format_duration_ns(nanoseconds: int | float | None) -> str:
    """Format a duration given in nanoseconds."""
    if nanoseconds is None:
        return "—"
    value = float(nanoseconds)
    if value < 1_000:
        return f"{value:.0f} ns"
    if value < 1_000_000:
        return f"{value / 1_000:.1f} µs"
    if value < 1_000_000_000:
        return f"{value / 1_000_000:.2f} ms"
    if value < 60_000_000_000:
        return f"{value / 1_000_000_000:.2f} s"
    return f"{value / 60_000_000_000:.2f} min"


def format_bytes(size: int | float | None) -> str:
    """Format a byte count using binary units."""
    if size is None:
        return "—"
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if value < 1024 or unit == "GiB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{value:.0f} B"
        value /= 1024
    return f"{value:.1f} GiB"


def format_number(value: int | float | None) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:,.2f}"
    return f"{value:,}"


def format_percent(value: float | None, digits: int = 1) -> str:
    if value is None:
        return "—"
    return f"{value * 100:.{digits}f}%"
