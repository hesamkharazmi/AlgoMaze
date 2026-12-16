"""Search and sorting trace replay used by the visualisation layer.

This module is intentionally free of Pygame imports so it can be tested and
reused headlessly.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from algomaze.core.events import (
    EventKind,
    GenerationEvent,
    GenerationEventKind,
    SearchEvent,
    SortEvent,
    SortEventKind,
)
from algomaze.core.maze import Maze
from algomaze.core.metrics import SearchResult

Position = tuple[int, int]


@dataclass(slots=True)
class SearchFrame:
    """Visual state of a search at a given event index."""

    index: int
    event: SearchEvent | None
    current: Position | None
    frontier: list[Position] = field(default_factory=list)
    visited: list[Position] = field(default_factory=list)
    path: list[Position] = field(default_factory=list)
    progress: float = 0.0
    values: dict[Position, float] = field(default_factory=dict)


class SearchTraceView:
    """Map a recorded event list to cell states at any step."""

    def __init__(self, result: SearchResult) -> None:
        self.result = result
        self.events = result.events
        self.total = len(self.events)
        self.discover_index: dict[Position, int] = {}
        self.visit_index: dict[Position, int] = {}
        self.path_index: dict[Position, int] = {}
        for index, event in enumerate(self.events):
            if event.position is None:
                continue
            if event.kind is EventKind.DISCOVER:
                self.discover_index.setdefault(event.position, index)
            elif event.kind is EventKind.VISIT:
                self.visit_index[event.position] = index
            elif event.kind is EventKind.PATH:
                self.path_index[event.position] = index

    def frame_at(self, index: int, *, include_values: bool = False) -> SearchFrame:
        """Build the visual state after applying events ``0..index``."""
        if self.total == 0:
            return SearchFrame(index=0, event=None, current=None, progress=0.0)
        index = max(0, min(index, self.total - 1))
        event = self.events[index]
        current = event.position if event.kind is EventKind.VISIT else None
        frontier: list[Position] = []
        visited: list[Position] = []
        path: list[Position] = []
        for position, discovered_at in self.discover_index.items():
            visited_at = self.visit_index.get(position)
            if visited_at is not None and visited_at <= index:
                visited.append(position)
            elif discovered_at <= index:
                frontier.append(position)
        for position, path_at in self.path_index.items():
            if path_at <= index:
                path.append(position)
        values: dict[Position, float] = {}
        if include_values:
            for event_index in range(index + 1):
                item = self.events[event_index]
                if (
                    item.position is not None
                    and item.kind in (EventKind.DISCOVER, EventKind.VISIT, EventKind.UPDATE)
                ):
                    value = item.priority if item.priority is not None else item.distance
                    if value is not None:
                        values[item.position] = float(value)
        progress = (index + 1) / self.total
        return SearchFrame(
            index=index,
            event=event,
            current=current,
            frontier=frontier,
            visited=visited,
            path=path,
            progress=progress,
            values=values,
        )


def apply_generation_events(
    base: Maze, events: list[GenerationEvent], upto: int
) -> Maze:
    """Return a clone of ``base`` with the first ``upto`` events applied."""
    maze = base.clone()
    for event in events[: max(0, upto)]:
        if event.kind is GenerationEventKind.CARVE and event.other is not None:
            maze.carve(event.position, event.other)
        elif event.kind is GenerationEventKind.BLOCK:
            if event.position not in (maze.start, maze.goal):
                maze.cell(event.position).blocked = True
    return maze


@dataclass(slots=True)
class SortFrame:
    """Visual state of a sorting run at a given event index."""

    index: int
    values: list[int]
    sorted_indices: frozenset[int]
    active_indices: tuple[int, ...]
    pivot: int | None
    range_bounds: tuple[int, int] | None
    merge_bounds: tuple[int, int, int] | None
    label: str
    comparisons: int
    swaps: int
    writes: int
    done: bool


class SortReplay:
    """Replay sorting events with periodic checkpoints for fast seeking."""

    CHECKPOINT_INTERVAL = 250

    def __init__(self, events: list[SortEvent], initial_values: list[int]) -> None:
        self.events = events
        self.initial_values = list(initial_values)
        self.total = len(events)
        self._checkpoints: list[SortFrame] = []
        self._build_checkpoints()

    def _initial_frame(self) -> SortFrame:
        return SortFrame(
            index=0,
            values=list(self.initial_values),
            sorted_indices=frozenset(),
            active_indices=(),
            pivot=None,
            range_bounds=None,
            merge_bounds=None,
            label="Ready",
            comparisons=0,
            swaps=0,
            writes=0,
            done=False,
        )

    @staticmethod
    def _copy_frame(frame: SortFrame) -> SortFrame:
        return SortFrame(
            index=frame.index,
            values=list(frame.values),
            sorted_indices=frame.sorted_indices,
            active_indices=frame.active_indices,
            pivot=frame.pivot,
            range_bounds=frame.range_bounds,
            merge_bounds=frame.merge_bounds,
            label=frame.label,
            comparisons=frame.comparisons,
            swaps=frame.swaps,
            writes=frame.writes,
            done=frame.done,
        )

    def _apply(self, frame: SortFrame, event: SortEvent) -> None:
        kind = event.kind
        if kind is SortEventKind.COMPARE:
            frame.comparisons += 1
            frame.active_indices = event.indices
            frame.label = "Compare " + " / ".join(map(str, event.indices))
        elif kind is SortEventKind.SWAP:
            i, j = event.indices
            frame.values[i], frame.values[j] = frame.values[j], frame.values[i]
            frame.swaps += 1
            frame.writes += 2
            frame.active_indices = event.indices
            frame.label = f"Swap {i} ↔ {j}"
        elif kind is SortEventKind.WRITE:
            (index,) = event.indices
            if event.value is not None:
                frame.values[index] = event.value
            frame.writes += 1
            frame.active_indices = event.indices
            frame.label = f"Write index {index}"
        elif kind is SortEventKind.MARK_SORTED:
            frame.sorted_indices = frame.sorted_indices | set(event.indices)
        elif kind is SortEventKind.MARK_PIVOT:
            frame.pivot = event.indices[0]
            frame.label = f"Pivot {event.indices[0]}"
        elif kind is SortEventKind.RANGE:
            frame.range_bounds = (event.indices[0], event.indices[1])
            frame.label = event.label or "Subrange"
        elif kind is SortEventKind.MERGE_START:
            frame.merge_bounds = (
                event.indices[0],
                event.indices[1],
                event.indices[2],
            )
            frame.range_bounds = (event.indices[0], event.indices[2])
            frame.label = event.label
        elif kind is SortEventKind.DONE:
            frame.done = True
            frame.label = "Complete"
            frame.active_indices = ()

    def _build_checkpoints(self) -> None:
        frame = self._initial_frame()
        self._checkpoints.append(self._copy_frame(frame))
        for index, event in enumerate(self.events):
            self._apply(frame, event)
            if (index + 1) % self.CHECKPOINT_INTERVAL == 0:
                self._checkpoints.append(self._copy_frame(frame))

    def frame_at(self, index: int) -> SortFrame:
        """Reconstruct the visual state after ``index`` events.

        ``-1`` represents the untouched input array, which lets the UI step
        backwards all the way to the starting state.
        """
        if index < 0 or self.total == 0:
            return self._initial_frame()
        index = min(index, self.total - 1)
        checkpoint_number = index // self.CHECKPOINT_INTERVAL
        checkpoint_number = min(checkpoint_number, len(self._checkpoints) - 1)
        frame = self._copy_frame(self._checkpoints[checkpoint_number])
        start = checkpoint_number * self.CHECKPOINT_INTERVAL
        for event_index in range(start, index + 1):
            self._apply(frame, self.events[event_index])
        frame.index = index
        return frame
