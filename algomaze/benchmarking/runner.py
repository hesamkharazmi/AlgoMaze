"""Headless, reproducible experiment runner.

The GUI never executes algorithms on its render thread for benchmarking.
This module is a plain-Python entry point that can be called from the UI in a
worker thread, from ``experiments/`` scripts, or from tests.
"""

from __future__ import annotations

import datetime as _dt
import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace

from algomaze.algorithms.generation import generate_maze
from algomaze.algorithms.pathfinding import run_search
from algomaze.algorithms.sorting import (
    SORT_ALGORITHMS,
    SORT_LABELS,
    generate_values,
    run_sort,
)
from algomaze.algorithms.pathfinding import ALGORITHM_LABELS, ALGORITHM_LABELS as _AL
from algomaze.benchmarking.statistics import Summary, summarize
from algomaze.core.metrics import SearchResult, SortResult
from algomaze.utils.environment import environment_info
from algomaze.utils.timing import measure_peak_memory

ProgressFn = Callable[[float, str], None]


@dataclass(frozen=True, slots=True)
class BenchmarkConfig:
    """Independent variables and experiment size controls."""

    label: str = "quick"
    sizes: tuple[int, ...] = (21, 41)
    generators: tuple[str, ...] = (
        "dfs_backtracker",
        "prims",
        "random_obstacles",
    )
    densities: tuple[float, ...] = (0.2, 0.35)
    algorithms: tuple[str, ...] = ("bfs", "dfs", "dijkstra", "astar")
    heuristics: tuple[str, ...] = ("manhattan", "zero")
    weighted_modes: tuple[bool, ...] = (False,)
    trials: int = 2
    seed_base: int = 2026
    include_search: bool = True
    include_sorting: bool = True
    sort_sizes: tuple[int, ...] = (64, 128, 256)
    sort_distributions: tuple[str, ...] = (
        "random",
        "sorted",
        "reverse",
        "duplicates",
    )
    sort_algorithms: tuple[str, ...] = ("bubble", "insertion", "selection", "merge", "quick")
    obstacle_guaranteed: tuple[bool, ...] = (True,)

    def as_dict(self) -> dict[str, object]:
        payload = asdict(self)
        for key, value in payload.items():
            if isinstance(value, tuple):
                payload[key] = list(value)
        return payload


QUICK_CONFIG = BenchmarkConfig()

COMPREHENSIVE_CONFIG = BenchmarkConfig(
    label="comprehensive",
    sizes=(15, 31, 51, 101),
    generators=("dfs_backtracker", "prims", "kruskal", "random_obstacles"),
    densities=(0.1, 0.2, 0.3, 0.4),
    heuristics=("manhattan", "euclidean", "chebyshev", "zero"),
    weighted_modes=(False, True),
    trials=3,
    sort_sizes=(64, 128, 256, 512, 1024),
    obstacle_guaranteed=(True, False),
)


@dataclass(slots=True)
class SearchTrial:
    size: int
    generator: str
    density: float
    weighted: bool
    guaranteed: bool | None
    algorithm: str
    heuristic: str | None
    trial: int
    seed: int
    found: bool
    path_length: int | None
    path_cost: int | None
    expanded: int
    discovered: int
    max_frontier: int
    time_ns: int
    peak_memory_bytes: int


@dataclass(slots=True)
class SortTrial:
    algorithm: str
    size: int
    distribution: str
    trial: int
    seed: int
    time_ns: int
    peak_memory_bytes: int
    comparisons: int
    swaps: int
    writes: int
    sorted_ok: bool


