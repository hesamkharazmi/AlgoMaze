"""Shared tracing and path helpers for graph-search algorithms."""

from __future__ import annotations

from algomaze.core.events import EventKind, SearchEvent
from algomaze.core.maze import Maze
from algomaze.core.metrics import SearchResult

Position = tuple[int, int]


class SearchRecorder:
    """Collects events and metrics without coupling algorithms to the UI."""

    def __init__(
        self,
        algorithm: str,
        *,
        heuristic: str | None = None,
        record_events: bool = True,
    ) -> None:
        self.algorithm = algorithm
        self.heuristic = heuristic
        self.record_events = record_events
        self.events: list[SearchEvent] = []
        self.expanded = 0
        self.discovered = 0
        self.max_frontier = 0

    def _emit(self, event: SearchEvent) -> None:
        if self.record_events:
            self.events.append(event)

    def discover(
        self,
        position: Position,
        distance: float,
        priority: float | None,
        frontier_size: int,
    ) -> None:
        self.discovered += 1
        self.max_frontier = max(self.max_frontier, frontier_size)
        self._emit(
            SearchEvent(
                kind=EventKind.DISCOVER,
                position=position,
                distance=distance,
                priority=priority,
                frontier_size=frontier_size,
            )
        )

    def update(
        self,
        position: Position,
        distance: float,
        priority: float | None,
        frontier_size: int,
    ) -> None:
        self.max_frontier = max(self.max_frontier, frontier_size)
        self._emit(
            SearchEvent(
                kind=EventKind.UPDATE,
                position=position,
                distance=distance,
                priority=priority,
                frontier_size=frontier_size,
            )
        )

    def visit(
        self,
        position: Position,
        distance: float,
        priority: float | None,
        frontier_size: int,
    ) -> None:
        self.expanded += 1
        self._emit(
            SearchEvent(
                kind=EventKind.VISIT,
                position=position,
                distance=distance,
                priority=priority,
                frontier_size=frontier_size,
            )
        )

    def note_frontier(self, frontier_size: int) -> None:
        self.max_frontier = max(self.max_frontier, frontier_size)

    def finish(
        self,
        *,
        found: bool,
        path: list[Position],
        path_cost: int | None,
        elapsed_ns: int,
    ) -> SearchResult:
        if found:
            for position in path:
                self._emit(SearchEvent(kind=EventKind.PATH, position=position))
        else:
            self._emit(SearchEvent(kind=EventKind.NO_PATH))
        self._emit(SearchEvent(kind=EventKind.DONE))
        return SearchResult(
            algorithm=self.algorithm,
            heuristic=self.heuristic,
            found=found,
            path=path,
            path_length=max(0, len(path) - 1),
            path_cost=path_cost,
            expanded=self.expanded,
            discovered=self.discovered,
            max_frontier=self.max_frontier,
            elapsed_ns=elapsed_ns,
            events=self.events,
        )


def reconstruct_path(
    predecessors: dict[Position, Position | None],
    start: Position,
    goal: Position,
) -> list[Position]:
    """Walk predecessor links from goal back to start."""
    if goal not in predecessors:
        return []
    path: list[Position] = []
    current: Position | None = goal
    while current is not None:
        path.append(current)
        if current == start:
            break
        current = predecessors[current]
    path.reverse()
    if not path or path[0] != start:
        return []
    return path


def compute_path_cost(maze: Maze, path: list[Position]) -> int:
    """Sum the entry costs of every cell after the start cell."""
    return sum(maze.enter_cost(position) for position in path[1:])


def empty_result(
    algorithm: str,
    *,
    heuristic: str | None = None,
    elapsed_ns: int = 0,
    events: list[SearchEvent] | None = None,
) -> SearchResult:
    """A not-found result, used for invalid starts or goals."""
    return SearchResult(
        algorithm=algorithm,
        heuristic=heuristic,
        found=False,
        elapsed_ns=elapsed_ns,
        events=events or [],
    )
