"""Result containers and metric definitions for AlgoMaze.

The definitions below are the single source of truth used by the UI, the
benchmark runner, the documentation, and the tests.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from algomaze.core.events import GenerationEvent, SearchEvent, SortEvent

Position = tuple[int, int]


@dataclass(slots=True)
class SearchResult:
    """Outcome of one graph-search run.

    Metric definitions
    ------------------
    expanded:
        Number of nodes removed from the frontier and processed (finalised).
    discovered:
        Number of unique nodes that were ever inserted into the frontier.
    max_frontier:
        Largest number of nodes held by the frontier at any moment.
    path_length:
        Number of moves (edges) in the returned path.  ``0`` when start equals
        destination.  This is *not* the weighted cost.
    path_cost:
        Sum of the weights of the cells entered, excluding the start cell.
        For unweighted mazes every cell has weight 1, so path_cost ==
        path_length.
    elapsed_ns:
        Wall-clock duration of the search loop, measured with
        ``time.perf_counter_ns``.  Event recording and rendering are excluded
        from this number when ``record_events=False``.
    """

    algorithm: str
    found: bool
    path: list[Position] = field(default_factory=list)
    path_length: int = 0
    path_cost: int | None = None
    expanded: int = 0
    discovered: int = 0
    max_frontier: int = 0
    elapsed_ns: int = 0
    events: list[SearchEvent] = field(default_factory=list)
    heuristic: str | None = None

    def as_dict(self) -> dict[str, object]:
        """Return a JSON-friendly summary (events omitted)."""
        return {
            "algorithm": self.algorithm,
            "heuristic": self.heuristic,
            "found": self.found,
            "path_length": self.path_length,
            "path_cost": self.path_cost,
            "expanded": self.expanded,
            "discovered": self.discovered,
            "max_frontier": self.max_frontier,
            "elapsed_ns": self.elapsed_ns,
        }


@dataclass(slots=True)
class GenerationResult:
    """Generated maze plus an optional replayable event trace."""

    maze: object  # Maze; typed loosely to avoid a circular import at runtime.
    events: list[GenerationEvent] = field(default_factory=list)
    elapsed_ns: int = 0


@dataclass(slots=True)
class SortResult:
    """Outcome of one sorting run.

    Counting rules
    --------------
    comparison:
        One comparison between two array elements.
    swap:
        One logical exchange of two elements.  A swap performs two array
        writes, so it also adds 2 to ``writes``.
    write:
        One assignment into the array.  Swaps contribute two writes; merge
        sort's copy-back contributes one write per element.
    """

    algorithm: str
    values: list[int]
    initial_values: list[int] = field(default_factory=list)
    comparisons: int = 0
    swaps: int = 0
    writes: int = 0
    elapsed_ns: int = 0
    peak_memory_bytes: int | None = None
    events: list[SortEvent] = field(default_factory=list)
    distribution: str = "random"

    @property
    def is_sorted(self) -> bool:
        return all(a <= b for a, b in zip(self.values, self.values[1:]))

    def as_dict(self) -> dict[str, object]:
        return {
            "algorithm": self.algorithm,
            "comparisons": self.comparisons,
            "swaps": self.swaps,
            "writes": self.writes,
            "elapsed_ns": self.elapsed_ns,
            "peak_memory_bytes": self.peak_memory_bytes,
            "distribution": self.distribution,
            "sorted": self.is_sorted,
        }
