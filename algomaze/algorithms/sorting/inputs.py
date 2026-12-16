"""Reproducible sorting input distributions."""

from __future__ import annotations

import random

DISTRIBUTION_LABELS: dict[str, str] = {
    "random": "Random",
    "sorted": "Already sorted",
    "reverse": "Reverse sorted",
    "nearly_sorted": "Nearly sorted",
    "duplicates": "Duplicate-heavy",
}


def generate_values(
    size: int,
    distribution: str = "random",
    seed: int | None = None,
    *,
    low: int = 1,
    high: int = 100,
) -> list[int]:
    """Create an array for a named distribution.

    Args:
        size: Number of elements (>= 0).
        distribution: One of :data:`DISTRIBUTION_LABELS`.
        seed: Seed for reproducibility.
        low: Minimum generated value (inclusive).
        high: Maximum generated value (inclusive).

    Raises:
        ValueError: For negative sizes, bad ranges, or unknown distributions.
    """
    if size < 0:
        raise ValueError("Array size cannot be negative")
    if high < low:
        raise ValueError("high must be >= low")
    if distribution not in DISTRIBUTION_LABELS:
        raise ValueError(f"Unknown distribution: {distribution!r}")

    rng = random.Random(seed)
    if distribution == "random":
        return [rng.randint(low, high) for _ in range(size)]
    if distribution == "sorted":
        return sorted(rng.randint(low, high) for _ in range(size))
    if distribution == "reverse":
        return sorted(
            (rng.randint(low, high) for _ in range(size)), reverse=True
        )
    if distribution == "nearly_sorted":
        values = sorted(rng.randint(low, high) for _ in range(size))
        swaps = max(1, size // 20)
        for _ in range(swaps):
            if size < 2:
                break
            index = rng.randrange(size - 1)
            values[index], values[index + 1] = (
                values[index + 1],
                values[index],
            )
        return values
    # Duplicate-heavy: only a handful of distinct values.
    distinct = max(2, min(6, size))
    return [rng.randint(1, distinct) for _ in range(size)]
