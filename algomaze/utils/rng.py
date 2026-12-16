"""Seed parsing helpers."""

from __future__ import annotations

import random


def parse_seed(raw: str) -> int | None:
    """Parse a seed string.  An empty string means "random"."""
    text = raw.strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError:
        # Stable mapping so text seeds remain reproducible.
        return sum((index + 1) * ord(char) for index, char in enumerate(text))


def new_seed() -> int:
    """Return a fresh seed in the range used by the UI."""
    return random.randint(1, 999_999)
