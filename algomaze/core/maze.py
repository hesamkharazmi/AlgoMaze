"""The maze data model.

The maze is a rectangular grid of :class:`~algomaze.core.cell.Cell` objects.
Two adjacent cells are connected when the shared wall has been removed from
both cells and neither cell is blocked.  All algorithms operate on this model
only; they never touch Pygame.
"""

from __future__ import annotations

import copy
import json
import random
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator

from algomaze.core.cell import (
    ALL_WALLS,
    DELTAS,
    Direction,
    OPPOSITE,
    Cell,
    Position,
)

DEFAULT_START: Position = (0, 0)
SCHEMA_VERSION = 1


@dataclass(slots=True)
class Maze:
    """A rectangular wall-grid maze.

    Args:
        width: Number of columns (must be >= 1).
        height: Number of rows (must be >= 1).
        start: Starting cell.
        goal: Destination cell.
        weighted: Whether cells carry traversal weights.
        generator: Name of the generation method (metadata only).
        seed: Seed used to generate the maze (metadata only).
        obstacle_density: Requested obstacle density, if applicable.
        perfect: Whether the maze was intended to be perfect (metadata only).
    """

    width: int
    height: int
    start: Position = DEFAULT_START
    goal: Position | None = None
    weighted: bool = False
    generator: str = "blank"
    seed: int | None = None
    obstacle_density: float = 0.0
    perfect: bool = True
    cells: list[list[Cell]] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if self.width < 1 or self.height < 1:
            raise ValueError("Maze dimensions must be at least 1x1")
        self.cells = [
            [Cell(row=r, col=c) for c in range(self.width)]
            for r in range(self.height)
        ]
        if self.goal is None:
            self.goal = (self.height - 1, self.width - 1)
        self._validate_position(self.start, "start")
        self._validate_position(self.goal, "goal")

    # ------------------------------------------------------------------
    # Basic access
    # ------------------------------------------------------------------
    def _validate_position(self, position: Position, name: str) -> None:
        row, col = position
        if not (0 <= row < self.height and 0 <= col < self.width):
            raise ValueError(
                f"{name} position {position} is outside a "
                f"{self.height}x{self.width} maze"
            )

    def in_bounds(self, position: Position) -> bool:
        row, col = position
        return 0 <= row < self.height and 0 <= col < self.width

    def cell(self, position: Position) -> Cell:
        row, col = position
        return self.cells[row][col]

    def enter_cost(self, position: Position) -> int:
        """Cost of entering ``position`` (start cell is not charged)."""
        return self.cell(position).weight

    def is_blocked(self, position: Position) -> bool:
        return self.cell(position).blocked

    def is_open_between(self, a: Position, b: Position) -> bool:
        """Return ``True`` if one can step from ``a`` to ``b``."""
        if not self.in_bounds(a) or not self.in_bounds(b):
            return False
        if self.cell(a).blocked or self.cell(b).blocked:
            return False
        for direction, (dr, dc) in DELTAS.items():
            if (a[0] + dr, a[1] + dc) == b:
                return not self.cell(a).has_wall(direction)
        return False

    def neighbors(self, position: Position) -> Iterator[Position]:
        """Yield adjacent, passable cells in N, E, S, W order."""
        row, col = position
        for direction, (dr, dc) in DELTAS.items():
            nxt = (row + dr, col + dc)
            if not self.in_bounds(nxt):
                continue
            if self.cell(position).has_wall(direction):
                continue
            if self.cell(nxt).blocked:
                continue
            yield nxt

    def neighbor_list(self, position: Position) -> list[Position]:
        return list(self.neighbors(position))

    # ------------------------------------------------------------------
    # Wall manipulation
    # ------------------------------------------------------------------
    def carve(self, a: Position, b: Position) -> None:
        """Remove the shared wall between two adjacent cells."""
        self._validate_position(a, "cell a")
        self._validate_position(b, "cell b")
        for direction, (dr, dc) in DELTAS.items():
            if (a[0] + dr, a[1] + dc) == b:
                self.cell(a).remove_wall(direction)
                self.cell(b).remove_wall(OPPOSITE[direction])
                return
        raise ValueError(f"Cells {a} and {b} are not adjacent")

    def add_wall(self, a: Position, b: Position) -> None:
        """Add the shared wall between two adjacent cells."""
        for direction, (dr, dc) in DELTAS.items():
            if (a[0] + dr, a[1] + dc) == b:
                self.cell(a).add_wall(direction)
                self.cell(b).add_wall(OPPOSITE[direction])
                return
        raise ValueError(f"Cells {a} and {b} are not adjacent")

    def open_all(self) -> None:
        """Remove every internal wall, producing an open field."""
        for row in range(self.height):
            for col in range(self.width):
                if col + 1 < self.width:
                    self.carve((row, col), (row, col + 1))
                if row + 1 < self.height:
                    self.carve((row, col), (row + 1, col))

    def close_all(self) -> None:
        """Restore every wall."""
        for row in self.cells:
            for cell in row:
                cell.walls = ALL_WALLS

    def block(self, position: Position) -> None:
        if position == self.start or position == self.goal:
            raise ValueError("Start and destination cannot be blocked")
        self.cell(position).blocked = True

    def unblock(self, position: Position) -> None:
        self.cell(position).blocked = False

    # ------------------------------------------------------------------
    # Connectivity and statistics
    # ------------------------------------------------------------------
    def passable_positions(self) -> Iterator[Position]:
        for row in range(self.height):
            for col in range(self.width):
                if not self.cells[row][col].blocked:
                    yield (row, col)

    def passage_count(self) -> int:
        """Number of open internal edges (counted once)."""
        count = 0
        for row in range(self.height):
            for col in range(self.width):
                if col + 1 < self.width and self.is_open_between(
                    (row, col), (row, col + 1)
                ):
                    count += 1
                if row + 1 < self.height and self.is_open_between(
                    (row, col), (row + 1, col)
                ):
                    count += 1
        return count

    def reachable_from(self, origin: Position) -> set[Position]:
        """Return all cells reachable from ``origin`` (blocked cells excluded)."""
        if not self.in_bounds(origin) or self.cell(origin).blocked:
            return set()
        seen = {origin}
        queue = deque([origin])
        while queue:
            current = queue.popleft()
            for nxt in self.neighbors(current):
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        return seen

    def is_connected(self) -> bool:
        """Whether every non-blocked cell is mutually reachable."""
        passable = list(self.passable_positions())
        if not passable:
            return True
        return len(self.reachable_from(passable[0])) == len(passable)

    def is_solvable(self) -> bool:
        return self.goal in self.reachable_from(self.start)

    def is_perfect(self) -> bool:
        """A perfect maze is connected and has no cycles.

        This is only meaningful for fully passable mazes; obstacle mazes with
        blocked cells always return ``False``.
        """
        if any(cell.blocked for row in self.cells for cell in row):
            return False
        cell_count = self.width * self.height
        return self.is_connected() and self.passage_count() == cell_count - 1

    def count_blocked(self) -> int:
        return sum(cell.blocked for row in self.cells for cell in row)

    def summary(self) -> dict[str, object]:
        return {
            "width": self.width,
            "height": self.height,
            "start": list(self.start),
            "goal": list(self.goal) if self.goal else None,
            "weighted": self.weighted,
            "generator": self.generator,
            "seed": self.seed,
            "obstacle_density": self.obstacle_density,
            "perfect": self.is_perfect(),
            "solvable": self.is_solvable(),
            "blocked_cells": self.count_blocked(),
            "passages": self.passage_count(),
        }

    # ------------------------------------------------------------------
    # Randomness
    # ------------------------------------------------------------------
    def assign_weights(
        self, rng: random.Random, low: int = 1, high: int = 9
    ) -> None:
        """Assign reproducible traversal weights to every passable cell."""
        if low < 1 or high < low:
            raise ValueError("Weights must satisfy 1 <= low <= high")
        for row in self.cells:
            for cell in row:
                cell.weight = rng.randint(low, high)
        # The start cell is never charged, but keep it cheap for clarity.
        self.cell(self.start).weight = 1

    # ------------------------------------------------------------------
    # Copying and persistence
    # ------------------------------------------------------------------
    def clone(self) -> "Maze":
        return copy.deepcopy(self)

    def to_dict(self) -> dict[str, object]:
        return {
            "schema": SCHEMA_VERSION,
            "width": self.width,
            "height": self.height,
            "start": list(self.start),
            "goal": list(self.goal) if self.goal else None,
            "weighted": self.weighted,
            "generator": self.generator,
            "seed": self.seed,
            "obstacle_density": self.obstacle_density,
            "perfect": self.perfect,
            "cells": [
                [
                    {
                        "walls": cell.walls,
                        "weight": cell.weight,
                        "blocked": cell.blocked,
                    }
                    for cell in row
                ]
                for row in self.cells
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "Maze":
        width = int(data["width"])  # type: ignore[arg-type]
        height = int(data["height"])  # type: ignore[arg-type]
        start = tuple(data["start"])  # type: ignore[arg-type]
        goal_raw = data.get("goal")
        goal = tuple(goal_raw) if goal_raw is not None else None  # type: ignore[arg-type]
        maze = cls(
            width=width,
            height=height,
            start=start,  # type: ignore[arg-type]
            goal=goal,  # type: ignore[arg-type]
            weighted=bool(data.get("weighted", False)),
            generator=str(data.get("generator", "blank")),
            seed=data.get("seed"),  # type: ignore[arg-type]
            obstacle_density=float(data.get("obstacle_density", 0.0)),
            perfect=bool(data.get("perfect", True)),
        )
        cells = data.get("cells")
        if not isinstance(cells, list) or len(cells) != height:
            raise ValueError("Invalid maze file: cells missing or wrong height")
        for row_index, row in enumerate(cells):
            if not isinstance(row, list) or len(row) != width:
                raise ValueError("Invalid maze file: wrong row width")
            for col_index, payload in enumerate(row):
                cell = maze.cells[row_index][col_index]
                cell.walls = int(payload.get("walls", ALL_WALLS))
                cell.weight = max(1, int(payload.get("weight", 1)))
                cell.blocked = bool(payload.get("blocked", False))
        if maze.cell(maze.start).blocked:
            raise ValueError("Invalid maze file: start cell is blocked")
        if maze.goal and maze.cell(maze.goal).blocked:
            raise ValueError("Invalid maze file: goal cell is blocked")
        return maze

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: str | Path) -> "Maze":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Maze file must contain a JSON object")
        return cls.from_dict(payload)


def maze_from_seed(
    width: int,
    height: int,
    *,
    seed: int | None = None,
    weighted: bool = False,
    start: Position | None = None,
    goal: Position | None = None,
) -> Maze:
    """Create a fully open maze (useful for tests and obstacle generation)."""
    maze = Maze(
        width=width,
        height=height,
        start=start or DEFAULT_START,
        goal=goal,
        weighted=weighted,
        generator="open",
        seed=seed,
    )
    maze.open_all()
    if weighted:
        maze.assign_weights(random.Random(seed))
    return maze


def iter_adjacent_edges(
    width: int, height: int
) -> Iterable[tuple[Position, Position]]:
    """Yield each undirected internal grid edge exactly once."""
    for row in range(height):
        for col in range(width):
            if col + 1 < width:
                yield (row, col), (row, col + 1)
            if row + 1 < height:
                yield (row, col), (row + 1, col)