@dataclass(slots=True)
class SearchGroup:
    size: int
    generator: str
    density: float
    weighted: bool
    guaranteed: bool | None
    algorithm: str
    heuristic: str | None
    runs: int
    successes: int
    success_rate: float
    time_ns: Summary
    peak_memory_bytes: Summary
    expanded: Summary
    discovered: Summary
    max_frontier: Summary
    path_length: Summary
    path_cost: Summary

    def as_dict(self) -> dict[str, object]:
        return {
            "size": self.size,
            "generator": self.generator,
            "density": self.density,
            "weighted": self.weighted,
            "guaranteed": self.guaranteed,
            "algorithm": self.algorithm,
            "heuristic": self.heuristic,
            "runs": self.runs,
            "successes": self.successes,
            "success_rate": self.success_rate,
            "time_ns": self.time_ns.as_dict(),
            "peak_memory_bytes": self.peak_memory_bytes.as_dict(),
            "expanded": self.expanded.as_dict(),
            "discovered": self.discovered.as_dict(),
            "max_frontier": self.max_frontier.as_dict(),
            "path_length": self.path_length.as_dict(),
            "path_cost": self.path_cost.as_dict(),
        }


@dataclass(slots=True)
class SortGroup:
    algorithm: str
    size: int
    distribution: str
    runs: int
    time_ns: Summary
    peak_memory_bytes: Summary
    comparisons: Summary
    swaps: Summary
    writes: Summary

    def as_dict(self) -> dict[str, object]:
        return {
            "algorithm": self.algorithm,
            "size": self.size,
            "distribution": self.distribution,
            "runs": self.runs,
            "time_ns": self.time_ns.as_dict(),
            "peak_memory_bytes": self.peak_memory_bytes.as_dict(),
            "comparisons": self.comparisons.as_dict(),
            "swaps": self.swaps.as_dict(),
            "writes": self.writes.as_dict(),
        }


@dataclass(slots=True)
class BenchmarkReport:
    label: str
    config: dict[str, object]
    environment: dict[str, object]
    created_utc: str
    duration_ns: int
    search_trials: list[SearchTrial] = field(default_factory=list)
    sort_trials: list[SortTrial] = field(default_factory=list)

    @property
    def search_groups(self) -> list[SearchGroup]:
        return summarize_search(self.search_trials)

    @property
    def sort_groups(self) -> list[SortGroup]:
        return summarize_sorting(self.sort_trials)


def _seed_for(base: int, size: int, trial: int, generator_index: int) -> int:
    """Stable seed formula independent of iteration order."""
    return base + size * 1009 + trial * 7919 + generator_index * 104729


def _search_run_count(config: BenchmarkConfig) -> int:
    count = 0
    for _size in config.sizes:
        for generator in config.generators:
            if generator == "random_obstacles":
                scenarios = len(config.densities) * len(config.obstacle_guaranteed)
                if False in config.obstacle_guaranteed:
                    scenarios += 1
            else:
                scenarios = 1
            per_scenario = 0
            for algorithm in config.algorithms:
                if algorithm == "astar":
                    per_scenario += len(config.heuristics)
                else:
                    per_scenario += 1
            count += (
                scenarios
                * len(config.weighted_modes)
                * config.trials
                * per_scenario
            )
    return count


