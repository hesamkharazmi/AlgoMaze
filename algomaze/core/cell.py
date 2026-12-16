"""Cell primitives for AlgoMaze.

A cell stores which of its four walls are still standing.  Walls are shared
between neighbours conceptually, but each cell keeps its own copy so rendering
and serialisation stay simple.  ``Maze.carve`` is responsible for keeping both
copies in sync.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntFlag

Position = tuple[int, int]


class Direction(IntFlag):
    """Bit flags for the four cardinal directions."""

    NORTH = 1
    EAST = 2
    SOUTH = 4
    WEST = 8


ALL_WALLS = int(
    Direction.NORTH | Direction.EAST | Direction.SOUTH | Direction.WEST
)

DELTAS: dict[Direction, Position] = {
    Direction.NORTH: (-1, 0),
    Direction.EAST: (0, 1),
    Direction.SOUTH: (1, 0),
    Direction.WEST: (0, -1),
}

OPPOSITE: dict[Direction, Direction] = {
    Direction.NORTH: Direction.SOUTH,
    Direction.SOUTH: Direction.NORTH,
    Direction.EAST: Direction.WEST,
    Direction.WEST: Direction.EAST,
}

DIRECTION_NAMES: dict[Direction, str] = {
    Direction.NORTH: "north",
    Direction.EAST: "east",
    Direction.SOUTH: "south",
    Direction.WEST: "west",
}


@dataclass(slots=True)
class Cell:
    """A single grid cell.

    Attributes:
        row: Zero-based row index.
        col: Zero-based column index.
        walls: Bit mask of walls that are still present.
        weight: Cost of *entering* this cell.  Always >= 1 for weighted mazes.
        blocked: ``True`` when the cell is an obstacle and cannot be entered.
    """

    row: int
    col: int
    walls: int = ALL_WALLS
    weight: int = 1
    blocked: bool = False

    @property
    def position(self) -> Position:
        return (self.row, self.col)

    def has_wall(self, direction: Direction) -> bool:
        """Return ``True`` when the wall in ``direction`` is present."""
        return bool(self.walls & int(direction))

    def remove_wall(self, direction: Direction) -> None:
        """Remove the wall in ``direction`` from this cell only."""
        self.walls &= ~int(direction)

    def add_wall(self, direction: Direction) -> None:
        """Add the wall in ``direction`` to this cell only."""
        self.walls |= int(direction)
