"""Registry and dispatcher for maze generation methods."""

from __future__ import annotations

from collections.abc import Callable

from algomaze.algorithms.generation.dfs_backtracker import (
    generate_dfs_backtracker,
)
from algomaze.algorithms.generation.kruskal import generate_kruskal
from algomaze.algorithms.generation.prims import generate_prims
from algomaze.algorithms.generation.random_obstacles import (
    generate_random_obstacles,
)
from algomaze.core.metrics import GenerationResult

GeneratorFn = Callable[..., GenerationResult]

GENERATOR_LABELS: dict[str, str] = {
    "dfs_backtracker": "Depth-First Backtracking",
    "prims": "Randomised Prim's",
    "kruskal": "Randomised Kruskal's",
    "random_obstacles": "Random Obstacles",
}

GENERATORS: dict[str, GeneratorFn] = {
    "dfs_backtracker": generate_dfs_backtracker,
    "prims": generate_prims,
    "kruskal": generate_kruskal,
    "random_obstacles": generate_random_obstacles,
}


def generate_maze(
    method: str,
    width: int,
    height: int,
    *,
    seed: int | None = None,
    weighted: bool = False,
    density: float = 0.25,
    guaranteed_solvable: bool = True,
    record_events: bool = True,
) -> GenerationResult:
    """Generate a maze with the named method.

    Raises:
        ValueError: If ``method`` is unknown or the dimensions are invalid.
    """
    try:
        generator = GENERATORS[method]
    except KeyError as exc:
        raise ValueError(f"Unknown maze generator: {method!r}") from exc

    if method == "random_obstacles":
        return generator(
            width,
            height,
            seed=seed,
            weighted=weighted,
            density=density,
            guaranteed_solvable=guaranteed_solvable,
            record_events=record_events,
        )
    return generator(
        width,
        height,
        seed=seed,
        weighted=weighted,
        record_events=record_events,
    )
