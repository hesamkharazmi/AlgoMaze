"""Event records shared by algorithms, visualisation, and tests.

Algorithms never import Pygame.  Instead they optionally report immutable
events through an observer callback.  The UI records those events and replays
them forwards or backwards; the benchmark runner disables recording so its
timings are not distorted by tracing overhead.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

Position = tuple[int, int]


class EventKind(str, Enum):
    """Kinds of events emitted by graph-search algorithms."""

    DISCOVER = "discover"
    UPDATE = "update"
    VISIT = "visit"
    PATH = "path"
    NO_PATH = "no_path"
    DONE = "done"


@dataclass(frozen=True, slots=True)
class SearchEvent:
    """One observable step of a pathfinding run.

    Attributes:
        kind: What happened.
        position: The cell involved, when applicable.
        distance: Best known path cost from the start (g-score).
        priority: Priority used by the frontier (f-score for A*).
        frontier_size: Number of unique cells waiting in the frontier.
    """

    kind: EventKind
    position: Position | None = None
    distance: float | None = None
    priority: float | None = None
    frontier_size: int = 0


class GenerationEventKind(str, Enum):
    """Kinds of events emitted while a maze is being generated."""

    VISIT = "visit"
    CARVE = "carve"
    BLOCK = "block"


@dataclass(frozen=True, slots=True)
class GenerationEvent:
    """A single generation step.

    ``position`` is the cell being visited/carved/blocked.  ``other`` is the
    second endpoint for ``CARVE`` events.
    """

    kind: GenerationEventKind
    position: Position
    other: Position | None = None


class SortEventKind(str, Enum):
    """Kinds of events emitted by sorting algorithms."""

    COMPARE = "compare"
    SWAP = "swap"
    WRITE = "write"
    MARK_SORTED = "mark_sorted"
    MARK_PIVOT = "mark_pivot"
    RANGE = "range"
    MERGE_START = "merge_start"
    DONE = "done"


@dataclass(frozen=True, slots=True)
class SortEvent:
    """One observable step of a sorting run.

    ``indices`` identifies the array positions involved.  ``value`` is used by
    write events.  ``label`` carries a human-readable description for the
    activity panel (for example ``"merge 3:7"``).
    """

    kind: SortEventKind
    indices: tuple[int, ...] = field(default_factory=tuple)
    value: int | None = None
    label: str = ""
