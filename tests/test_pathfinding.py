"""Tests for the pathfinding algorithms and their metric definitions."""

from __future__ import annotations

import pytest

from algomaze.algorithms.generation import generate_maze
from algomaze.algorithms.pathfinding import (
    ALGORITHMS,
    breadth_first_search,
    depth_first_search,
    dijkstra,
    run_search,
)
from algomaze.core.events import EventKind
from algomaze.core.maze import Maze


def open_maze(width: int = 7, height: int = 7, *, weighted: bool = False) -> Maze:
    maze = Maze(width, height)
    maze.open_all()
    if weighted:
        rng = __import__("random").Random(4)
        maze.assign_weights(rng)
        maze.cell(maze.start).weight = 1
    return maze


def assert_valid_path(maze: Maze, path: list[tuple[int, int]], start, goal) -> None:
    assert path[0] == start
    assert path[-1] == goal
    for first, second in zip(path, path[1:]):
        assert maze.is_open_between(first, second)


def test_bfs_is_optimal_in_moves_on_open_grid() -> None:
    maze = open_maze(7, 7)
    result = breadth_first_search(maze)
    assert result.found
    assert result.path_length == 12  # Manhattan distance on a 7x7 grid
    assert result.path_cost == 12
    assert result.algorithm == "bfs"
    assert result.expanded == 49
    assert_valid_path(maze, result.path, (0, 0), (6, 6))


def test_dfs_and_astar_find_valid_paths() -> None:
    maze = open_maze(9, 9)
    dfs_result = depth_first_search(maze)
    astar_result = run_search("astar", maze, heuristic="manhattan")
    assert dfs_result.found and astar_result.found
    assert_valid_path(maze, dfs_result.path, (0, 0), (8, 8))
    assert_valid_path(maze, astar_result.path, (0, 0), (8, 8))
    assert astar_result.path_length == 16
    assert astar_result.path_length <= dfs_result.path_length + 16


def test_dijkstra_and_astar_agree_on_weighted_cost() -> None:
    maze = open_maze(11, 11, weighted=True)
    dijkstra_result = dijkstra(maze)
    astar_result = run_search("astar", maze, heuristic="manhattan")
    assert dijkstra_result.found and astar_result.found
    assert dijkstra_result.path_cost == astar_result.path_cost
    assert dijkstra_result.path_cost is not None
    assert dijkstra_result.path_cost >= dijkstra_result.path_length


def test_bfs_minimises_moves_while_dijkstra_minimises_cost() -> None:
    maze = open_maze(9, 9, weighted=True)
    bfs_result = breadth_first_search(maze)
    dijkstra_result = dijkstra(maze)
    assert bfs_result.path_length <= dijkstra_result.path_length
    assert dijkstra_result.path_cost <= bfs_result.path_cost


@pytest.mark.parametrize("algorithm", ["bfs", "dfs", "dijkstra", "astar"])
def test_all_algorithms_report_unreachable_goals(algorithm: str) -> None:
    maze = Maze(3, 3)
    maze.open_all()
    for row in range(3):
        maze.block((row, 1))
    result = run_search(algorithm, maze)
    assert not result.found
    assert result.path == []
    assert result.path_length == 0
    assert result.path_cost is None
    assert result.events
    kinds = {event.kind for event in result.events}
    assert EventKind.NO_PATH in kinds
    assert result.events[-1].kind is EventKind.DONE


@pytest.mark.parametrize("algorithm", ["bfs", "dfs", "dijkstra", "astar"])
def test_start_equal_to_goal_is_a_zero_length_path(algorithm: str) -> None:
    maze = Maze(4, 4)
    maze.open_all()
    maze.start = (1, 1)
    maze.goal = (1, 1)
    result = run_search(algorithm, maze)
    assert result.found
    assert result.path == [(1, 1)]
    assert result.path_length == 0
    assert result.path_cost == 0
    assert result.expanded >= 1


@pytest.mark.parametrize("algorithm", ["bfs", "dfs", "dijkstra", "astar"])
def test_out_of_bounds_endpoints_are_handled(algorithm: str) -> None:
    maze = open_maze(4, 4)
    function = ALGORITHMS[algorithm]
    # Explicit bad endpoints must fail cleanly, not raise.
    result = function(maze, start=(-1, 0))
    assert not result.found
    assert result.path == []
    assert result.path_cost is None


def test_blocked_endpoints_have_no_path() -> None:
    maze = open_maze(5, 5)
    maze.block((2, 2))
    result = breadth_first_search(maze, start=(2, 2), goal=(4, 4))
    assert not result.found


def test_manhattan_astar_expands_fewer_nodes_than_zero_heuristic() -> None:
    # On an open grid every cell lies on a shortest path, so A* still expands
    # everything.  A perfect maze gives the heuristic something to prune.
    maze = generate_maze("prims", 31, 31, seed=3, record_events=False).maze
    informed = run_search("astar", maze, heuristic="manhattan", record_events=False)
    uninformed = run_search("astar", maze, heuristic="zero", record_events=False)
    assert informed.path_cost == uninformed.path_cost
    assert informed.expanded < uninformed.expanded


@pytest.mark.parametrize(
    "heuristic", ["manhattan", "euclidean", "chebyshev", "zero"]
)
def test_every_heuristic_is_admissible_on_open_grids(heuristic: str) -> None:
    maze = open_maze(13, 13)
    reference = dijkstra(maze, record_events=False)
    result = run_search("astar", maze, heuristic=heuristic, record_events=False)
    assert result.found
    assert result.path_cost == reference.path_cost


def test_astar_rejects_unknown_heuristics() -> None:
    maze = open_maze(5, 5)
    with pytest.raises(ValueError):
        run_search("astar", maze, heuristic="not-a-heuristic")


def test_search_metrics_are_consistent() -> None:
    maze = open_maze(15, 15)
    result = breadth_first_search(maze)
    assert result.discovered >= result.expanded
    assert result.max_frontier >= 1
    assert result.expanded == 225
    assert result.discovered == 225


def test_event_recording_can_be_disabled() -> None:
    maze = open_maze(21, 21)
    recorded = breadth_first_search(maze, record_events=True)
    silent = breadth_first_search(maze, record_events=False)
    assert recorded.events
    assert silent.events == []
    assert silent.path_length == recorded.path_length
    assert silent.path_cost == recorded.path_cost


def test_search_event_kinds_include_visit_and_path() -> None:
    maze = open_maze(5, 5)
    result = breadth_first_search(maze)
    kinds = {event.kind for event in result.events}
    assert EventKind.DISCOVER in kinds
    assert EventKind.VISIT in kinds
    assert EventKind.PATH in kinds
    assert EventKind.DONE in kinds


def test_registry_matches_direct_calls() -> None:
    maze = generate_maze("dfs_backtracker", 11, 11, seed=8).maze
    for name, function in ALGORITHMS.items():
        direct = (
            function(maze, heuristic="manhattan", record_events=False)
            if name == "astar"
            else function(maze, record_events=False)
        )
        via_registry = run_search(
            name, maze, heuristic="manhattan", record_events=False
        )
        assert direct.path == via_registry.path
        assert direct.path_length == via_registry.path_length
        assert direct.path_cost == via_registry.path_cost

    with pytest.raises(ValueError):
        run_search("unknown", maze)