def run_search_benchmark(
    config: BenchmarkConfig,
    *,
    progress: ProgressFn | None = None,
) -> tuple[list[SearchTrial], list[SearchGroup]]:
    """Run all search trials and return raw trials plus grouped summaries."""
    trials: list[SearchTrial] = []
    total = max(1, _search_run_count(config))
    completed = 0
    started = time.perf_counter_ns()

    for size in config.sizes:
        for generator_index, generator in enumerate(config.generators):
            if generator == "random_obstacles":
                scenarios: list[tuple[float, bool | None]] = []
                for density in config.densities:
                    for guaranteed in config.obstacle_guaranteed:
                        scenarios.append((density, guaranteed))
                if False in config.obstacle_guaranteed:
                    scenarios.append((0.45, False))
            else:
                scenarios = [(0.0, None)]

            for density, guaranteed in scenarios:
                for weighted in config.weighted_modes:
                    for trial in range(config.trials):
                        seed = _seed_for(
                            config.seed_base, size, trial, generator_index
                        )
                        generated = generate_maze(
                            generator,
                            size,
                            size,
                            seed=seed,
                            weighted=weighted,
                            density=density,
                            guaranteed_solvable=(
                                True if guaranteed is None else guaranteed
                            ),
                            record_events=False,
                        )
                        maze = generated.maze
                        for algorithm in config.algorithms:
                            heuristic_options = (
                                config.heuristics
                                if algorithm == "astar"
                                else (None,)
                            )
                            for heuristic in heuristic_options:
                                timing_result = run_search(
                                    algorithm,
                                    maze,
                                    heuristic=heuristic or "manhattan",
                                    record_events=False,
                                )
                                _, peak = measure_peak_memory(
                                    lambda: run_search(
                                        algorithm,
                                        maze,
                                        heuristic=heuristic or "manhattan",
                                        record_events=False,
                                    )
                                )
                                trials.append(
                                    SearchTrial(
                                        size=size,
                                        generator=generator,
                                        density=density,
                                        weighted=weighted,
                                        guaranteed=guaranteed,
                                        algorithm=algorithm,
                                        heuristic=heuristic,
                                        trial=trial,
                                        seed=seed,
                                        found=timing_result.found,
                                        path_length=(
                                            timing_result.path_length
                                            if timing_result.found
                                            else None
                                        ),
                                        path_cost=(
                                            timing_result.path_cost
                                            if timing_result.found
                                            else None
                                        ),
                                        expanded=timing_result.expanded,
                                        discovered=timing_result.discovered,
                                        max_frontier=timing_result.max_frontier,
                                        time_ns=timing_result.elapsed_ns,
                                        peak_memory_bytes=peak,
                                    )
                                )
                                completed += 1
                                if progress:
                                    progress(
                                        min(1.0, completed / total),
                                        f"{size}×{size} · {generator} · "
                                        f"{ALGORITHM_LABELS[algorithm]}"
                                        + (f" ({heuristic})" if heuristic else ""),
                                    )

    elapsed = time.perf_counter_ns() - started
    return trials, summarize_search(trials)


def summarize_search(trials: list[SearchTrial]) -> list[SearchGroup]:
    grouped: dict[tuple[object, ...], list[SearchTrial]] = defaultdict(list)
    for trial in trials:
        grouped[
            (
                trial.size,
                trial.generator,
                trial.density,
                trial.weighted,
                trial.guaranteed,
                trial.algorithm,
                trial.heuristic,
            )
        ].append(trial)

    groups: list[SearchGroup] = []
    for key, items in sorted(grouped.items(), key=lambda item: str(item[0])):
        size, generator, density, weighted, guaranteed, algorithm, heuristic = key
        successful = [item for item in items if item.found]
        groups.append(
            SearchGroup(
                size=size,  # type: ignore[arg-type]
                generator=generator,  # type: ignore[arg-type]
                density=density,  # type: ignore[arg-type]
                weighted=weighted,  # type: ignore[arg-type]
                guaranteed=guaranteed,  # type: ignore[arg-type]
                algorithm=algorithm,  # type: ignore[arg-type]
                heuristic=heuristic,  # type: ignore[arg-type]
                runs=len(items),
                successes=len(successful),
                success_rate=len(successful) / len(items) if items else 0.0,
                time_ns=summarize([float(item.time_ns) for item in items]),
                peak_memory_bytes=summarize(
                    [float(item.peak_memory_bytes) for item in items]
                ),
                expanded=summarize([float(item.expanded) for item in items]),
                discovered=summarize(
                    [float(item.discovered) for item in items]
                ),
                max_frontier=summarize(
                    [float(item.max_frontier) for item in items]
                ),
                path_length=summarize(
                    [float(item.path_length) for item in successful if item.path_length is not None]
                ),
                path_cost=summarize(
                    [float(item.path_cost) for item in successful if item.path_cost is not None]
                ),
            )
        )
    return groups


