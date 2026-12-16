"""Tests for replay traces shared by the UI and the documentation."""

from __future__ import annotations

import pytest

from algomaze.algorithms.generation import generate_maze
from algomaze.algorithms.pathfinding import breadth_first_search, dijkstra
from algomaze.algorithms.sorting import bubble_sort, generate_values
from algomaze.core.events import EventKind
from algomaze.core.maze import Maze
from algomaze.visualization.trace import (
    SearchTraceView,
    SortReplay,
    apply_generation_events,
)


def test_search_trace_frame_zero_and_last_frame() -> None:
    maze = Maze(9, 9)
    maze.open_all()
    result = breadth_first_search(maze)
    view = SearchTraceView(result)
    assert view.total == len(result.events)
    assert view.total > 0

    first = view.frame_at(0)
    assert 0.0 < first.progress <= 1.0
    assert first.index == 0

    last = view.frame_at(view.total - 1)
    assert last.progress == 1.0
    assert set(last.path) == set(result.path)
    assert last.event is not None and last.event.kind is EventKind.DONE


def test_search_trace_clamps_indices() -> None:
    maze = Maze(5, 5)
    maze.open_all()
    result = breadth_first_search(maze)
    view = SearchTraceView(result)
    assert view.frame_at(-10).index == 0
    assert view.frame_at(10**6).index == view.total - 1


def test_search_trace_frontier_and_visited_partition_discovered() -> None:
    maze = Maze(15, 15)
    maze.open_all()
    result = breadth_first_search(maze)
    view = SearchTraceView(result)
    frame = view.frame_at(view.total // 2)
    assert not set(frame.frontier) & set(frame.visited)
    assert len(frame.frontier) + len(frame.visited) <= len(view.discover_index)


def test_search_trace_values_are_available_on_demand() -> None:
    maze = Maze(9, 9)
    maze.open_all()
    result = dijkstra(maze)
    view = SearchTraceView(result)
    frame = view.frame_at(view.total - 1, include_values=True)
    assert frame.values
    assert all(isinstance(value, float) for value in frame.values.values())

    without = view.frame_at(view.total - 1)
    assert without.values == {}


def test_empty_search_trace_is_safe() -> None:
    maze = Maze(3, 3)
    maze.open_all()
    maze.block((0, 1))
    maze.block((1, 1))
    maze.block((2, 1))
    result = breadth_first_search(maze, record_events=False)
    view = SearchTraceView(result)
    frame = view.frame_at(0)
    assert frame.index == 0
    assert frame.progress == 0.0


@pytest.mark.parametrize("method", ["dfs_backtracker", "prims", "kruskal"])
def test_generation_events_rebuild_the_same_topology(method: str) -> None:
    generated = generate_maze(method, 9, 7, seed=6, record_events=True)
    maze = generated.maze
    base = Maze(maze.width, maze.height)
    rebuilt = apply_generation_events(base, generated.events, len(generated.events))
    assert rebuilt.passage_count() == maze.passage_count()
    for row in range(maze.height):
        for col in range(maze.width):
            assert rebuilt.cell((row, col)).walls == maze.cell((row, col)).walls


def test_generation_events_apply_partially() -> None:
    generated = generate_maze(
        "random_obstacles",
        10,
        8,
        seed=2,
        density=0.3,
        record_events=True,
    )
    maze = generated.maze
    base = Maze(maze.width, maze.height)
    base.open_all()
    none = apply_generation_events(base, generated.events, 0)
    assert all(not cell.blocked for row in none.cells for cell in row)

    half = apply_generation_events(
        base, generated.events, len(generated.events) // 2
    )
    full = apply_generation_events(base, generated.events, len(generated.events))
    blocked_half = sum(1 for row in half.cells for cell in row if cell.blocked)
    blocked_full = sum(1 for row in full.cells for cell in row if cell.blocked)
    assert 0 < blocked_half < blocked_full


def test_generation_replay_does_not_mutate_the_base() -> None:
    generated = generate_maze("prims", 6, 6, seed=1, record_events=True)
    base = Maze(6, 6)
    apply_generation_events(base, generated.events, len(generated.events))
    assert base.passage_count() == 0


def test_sort_replay_intermediate_frames_have_the_right_length() -> None:
    values = generate_values(50, "random", seed=9)
    result = bubble_sort(values)
    replay = SortReplay(result.events, result.initial_values)
    for index in range(0, replay.total, 7):
        frame = replay.frame_at(index)
        assert len(frame.values) == len(values)
        assert frame.index == index


def test_sort_replay_multiset_is_preserved_at_every_step() -> None:
    values = [5, 1, 4, 1, 3, 9, 0]
    result = bubble_sort(values)
    replay = SortReplay(result.events, result.initial_values)
    for index in range(replay.total):
        assert sorted(replay.frame_at(index).values) == sorted(values)
