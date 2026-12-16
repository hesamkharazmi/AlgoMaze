"""Tests for the maze data model."""

from __future__ import annotations

import json

import pytest

from algomaze.core.cell import ALL_WALLS, Direction
from algomaze.core.maze import Maze, iter_adjacent_edges, maze_from_seed


def test_new_maze_has_all_walls() -> None:
    maze = Maze(3, 2)
    for row in maze.cells:
        for cell in row:
            assert cell.walls == ALL_WALLS
    assert maze.start == (0, 0)
    assert maze.goal == (1, 2)


def test_carve_removes_both_walls_and_creates_neighbour() -> None:
    maze = Maze(2, 2)
    maze.carve((0, 0), (0, 1))
    assert not maze.cell((0, 0)).has_wall(Direction.EAST)
    assert not maze.cell((0, 1)).has_wall(Direction.WEST)
    assert maze.neighbor_list((0, 0)) == [(0, 1)]
    assert maze.is_open_between((0, 0), (0, 1))
    assert not maze.is_open_between((0, 1), (0, 0)) is False
    assert maze.passage_count() == 1


def test_add_wall_and_non_adjacent_errors() -> None:
    maze = Maze(2, 2)
    maze.carve((0, 0), (1, 0))
    maze.add_wall((0, 0), (1, 0))
    assert maze.cell((0, 0)).has_wall(Direction.SOUTH)
    with pytest.raises(ValueError):
        maze.carve((0, 0), (1, 1))
    with pytest.raises(ValueError):
        maze.add_wall((0, 0), (1, 1))


def test_open_all_and_connectivity() -> None:
    maze = Maze(4, 3)
    maze.open_all()
    assert maze.is_connected()
    assert maze.passage_count() == 3 * 3 + 2 * 4  # 17 internal edges in a 4x3 grid
    assert maze.is_solvable()


def test_blocked_cells_stop_movement_and_solvability() -> None:
    maze = Maze(3, 1)
    maze.open_all()
    maze.block((0, 1))
    assert not maze.is_solvable()
    assert (0, 1) not in maze.neighbor_list((0, 0))
    with pytest.raises(ValueError):
        maze.block(maze.start)
    maze.unblock((0, 1))
    assert maze.is_solvable()


def test_reachable_and_perfect() -> None:
    maze = Maze(3, 3)
    maze.open_all()
    assert len(maze.reachable_from((0, 0))) == 9
    assert not maze.is_perfect()
    # A spanning tree over a 3x3 grid has eight passages.
    maze.close_all()
    for a, b in (
        ((0, 0), (0, 1)),
        ((0, 1), (0, 2)),
        ((0, 2), (1, 2)),
        ((1, 2), (1, 1)),
        ((1, 1), (1, 0)),
        ((1, 0), (2, 0)),
        ((2, 0), (2, 1)),
        ((2, 1), (2, 2)),
    ):
        maze.carve(a, b)
    assert maze.is_perfect()
    assert maze.is_connected()
    assert maze.is_solvable()


def test_weights_and_summary() -> None:
    maze = maze_from_seed(5, 4, seed=7, weighted=True)
    assert maze.weighted
    assert maze.cell(maze.start).weight == 1
    for row in maze.cells:
        for cell in row:
            assert 1 <= cell.weight <= 9
    summary = maze.summary()
    assert summary["width"] == 5
    assert summary["height"] == 4
    assert summary["solvable"] is True
    assert summary["passages"] == 31


def test_save_and_load_round_trip(tmp_path) -> None:
    maze = Maze(4, 3, start=(0, 1), goal=(2, 1), weighted=True, generator="test", seed=3)
    maze.open_all()
    maze.assign_weights(__import__("random").Random(3))
    maze.block((1, 1))
    path = tmp_path / "maze.json"
    maze.save(path)
    loaded = Maze.load(path)
    assert loaded.to_dict() == maze.to_dict()
    assert loaded.summary() == maze.summary()
    assert json.loads(path.read_text())["schema"] == 1


def test_load_rejects_bad_payloads(tmp_path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("{}")
    with pytest.raises((KeyError, ValueError)):
        Maze.load(path)
    path.write_text("[]")
    with pytest.raises(ValueError):
        Maze.load(path)


def test_invalid_dimensions() -> None:
    with pytest.raises(ValueError):
        Maze(0, 2)
    with pytest.raises(ValueError):
        Maze(2, 0)


def test_edge_iterator() -> None:
    edges = list(iter_adjacent_edges(3, 2))
    assert len(edges) == 3 * 1 + 2 * 2
    assert ((0, 0), (0, 1)) in edges
    assert ((0, 2), (1, 2)) in edges