def run_sorting_benchmark(
    config: BenchmarkConfig,
    *,
    progress: ProgressFn | None = None,
) -> tuple[list[SortTrial], list[SortGroup]]:
    """Run sorting trials with timing and memory measured separately."""
    trials: list[SortTrial] = []
    total = max(
        1,
        len(config.sort_sizes)
        * len(config.sort_distributions)
        * len(config.sort_algorithms)
        * config.trials,
    )
    completed = 0

    for size in config.sort_sizes:
        for distribution in config.sort_distributions:
            for trial in range(config.trials):
                seed = config.seed_base + size * 17 + trial * 101
                values = generate_values(size, distribution, seed)
                for algorithm in config.sort_algorithms:
                    timing_result = run_sort(
                        algorithm, values, record_events=False
                    )
                    _, peak = measure_peak_memory(
                        lambda: run_sort(algorithm, values, record_events=False)
                    )
                    trials.append(
                        SortTrial(
                            algorithm=algorithm,
                            size=size,
                            distribution=distribution,
                            trial=trial,
                            seed=seed,
                            time_ns=timing_result.elapsed_ns,
                            peak_memory_bytes=peak,
                            comparisons=timing_result.comparisons,
                            swaps=timing_result.swaps,
                            writes=timing_result.writes,
                            sorted_ok=timing_result.is_sorted,
                        )
                    )
                    completed += 1
                    if progress:
                        progress(
                            min(1.0, completed / total),
                            f"Sorting · {SORT_LABELS[algorithm]} · n={size} · {distribution}",
                        )
    return trials, summarize_sorting(trials)


def summarize_sorting(trials: list[SortTrial]) -> list[SortGroup]:
    grouped: dict[tuple[str, int, str], list[SortTrial]] = defaultdict(list)
    for trial in trials:
        grouped[(trial.algorithm, trial.size, trial.distribution)].append(trial)
    groups: list[SortGroup] = []
    for (algorithm, size, distribution), items in sorted(grouped.items()):
        groups.append(
            SortGroup(
                algorithm=algorithm,
                size=size,
                distribution=distribution,
                runs=len(items),
                time_ns=summarize([float(item.time_ns) for item in items]),
                peak_memory_bytes=summarize(
                    [float(item.peak_memory_bytes) for item in items]
                ),
                comparisons=summarize(
                    [float(item.comparisons) for item in items]
                ),
                swaps=summarize([float(item.swaps) for item in items]),
                writes=summarize([float(item.writes) for item in items]),
            )
        )
    return groups


def run_benchmark(
    config: BenchmarkConfig | None = None,
    *,
    progress: ProgressFn | None = None,
) -> BenchmarkReport:
    """Execute the full experiment and return a serialisable report."""
    config = config or QUICK_CONFIG
    started = time.perf_counter_ns()
    search_trials: list[SearchTrial] = []
    sort_trials: list[SortTrial] = []

    if config.include_search:
        search_share = 0.55 if config.include_sorting else 1.0

        def search_progress(fraction: float, message: str) -> None:
            if progress:
                progress(fraction * search_share, message)

        search_trials, _ = run_search_benchmark(config, progress=search_progress)
    if config.include_sorting:
        sort_start = 0.55 if config.include_search else 0.0
        sort_share = 1.0 - sort_start

        def sort_progress(fraction: float, message: str) -> None:
            if progress:
                progress(sort_start + fraction * sort_share, message)

        sort_trials, _ = run_sorting_benchmark(config, progress=sort_progress)

    return BenchmarkReport(
        label=config.label,
        config=config.as_dict(),
        environment=environment_info(),
        created_utc=_dt.datetime.now(_dt.timezone.utc).isoformat(),
        duration_ns=time.perf_counter_ns() - started,
        search_trials=search_trials,
        sort_trials=sort_trials,
    )
