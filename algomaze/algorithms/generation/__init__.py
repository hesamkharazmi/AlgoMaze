"""Maze generation algorithms (implemented from scratch)."""

from __future__ import annotations

from algomaze.algorithms.generation.dfs_backtracker import (
    generate_dfs_backtracker,
)
from algomaze.algorithms.generation.kruskal import generate_kruskal
from algomaze.algorithms.generation.prims import generate_prims
from algomaze.algorithms.generation.random_obstacles import (
    generate_random_obstacles,
)
from algomaze.algorithms.generation.registry import (
    GENERATOR_LABELS,
    GENERATORS,
    generate_maze,
)

__all__ = [
    "GENERATOR_LABELS",
    "GENERATORS",
    "generate_maze",
    "generate_dfs_backtracker",
    "generate_prims",
    "generate_kruskal",
    "generate_random_obstacles",
]
