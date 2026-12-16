"""Random obstacle fields, optionally guaranteed to remain solvable."""

from __future__ import annotations

import random
import time

from algomaze.algorithms.generation.common import finish_weights, record_event
from algomaze.core.events import GenerationEvent, GenerationEventKind
from algomaze.core.maze import Maze
from algomaze.core.metrics import GenerationResult


def generate_random_obstacles(
    width: int,
    height: int,
    *,
    seed: int | None = None,
    weighted: bool = False,
    density: float = 0.25,
    guaranteed_solvable: bool = True,
    record_events: bool = True,
) -> GenerationResult:
    """Create an open grid and scatter obstacles across it.

    When ``guaranteed_solvable`` is true, a candidate obstacle is kept only if
    the destination remains reachable from the start.  The final density can
    therefore be slightly lower than requested.  When it is false, obstacles
    are placed without any connectivity check and the maze may be unsolvable
    or contain disconnected regions.
    """
    if not 0.0 <= density < 1.0:
        raise ValueError("Obstacle density must be in [0, 1)")
    started = time.perf_counter_ns()
    rng = random.Random(seed)
    maze = Maze(
        width=width,
        height=height,
        start=(0, 0),
        goal=(height - 1, width - 1),
        weighted=weighted,
        generator="random_obstacles",
        seed=seed,
        obstacle_density=density,
        perfect=False,
    )
    maze.open_all()
    events: list[GenerationEvent] | None = [] if record_events else None

    candidates = [
        (row, col)
        for row in range(height)
        for col in range(width)
        if (row, col) not in (maze.start, maze.goal)
    ]
    rng.shuffle(candidates)
    target = int(round(density * len(candidates)))
    placed = 0

    for position in candidates:
        if placed >= target:
            break
        if guaranteed_solvable:
            maze.cell(position).blocked = True
            if maze.goal not in maze.reachable_from(maze.start):
                maze.cell(position).blocked = False
                continue
        else:
            maze.cell(position).blocked = True
        placed += 1
        record_event(events, GenerationEventKind.BLOCK, position)

    finish_weights(maze, rng, weighted)
    return GenerationResult(
        maze=maze,
        events=events or [],
        elapsed_ns=time.perf_counter_ns() - started,
    )
