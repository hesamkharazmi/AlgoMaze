"""Publication-quality Matplotlib figures generated from benchmark data."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import FuncFormatter

from algomaze.benchmarking.runner import (
    BenchmarkReport,
    SearchGroup,
    SortGroup,
)
from algomaze.ui.theme import ALGORITHM_COLORS, FONT_DIR

ALGORITHM_NAMES = {
    "bfs": "BFS",
    "dfs": "DFS",
    "dijkstra": "Dijkstra",
    "astar": "A*",
    "bubble": "Bubble",
    "insertion": "Insertion",
    "selection": "Selection",
    "merge": "Merge",
    "quick": "Quick",
}

HEURISTIC_NAMES = {
    "manhattan": "Manhattan",
    "euclidean": "Euclidean",
    "chebyshev": "Chebyshev",
    "zero": "Zero (Dijkstra)",
}

GENERATOR_NAMES = {
    "dfs_backtracker": "DFS backtracking",
    "prims": "Randomised Prim",
    "kruskal": "Randomised Kruskal",
    "random_obstacles": "Random obstacles",
}


def configure_style() -> None:
    """Apply the AlgoMaze chart style and register Inter."""
    for path in FONT_DIR.glob("Inter-*.ttf"):
        try:
            font_manager.fontManager.addfont(str(path))
        except (OSError, RuntimeError):
            pass
    plt.rcParams.update(
        {
            "font.family": "Inter, DejaVu Sans, sans-serif",
            "font.size": 9,
            "axes.titlesize": 11,
            "axes.titleweight": "semibold",
            "axes.labelsize": 9,
            "axes.edgecolor": "#9aa3b2",
            "axes.linewidth": 0.8,
            "axes.grid": True,
            "grid.color": "#e4e7ec",
            "grid.linewidth": 0.6,
            "grid.alpha": 0.7,
            "legend.frameon": False,
            "legend.fontsize": 8,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "savefig.bbox": "tight",
            "svg.fonttype": "path",
        }
    )


def _finish(figure: plt.Figure, output_dir: Path, name: str) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    png = output_dir / f"{name}.png"
    svg = output_dir / f"{name}.svg"
    figure.savefig(png, dpi=220)
    figure.savefig(svg)
    plt.close(figure)
    return png, svg


def _algorithm_label(group: SearchGroup) -> str:
    base = ALGORITHM_NAMES.get(group.algorithm, group.algorithm)
    if group.algorithm == "astar" and group.heuristic:
        base += f" ({HEURISTIC_NAMES.get(group.heuristic, group.heuristic)})"
    return base


def _color(algorithm: str, heuristic: str | None = None) -> str:
    base = ALGORITHM_COLORS.get(algorithm, "#6b7280")
    if algorithm == "astar" and heuristic and heuristic != "manhattan":
        tints = {
            "euclidean": "#E8A45C",
            "chebyshev": "#EFBF7A",
            "zero": "#B98A5A",
        }
        return tints.get(heuristic, base)
    return base


def _ms(value: float) -> float:
    return value / 1_000_000


def _kib(value: float) -> float:
    return value / 1024


def _filter_groups(
    groups: list[SearchGroup],
    *,
    generator: str | None = None,
    weighted: bool | None = None,
    density: float | None = None,
    size: int | None = None,
    heuristic: str | None = "manhattan",
    guaranteed: bool | None = True,
) -> list[SearchGroup]:
    result = []
    for group in groups:
        if generator is not None and group.generator != generator:
            continue
        if weighted is not None and group.weighted != weighted:
            continue
        if density is not None and abs(group.density - density) > 1e-9:
            continue
        if size is not None and group.size != size:
            continue
        if guaranteed is not None and group.guaranteed is not None and group.guaranteed is not guaranteed:
            continue
        if group.algorithm == "astar":
            if heuristic is not None and group.heuristic != heuristic:
                continue
        result.append(group)
    return result


def _choose_generator(groups: list[SearchGroup]) -> str:
    counts: dict[str, int] = defaultdict(int)
    for group in groups:
        counts[group.generator] += 1
    for preferred in ("dfs_backtracker", "prims", "kruskal", "random_obstacles"):
        if counts.get(preferred):
            return preferred
    return next(iter(counts), "dfs_backtracker")


def _line_by_algorithm(
    groups: list[SearchGroup],
    value,
    ylabel: str,
    title: str,
    subtitle: str,
    output_dir: Path,
    name: str,
    *,
    yscale: str = "linear",
) -> tuple[Path, Path] | None:
    series: dict[str, list[SearchGroup]] = defaultdict(list)
    for group in groups:
        series[_algorithm_label(group)].append(group)
    if not series:
        return None
    figure, axis = plt.subplots(figsize=(6.4, 3.8))
    for label, items in sorted(series.items()):
        items = sorted(items, key=lambda item: item.size)
        xs = [item.size for item in items]
        ys = [value(item) for item in items]
        errors = []
        for item in items:
            if name.startswith("runtime"):
                errors.append(item.time_ns.stdev / 1_000_000)
            elif name.startswith("memory"):
                errors.append(item.peak_memory_bytes.stdev / 1024)
            elif name.startswith("expanded"):
                errors.append(item.expanded.stdev)
            else:
                errors.append(0.0)
        algorithm = items[0].algorithm
        color = _color(algorithm, items[0].heuristic)
        axis.errorbar(
            xs,
            ys,
            yerr=errors,
            marker="o",
            markersize=4,
            linewidth=1.6,
            capsize=2.5,
            color=color,
            label=label,
        )
    axis.set_xlabel("Maze side length (cells per side)")
    axis.set_ylabel(ylabel)
    axis.set_title(title, loc="left", pad=18)
    axis.text(
        0,
        1.01,
        subtitle,
        transform=axis.transAxes,
        fontsize=8,
        color="#5f6673",
        va="bottom",
    )
    axis.set_yscale(yscale)
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(ncol=2, loc="upper left")
    figure.tight_layout()
    return _finish(figure, output_dir, name)


def _bar_by_algorithm(
    groups: list[SearchGroup],
    value,
    ylabel: str,
    title: str,
    subtitle: str,
    output_dir: Path,
    name: str,
) -> tuple[Path, Path] | None:
    if not groups:
        return None
    labels = [_algorithm_label(group) for group in groups]
    values = [value(group) for group in groups]
    colors = [_color(group.algorithm, group.heuristic) for group in groups]
    figure, axis = plt.subplots(figsize=(6.4, 3.6))
    bars = axis.bar(range(len(groups)), values, color=colors, width=0.62)
    axis.set_xticks(range(len(groups)))
    axis.set_xticklabels(labels, rotation=20 if len(groups) > 6 else 0, ha="right" if len(groups) > 6 else "center")
    axis.set_ylabel(ylabel)
    axis.set_title(title, loc="left", pad=18)
    axis.text(
        0,
        1.01,
        subtitle,
        transform=axis.transAxes,
        fontsize=8,
        color="#5f6673",
        va="bottom",
    )
    axis.spines[["top", "right"]].set_visible(False)
    axis.bar_label(bars, fmt="%.1f", fontsize=7, padding=2)
    figure.tight_layout()
    return _finish(figure, output_dir, name)


def chart_runtime_vs_size(
    report: BenchmarkReport, output_dir: Path
) -> tuple[Path, Path] | None:
    groups = _filter_groups(
        report.search_groups,
        generator=_choose_generator(report.search_groups),
        weighted=False,
        density=0.0,
    )
    return _line_by_algorithm(
        groups,
        lambda group: _ms(group.time_ns.mean),
        "Mean runtime (ms)",
        "Search runtime versus maze size",
        "DFS backtracking mazes, unweighted, A* uses Manhattan; error bars are ±1 SD.",
        output_dir,
        "runtime_vs_size",
    )


def chart_expanded_vs_size(
    report: BenchmarkReport, output_dir: Path
) -> tuple[Path, Path] | None:
    groups = _filter_groups(
        report.search_groups,
        generator=_choose_generator(report.search_groups),
        weighted=False,
        density=0.0,
    )
    return _line_by_algorithm(
        groups,
        lambda group: group.expanded.mean,
        "Mean expanded nodes",
        "Expanded nodes versus maze size",
        "DFS backtracking mazes, unweighted; one point per algorithm and size.",
        output_dir,
        "expanded_vs_size",
    )


def chart_memory_vs_size(
    report: BenchmarkReport, output_dir: Path
) -> tuple[Path, Path] | None:
    groups = _filter_groups(
        report.search_groups,
        generator=_choose_generator(report.search_groups),
        weighted=False,
        density=0.0,
    )
    return _line_by_algorithm(
        groups,
        lambda group: _kib(group.peak_memory_bytes.mean),
        "Peak traced memory (KiB)",
        "Traced memory versus maze size",
        "DFS backtracking mazes, unweighted; tracemalloc in separate runs; excludes C allocations.",
        output_dir,
        "memory_vs_size",
    )


def chart_performance_vs_density(
    report: BenchmarkReport, output_dir: Path
) -> tuple[Path, Path] | None:
    groups = report.search_groups
    if not any(group.generator == "random_obstacles" for group in groups):
        return None
    sizes = [group.size for group in groups if group.generator == "random_obstacles"]
    size = max(sizes)
    filtered = _filter_groups(
        groups,
        generator="random_obstacles",
        weighted=False,
        size=size,
        guaranteed=True,
    )
    series: dict[str, list[SearchGroup]] = defaultdict(list)
    for group in filtered:
        series[_algorithm_label(group)].append(group)
    if not series:
        return None
    figure, axis = plt.subplots(figsize=(6.4, 3.8))
    for label, items in sorted(series.items()):
        items = sorted(items, key=lambda item: item.density)
        axis.plot(
            [item.density * 100 for item in items],
            [_ms(item.time_ns.mean) for item in items],
            marker="o",
            markersize=4,
            linewidth=1.6,
            color=_color(items[0].algorithm, items[0].heuristic),
            label=label,
        )
    axis.set_xlabel("Obstacle density (%)")
    axis.set_ylabel("Mean runtime (ms)")
    axis.set_title("Runtime sensitivity to obstacle density", loc="left", pad=18)
    axis.text(
        0,
        1.01,
        f"Random obstacle fields, {size}×{size}, guaranteed solvable, unweighted.",
        transform=axis.transAxes,
        fontsize=8,
        color="#5f6673",
        va="bottom",
    )
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(ncol=2)
    figure.tight_layout()
    return _finish(figure, output_dir, "performance_vs_density")


def chart_path_length(
    report: BenchmarkReport, output_dir: Path
) -> tuple[Path, Path] | None:
    groups = report.search_groups
    obstacle_sizes = [
        group.size for group in groups if group.generator == "random_obstacles"
    ]
    if not obstacle_sizes:
        return None
    size = max(obstacle_sizes)
    densities = sorted(
        group.density
        for group in groups
        if group.generator == "random_obstacles"
        and group.size == size
        and group.weighted is False
        and group.guaranteed is True
    )
    density = densities[len(densities) // 2] if densities else 0.2
    filtered = _filter_groups(
        groups,
        generator="random_obstacles",
        weighted=False,
        density=density,
        size=size,
        guaranteed=True,
    )
    return _bar_by_algorithm(
        filtered,
        lambda group: group.path_length.mean,
        "Mean path length (moves)",
        "Path length on identical obstacle fields",
        f"{size}×{size}, density {density:.0%}, unweighted, successful runs only.",
        output_dir,
        "path_length_comparison",
    )


def chart_path_cost(
    report: BenchmarkReport, output_dir: Path
) -> tuple[Path, Path] | None:
    groups = report.search_groups
    weighted = [group for group in groups if group.weighted]
    if not weighted:
        return None
    size = max(group.size for group in weighted)
    density = 0.2
    filtered = _filter_groups(
        weighted,
        size=size,
        generator="random_obstacles",
        weighted=True,
        guaranteed=True,
        density=density,
    )
    if not filtered:
        filtered = _filter_groups(
            weighted, size=size, weighted=True, guaranteed=True
        )
    if not filtered:
        return None
    return _bar_by_algorithm(
        filtered,
        lambda group: group.path_cost.mean,
        "Mean path cost (weight units)",
        "Weighted path cost comparison",
        f"{size}×{size}, density {density:.0%}, weighted, guaranteed; cost excludes the start cell.",
        output_dir,
        "path_cost_comparison",
    )


def chart_astar_heuristics(
    report: BenchmarkReport, output_dir: Path
) -> list[tuple[Path, Path]]:
    groups = report.search_groups
    astar = [group for group in groups if group.algorithm == "astar"]
    if not astar:
        return []
    size = max(group.size for group in astar)
    generator = _choose_generator(groups)
    filtered = [
        group
        for group in astar
        if group.size == size
        and group.generator == generator
        and group.weighted is False
        and (group.guaranteed is True or group.guaranteed is None)
    ]
    if not filtered:
        return []
    labels = [HEURISTIC_NAMES.get(group.heuristic or "", group.heuristic or "") for group in filtered]
    colors = [_color("astar", group.heuristic) for group in filtered]
    outputs: list[tuple[Path, Path]] = []

    for metric, ylabel, title, filename in (
        (lambda group: group.expanded.mean, "Mean expanded nodes", "A* expansion by heuristic", "astar_heuristic_expanded"),
        (lambda group: _ms(group.time_ns.mean), "Mean runtime (ms)", "A* runtime by heuristic", "astar_heuristic_runtime"),
    ):
        figure, axis = plt.subplots(figsize=(6.0, 3.4))
        bars = axis.bar(range(len(filtered)), [metric(group) for group in filtered], color=colors, width=0.6)
        axis.set_xticks(range(len(filtered)))
        axis.set_xticklabels(labels)
        axis.set_ylabel(ylabel)
        axis.set_title(title, loc="left", pad=18)
        axis.text(
            0,
            1.01,
            f"{GENERATOR_NAMES.get(generator, generator.replace('_', ' '))}, {size}×{size}, unweighted; identical maze instances.",
            transform=axis.transAxes,
            fontsize=8,
            color="#5f6673",
            va="bottom",
        )
        axis.spines[["top", "right"]].set_visible(False)
        axis.bar_label(bars, fmt="%.1f", fontsize=7, padding=2)
        figure.tight_layout()
        outputs.append(_finish(figure, output_dir, filename))
    return outputs


def chart_success_rate(
    report: BenchmarkReport, output_dir: Path
) -> tuple[Path, Path] | None:
    groups = [
        group
        for group in report.search_groups
        if group.generator == "random_obstacles"
    ]
    if not groups:
        return None
    sizes = sorted({group.size for group in groups})
    size = sizes[-1]
    candidates = [
        group
        for group in groups
        if group.size == size
        and group.weighted is False
        and group.guaranteed is not None
    ]
    # Reachability is a property of the maze, so every search algorithm has the
    # same success curve.  Plot one representative to keep the legend readable.
    representative = next(
        (group.algorithm for group in candidates if group.algorithm == "bfs"),
        candidates[0].algorithm if candidates else "bfs",
    )
    filtered = [group for group in candidates if group.algorithm == representative]
    if not filtered:
        return None
    series: dict[str, list[SearchGroup]] = defaultdict(list)
    for group in filtered:
        label = "Unrestricted" if group.guaranteed is False else "Guaranteed"
        series[label].append(group)
    figure, axis = plt.subplots(figsize=(6.4, 3.6))
    for label, items in sorted(series.items()):
        items = sorted(items, key=lambda item: item.density)
        axis.plot(
            [item.density * 100 for item in items],
            [item.success_rate * 100 for item in items],
            marker="o",
            markersize=4,
            linewidth=1.5,
            color=_color(representative, None),
            linestyle="--" if label == "Unrestricted" else "-",
            label=label,
        )
    axis.set_xlabel("Obstacle density (%)")
    axis.set_ylabel("Success rate (%)")
    axis.set_ylim(-2, 102)
    axis.set_title("Search success rate under obstacle density", loc="left", pad=18)
    axis.text(
        0,
        1.01,
        f"{size}×{size}, unweighted; reachability is a maze property, so one "
        "algorithm is shown.",
        transform=axis.transAxes,
        fontsize=8,
        color="#5f6673",
        va="bottom",
    )
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(ncol=2, fontsize=7)
    figure.tight_layout()
    return _finish(figure, output_dir, "success_rate_vs_density")


def chart_sorting_runtime(
    report: BenchmarkReport, output_dir: Path
) -> tuple[Path, Path] | None:
    groups = [
        group
        for group in report.sort_groups
        if group.distribution == "random"
    ]
    if not groups:
        return None
    series: dict[str, list[SortGroup]] = defaultdict(list)
    for group in groups:
        series[ALGORITHM_NAMES.get(group.algorithm, group.algorithm)].append(group)
    figure, axis = plt.subplots(figsize=(6.4, 3.8))
    for label, items in sorted(series.items()):
        items = sorted(items, key=lambda item: item.size)
        axis.plot(
            [item.size for item in items],
            [_ms(item.time_ns.mean) for item in items],
            marker="o",
            markersize=4,
            linewidth=1.6,
            color=ALGORITHM_COLORS.get(items[0].algorithm, "#6b7280"),
            label=label,
        )
    axis.set_xlabel("Array size (elements)")
    axis.set_ylabel("Mean runtime (ms)")
    axis.set_title("Sorting runtime versus array size", loc="left", pad=18)
    axis.text(
        0,
        1.01,
        "Random input; error bars omitted for readability. See CSV for SD.",
        transform=axis.transAxes,
        fontsize=8,
        color="#5f6673",
        va="bottom",
    )
    axis.set_yscale("log")
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(ncol=2)
    figure.tight_layout()
    return _finish(figure, output_dir, "sorting_runtime_vs_size")


def chart_sorting_comparisons(
    report: BenchmarkReport, output_dir: Path
) -> tuple[Path, Path] | None:
    groups = [
        group
        for group in report.sort_groups
        if group.distribution == "random"
    ]
    if not groups:
        return None
    series: dict[str, list[SortGroup]] = defaultdict(list)
    for group in groups:
        series[ALGORITHM_NAMES.get(group.algorithm, group.algorithm)].append(group)
    figure, axis = plt.subplots(figsize=(6.4, 3.8))
    for label, items in sorted(series.items()):
        items = sorted(items, key=lambda item: item.size)
        axis.plot(
            [item.size for item in items],
            [item.comparisons.mean for item in items],
            marker="o",
            markersize=4,
            linewidth=1.6,
            color=ALGORITHM_COLORS.get(items[0].algorithm, "#6b7280"),
            label=label,
        )
    axis.set_xlabel("Array size (elements)")
    axis.set_ylabel("Mean comparisons")
    axis.set_title("Comparisons versus array size", loc="left", pad=18)
    axis.text(
        0,
        1.01,
        "Random input. Merge sort's writes, not swaps, are its main cost.",
        transform=axis.transAxes,
        fontsize=8,
        color="#5f6673",
        va="bottom",
    )
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(ncol=2)
    figure.tight_layout()
    return _finish(figure, output_dir, "sorting_comparisons_vs_size")


def chart_theoretical_growth(
    report: BenchmarkReport, output_dir: Path
) -> tuple[Path, Path] | None:
    groups = _filter_groups(
        report.search_groups,
        generator=_choose_generator(report.search_groups),
        weighted=False,
        density=0.0,
    )
    bfs = [group for group in groups if group.algorithm == "bfs"]
    if len(bfs) < 2:
        return None
    bfs = sorted(bfs, key=lambda group: group.size)
    cells = [group.size * group.size for group in bfs]
    measured = [_ms(group.time_ns.mean) for group in bfs]
    figure, axis = plt.subplots(figsize=(6.4, 3.8))
    axis.plot(cells, measured, marker="o", linewidth=1.8, color=ALGORITHM_COLORS["bfs"], label="BFS measured")
    scale_linear = measured[-1] / cells[-1]
    scale_nlog = measured[-1] / (cells[-1] * max(1.0, __import__("math").log2(cells[-1])))
    axis.plot(cells, [scale_linear * cell for cell in cells], linestyle="--", linewidth=1.2, color="#9aa3b2", label="Reference: c·V")
    axis.plot(
        cells,
        [scale_nlog * cell * max(1.0, __import__("math").log2(cell)) for cell in cells],
        linestyle=":",
        linewidth=1.4,
        color="#5f6673",
        label="Reference: c·V log V",
    )
    axis.set_xlabel("Number of cells V")
    axis.set_ylabel("Mean runtime (ms)")
    axis.set_title("Empirical growth versus reference curves", loc="left", pad=18)
    axis.text(
        0,
        1.01,
        "Reference curves are scaled to the final point; this is a visual check, not proof.",
        transform=axis.transAxes,
        fontsize=8,
        color="#5f6673",
        va="bottom",
    )
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend()
    figure.tight_layout()
    return _finish(figure, output_dir, "empirical_vs_theoretical")


def generate_all_charts(
    report: BenchmarkReport, output_dir: str | Path
) -> dict[str, tuple[Path, Path]]:
    """Generate every chart that the report's data supports."""
    configure_style()
    output = Path(output_dir)
    charts: dict[str, tuple[Path, Path]] = {}
    single = {
        "runtime_vs_size": chart_runtime_vs_size,
        "expanded_vs_size": chart_expanded_vs_size,
        "memory_vs_size": chart_memory_vs_size,
        "performance_vs_density": chart_performance_vs_density,
        "path_length_comparison": chart_path_length,
        "path_cost_comparison": chart_path_cost,
        "success_rate_vs_density": chart_success_rate,
        "sorting_runtime_vs_size": chart_sorting_runtime,
        "sorting_comparisons_vs_size": chart_sorting_comparisons,
        "empirical_vs_theoretical": chart_theoretical_growth,
    }
    for name, function in single.items():
        result = function(report, output)
        if result is not None:
            charts[name] = result
    for result in chart_astar_heuristics(report, output):
        charts[result[0].stem] = result
    return charts
