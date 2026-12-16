"""Tests for maze generation algorithms."""

from __future__ import annotations

import random

import pytest

from algomaze.algorithms.generation import GENERATORS, generate_maze
from algomaze.core.maze import Maze

PERFECT_GENERATORS = ("dfs_backtracker", "prims", "kruskal")


@pytest.mark.parametrize("method", PERFECT_GENERATORS)
def test_perfect_generators_build_spanning_trees(method: str) -> None:
    result = generate_maze(method, 15, 11, seed=42)
    maze = result.maze
    assert isinstance(maze, Maze)
    assert maze.width == 15
    assert maze.height == 11
    assert maze.start == (0, 0)
    assert maze.goal == (10, 14)
    assert maze.is_connected()
    assert maze.is_perfect()
    assert maze.is_solvable()
    assert maze.passage_count() == 15 * 11 - 1
    assert maze.generator == method
    assert result.elapsed_ns > 0


@pytest.mark.parametrize("method", PERFECT_GENERATORS)
def test_generators_are_reproducible(method: str) -> None:
    first = generate_maze(method, 9, 7, seed=123, record_events=False).maze
    second = generate_maze(method, 9, 7, seed=123, record_events=False).maze
    assert first.to_dict() == second.to_dict()


@pytest.mark.parametrize("method", PERFECT_GENERATORS)
def test_different_seeds_produce_different_layouts(method: str) -> None:
    first = generate_maze(method, 11, 11, seed=1, record_events=False).maze
    second = generate_maze(method, 11, 11, seed=2, record_events=False).maze
    assert first.to_dict() != second.to_dict()


@pytest.mark.parametrize("method", PERFECT_GENERATORS)
def test_weighted_generation_assigns_positive_weights(method: str) -> None:
    maze = generate_maze(method, 8, 8, seed=5, weighted=True).maze
    assert maze.weighted is True
    assert maze.cell(maze.start).weight == 1
    for row in maze.cells:
        for cell in row:
            assert 1 <= cell.weight <= 9


@pytest.mark.parametrize("method", PERFECT_GENERATORS)
def test_generator_event_traces_are_optional(method: str) -> None:
    with_events = generate_maze(method, 5, 5, seed=9, record_events=True)
    without = generate_maze(method, 5, 5, seed=9, record_events=False)
    assert with_events.events
    assert without.events == []
    assert with_events.maze.to_dict() == without.maze.to_dict()


def test_random_obstacles_guaranteed_solvable() -> None:
    for seed in range(12):
        result = generate_maze(
            "random_obstacles",
            21,
            21,
            seed=seed,
            density=0.35,
            guaranteed_solvable=True,
        )
        maze = result.maze
        assert maze.generator == "random_obstacles"
        assert maze.perfect is False
        assert maze.is_solvable()
        assert not maze.cell(maze.start).blocked
        assert not maze.cell(maze.goal).blocked


def test_random_obstacles_respects_requested_density() -> None:
    maze = generate_maze(
        "random_obstacles",
        20,
        10,
        seed=77,
        density=0.5,
        guaranteed_solvable=False,
        record_events=False,
    ).maze
    blocked = sum(1 for row in maze.cells for cell in row if cell.blocked)
    candidates = 20 * 10 - 2
    assert blocked == round(0.5 * candidates)


def test_random_obstacles_zero_density_is_an_open_grid() -> None:
    maze = generate_maze(
        "random_obstacles", 6, 4, seed=1, density=0.0, record_events=False
    ).maze
    assert all(not cell.blocked for row in maze.cells for cell in row)
    assert maze.is_perfect() is False
    assert maze.is_solvable()


def test_random_obstacles_unrestricted_can_disconnect() -> None:
    # A dense, unguarded field should eventually disconnect for some seed.
    disconnected = False
    for seed in range(40):
        maze = generate_maze(
            "random_obstacles",
            9,
            9,
            seed=seed,
            density=0.55,
            guaranteed_solvable=False,
            record_events=False,
        ).maze
        if not maze.is_solvable():
            disconnected = True
            break
    assert disconnected, "expected at least one disconnected obstacle maze"


def test_random_obstacles_event_trace_records_blocks() -> None:
    result = generate_maze(
        "random_obstacles", 8, 8, seed=3, density=0.2, record_events=True
    )
    blocked = sum(1 for row in result.maze.cells for cell in row if cell.blocked)
    assert len(result.events) == blocked


def test_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        generate_maze("does-not-exist", 5, 5)
    with pytest.raises(ValueError):
        generate_maze("random_obstacles", 5, 5, density=1.0)
    with pytest.raises(ValueError):
        generate_maze("random_obstacles", 5, 5, density=-0.1)


def test_registry_covers_every_generator() -> None:
    assert set(GENERATORS) == {
        "dfs_backtracker",
        "prims",
        "kruskal",
        "random_obstacles",
    }


def test_generated_maze_round_trips_through_disk(tmp_path) -> None:
    maze = generate_maze("prims", 7, 5, seed=11, weighted=True).maze
    path = tmp_path / "generated.json"
    maze.save(path)
    loaded = Maze.load(path)
    assert loaded.to_dict() == maze.to_dict()


def test_weights_are_reproducible() -> None:
    first = generate_maze("kruskal", 6, 6, seed=4, weighted=True).maze
    second = generate_maze("kruskal", 6, 6, seed=4, weighted=True).maze
    for row_a, row_b in zip(first.cells, second.cells):
        for cell_a, cell_b in zip(row_a, row_b):
            assert cell_a.weight == cell_b.weight
