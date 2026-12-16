"""Randomised depth-first search maze generation (recursive backtracking)."""

from __future__ import annotations

import random
import time

from algomaze.algorithms.generation.common import (
    finish_weights,
    grid_neighbors,
    new_closed_maze,
    record_event,
)
from algomaze.core.events import GenerationEvent, GenerationEventKind
from algomaze.core.metrics import GenerationResult


def generate_dfs_backtracker(
    width: int,
    height: int,
    *,
    seed: int | None = None,
    weighted: bool = False,
    record_events: bool = True,
) -> GenerationResult:
    """Generate a perfect maze with iterative recursive backtracking.

    The algorithm walks to a random unvisited neighbour, carving as it goes,
    and backtracks when it reaches a dead end.  The iterative stack avoids
    Python's recursion limit on large mazes.
    """
    started = time.perf_counter_ns()
    rng = random.Random(seed)
    maze = new_closed_maze(
        width,
        height,
        seed=seed,
        generator="dfs_backtracker",
        weighted=weighted,
    )
    events: list[GenerationEvent] | None = [] if record_events else None

    origin = (0, 0)
    visited = {origin}
    stack = [origin]
    record_event(events, GenerationEventKind.VISIT, origin)

    while stack:
        current = stack[-1]
        candidates = [
            nxt
            for nxt in grid_neighbors(maze, current)
            if nxt not in visited
        ]
        if not candidates:
            stack.pop()
            continue
        nxt = rng.choice(candidates)
        maze.carve(current, nxt)
        record_event(events, GenerationEventKind.CARVE, current, nxt)
        record_event(events, GenerationEventKind.VISIT, nxt)
        visited.add(nxt)
        stack.append(nxt)

    finish_weights(maze, rng, weighted)
    return GenerationResult(
        maze=maze,
        events=events or [],
        elapsed_ns=time.perf_counter_ns() - started,
    )
