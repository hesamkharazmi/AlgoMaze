"""Pathfinding algorithms implemented from scratch."""

from __future__ import annotations

from algomaze.algorithms.pathfinding.astar import astar
from algomaze.algorithms.pathfinding.bfs import breadth_first_search
from algomaze.algorithms.pathfinding.dfs import depth_first_search
from algomaze.algorithms.pathfinding.dijkstra import dijkstra
from algomaze.algorithms.pathfinding.heuristics import (
    HEURISTIC_LABELS,
    HEURISTICS,
    get_heuristic,
)
from algomaze.algorithms.pathfinding.registry import (
    ALGORITHM_LABELS,
    ALGORITHMS,
    run_search,
)

__all__ = [
    "breadth_first_search",
    "depth_first_search",
    "dijkstra",
    "astar",
    "HEURISTIC_LABELS",
    "HEURISTICS",
    "get_heuristic",
    "ALGORITHM_LABELS",
    "ALGORITHMS",
    "run_search",
]
