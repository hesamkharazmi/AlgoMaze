"""Registry for pathfinding algorithms."""

from __future__ import annotations

from collections.abc import Callable

from algomaze.algorithms.pathfinding.astar import astar
from algomaze.algorithms.pathfinding.bfs import breadth_first_search
from algomaze.algorithms.pathfinding.dfs import depth_first_search
from algomaze.algorithms.pathfinding.dijkstra import dijkstra
from algomaze.core.maze import Maze
from algomaze.core.metrics import SearchResult

SearchFn = Callable[..., SearchResult]

ALGORITHM_LABELS: dict[str, str] = {
    "bfs": "Breadth-First Search",
    "dfs": "Depth-First Search",
    "dijkstra": "Dijkstra",
    "astar": "A* Search",
}

ALGORITHMS: dict[str, SearchFn] = {
    "bfs": breadth_first_search,
    "dfs": depth_first_search,
    "dijkstra": dijkstra,
    "astar": astar,
}


def run_search(
    algorithm: str,
    maze: Maze,
    *,
    heuristic: str = "manhattan",
    record_events: bool = True,
) -> SearchResult:
    """Run a pathfinding algorithm on ``maze``.

    ``heuristic`` is ignored by non-A* algorithms.
    """
    try:
        search = ALGORITHMS[algorithm]
    except KeyError as exc:
        raise ValueError(f"Unknown pathfinding algorithm: {algorithm!r}") from exc
    if algorithm == "astar":
        return search(
            maze,
            heuristic=heuristic,
            record_events=record_events,
        )
    return search(maze, record_events=record_events)
