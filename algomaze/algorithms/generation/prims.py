"""Randomised Prim's algorithm for perfect maze generation."""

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


def generate_prims(
    width: int,
    height: int,
    *,
    seed: int | None = None,
    weighted: bool = False,
    record_events: bool = True,
) -> GenerationResult:
    """Grow a perfect maze from one cell by repeatedly adding a random wall.

    Unlike depth-first search, Prim's algorithm grows a broad, bushy tree,
    which tends to produce mazes with many short dead ends.
    """
    started = time.perf_counter_ns()
    rng = random.Random(seed)
    maze = new_closed_maze(
        width, height, seed=seed, generator="prims", weighted=weighted
    )
    events: list[GenerationEvent] | None = [] if record_events else None

    origin = (0, 0)
    visited = {origin}
    frontier: list[tuple[tuple[int, int], tuple[int, int]]] = [
        (origin, nxt) for nxt in grid_neighbors(maze, origin)
    ]
    record_event(events, GenerationEventKind.VISIT, origin)

    while frontier:
        index = rng.randrange(len(frontier))
        source, target = frontier[index]
        # Swap-remove keeps the frontier list compact without O(n) pops.
        frontier[index] = frontier[-1]
        frontier.pop()
        if target in visited:
            continue
        maze.carve(source, target)
        record_event(events, GenerationEventKind.CARVE, source, target)
        record_event(events, GenerationEventKind.VISIT, target)
        visited.add(target)
        for nxt in grid_neighbors(maze, target):
            if nxt not in visited:
                frontier.append((target, nxt))

    finish_weights(maze, rng, weighted)
    return GenerationResult(
        maze=maze,
        events=events or [],
        elapsed_ns=time.perf_counter_ns() - started,
    )
