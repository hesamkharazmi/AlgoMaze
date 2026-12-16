"""Shared helpers for maze generators."""

from __future__ import annotations

import random

from algomaze.core.cell import Position
from algomaze.core.events import GenerationEvent, GenerationEventKind
from algomaze.core.maze import Maze


def new_closed_maze(
    width: int,
    height: int,
    *,
    seed: int | None,
    generator: str,
    weighted: bool,
) -> Maze:
    """Create a maze whose walls are all intact."""
    return Maze(
        width=width,
        height=height,
        start=(0, 0),
        goal=(height - 1, width - 1),
        weighted=weighted,
        generator=generator,
        seed=seed,
        perfect=True,
    )


def finish_weights(maze: Maze, rng: random.Random, weighted: bool) -> None:
    """Apply reproducible weights after the topology is complete."""
    if weighted:
        maze.assign_weights(rng)


def grid_neighbors(maze: Maze, position: Position) -> list[Position]:
    """All in-bounds grid neighbours, regardless of walls."""
    row, col = position
    result: list[Position] = []
    for dr, dc in ((-1, 0), (0, 1), (1, 0), (0, -1)):
        nxt = (row + dr, col + dc)
        if maze.in_bounds(nxt):
            result.append(nxt)
    return result


def record_event(
    events: list[GenerationEvent] | None,
    kind: GenerationEventKind,
    position: Position,
    other: Position | None = None,
) -> None:
    if events is not None:
        events.append(GenerationEvent(kind=kind, position=position, other=other))
