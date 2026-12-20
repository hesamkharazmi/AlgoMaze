"""Publish the latest comprehensive benchmark as stable docs and tables.

Run after ``experiments/run_benchmark.py --mode comprehensive``:

    .venv/bin/python tools/publish_results.py

It copies the raw report and charts to stable locations and generates
``docs/BENCHMARK_RESULTS.md`` from the measured JSON.  No number in the
generated document is hand-written.
"""

from __future__ import annotations

import json
import shutil
import statistics
import sys
from collections import defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
RUNS = PROJECT_ROOT / "results" / "runs"
STABLE = PROJECT_ROOT / "results" / "comprehensive"
CHARTS = PROJECT_ROOT / "docs" / "assets" / "charts"
DOC = PROJECT_ROOT / "docs" / "BENCHMARK_RESULTS.md"


def find_report() -> Path:
    candidates = sorted(RUNS.glob("comprehensive-*.json"))
    if not candidates:
        raise SystemExit(
            "No comprehensive report found. Run "
            "`python experiments/run_benchmark.py --mode comprehensive` first."
        )
    return candidates[-1]


def median(values: list[float]) -> float:
    return statistics.median(values) if values else 0.0


def mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def filtered(trials, **criteria):
    return [
        trial
        for trial in trials
        if all(getattr(trial, field) == value for field, value in criteria.items())
    ]


def median_time(trials, **criteria):
    items = filtered(trials, **criteria)
    return median([float(item.time_ns) for item in items]) if items else None


def mean_value(trials, field: str, **criteria):
    items = filtered(trials, **criteria)
    return mean([getattr(item, field) for item in items]) if items else None


def growth_range(values: list[float]) -> str:
    if not values:
        return "—"
    low, high = min(values), max(values)
    return f"{low:.0f}–{high:.0f}×"


def ms(nanoseconds: float) -> str:
    if nanoseconds < 1_000_000:
        return f"{nanoseconds / 1_000:.1f} µs"
    return f"{nanoseconds / 1_000_000:.2f} ms"


def duration(nanoseconds: float) -> str:
    seconds = nanoseconds / 1_000_000_000
    if seconds >= 60:
        return f"{seconds / 60:.1f} min"
    return ms(nanoseconds)


def percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def fmt_ms(value) -> str:
    return ms(value) if value is not None else "—"


def fmt_num(value, digits: int = 1) -> str:
    return f"{value:,.{digits}f}" if value is not None else "—"


def fmt_ratio(value) -> str:
    return percent(value - 1) if value else "—"


def range_ms(values: list[float]) -> str:
    if not values:
        return "—"
    return f"{ms(min(values))}–{ms(max(values))}"


def table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |"]
    lines.append("|" + "|".join("---" for _ in headers) + "|")
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def copy_assets(report_path: Path) -> dict[str, Path]:
    STABLE.mkdir(parents=True, exist_ok=True)
    CHARTS.mkdir(parents=True, exist_ok=True)
    stamp = report_path.stem
    shutil.copy2(report_path, STABLE / "benchmark.json")
    csv_path = report_path.with_suffix(".csv")
    summary_path = report_path.with_name(f"{stamp}-summary.csv")
    if csv_path.exists():
        shutil.copy2(csv_path, STABLE / "trials.csv")
    if summary_path.exists():
        shutil.copy2(summary_path, STABLE / "summary.csv")

    return rebuild_charts(report_path)


def rebuild_charts(report_path: Path) -> dict[str, Path]:
    """Redraw every chart from the stored JSON so docs and code stay aligned."""
    from algomaze.benchmarking.charts import generate_all_charts
    from algomaze.benchmarking.runner import (
        BenchmarkReport,
        SearchTrial,
        SortTrial,
    )

    payload = json.loads(report_path.read_text())
    report = BenchmarkReport(
        label=payload["label"],
        config=payload["config"],
        environment=payload["environment"],
        created_utc=payload["created_utc"],
        duration_ns=payload["duration_ns"],
        search_trials=[SearchTrial(**trial) for trial in payload["search_trials"]],
        sort_trials=[SortTrial(**trial) for trial in payload["sort_trials"]],
    )
    generated = generate_all_charts(report, CHARTS)
    return {name: paths[0] for name, paths in generated.items()}


def aggregate(trials, key_fields):
    groups: dict[tuple, list] = defaultdict(list)
    for trial in trials:
        key = tuple(getattr(trial, field) for field in key_fields)
        groups[key].append(trial)
    return groups


def search_table(trials) -> str:
    selected = [
        trial
        for trial in trials
        if trial.generator == "dfs_backtracker"
        and trial.weighted is False
        and trial.guaranteed is None
        and (trial.algorithm != "astar" or trial.heuristic == "manhattan")
    ]
    groups = aggregate(selected, ("size", "algorithm"))
    labels = {"bfs": "BFS", "dfs": "DFS", "dijkstra": "Dijkstra", "astar": "A* (Manhattan)"}
    rows = []
    for (size, algorithm), items in sorted(groups.items()):
        found = [item for item in items if item.found]
        rows.append(
            [
                f"{size}×{size}",
                labels.get(algorithm, algorithm),
                ms(median([item.time_ns for item in items])),
                f"{mean([item.expanded for item in items]):,.0f}",
                f"{mean([item.path_length for item in found if item.path_length is not None]):.1f}"
                if found
                else "—",
                percent(len(found) / len(items)),
            ]
        )
    return table(
        ["Maze", "Algorithm", "Median time", "Mean expanded", "Mean path length", "Success"],
        rows,
    )


def weighted_table(trials) -> str:
    selected = [
        trial
        for trial in trials
        if trial.size == 51
        and trial.generator == "random_obstacles"
        and trial.guaranteed is True
        and abs(trial.density - 0.2) < 1e-9
        and trial.algorithm in {"bfs", "dijkstra"}
    ]
    groups = aggregate(selected, ("algorithm", "weighted"))
    rows = []
    for (algorithm, weighted), items in sorted(groups.items()):
        found = [item for item in items if item.found]
        rows.append(
            [
                algorithm.upper() if algorithm == "bfs" else "Dijkstra",
                "weighted" if weighted else "unweighted",
                ms(median([item.time_ns for item in items])),
                f"{mean([item.path_length for item in found if item.path_length is not None]):.1f}"
                if found
                else "—",
                f"{mean([item.path_cost for item in found if item.path_cost is not None]):.1f}"
                if found
                else "—",
            ]
        )
    return table(
        ["Algorithm", "Mode", "Median time", "Mean moves", "Mean cost"],
        rows,
    )


def obstacle_table(trials) -> str:
    selected = [
        trial
        for trial in trials
        if trial.size == 51
        and trial.generator == "random_obstacles"
        and trial.weighted is False
        and trial.algorithm == "bfs"
    ]
    groups = aggregate(selected, ("density", "guaranteed"))
    rows = []
    for (density, guaranteed), items in sorted(groups.items()):
        found = [item for item in items if item.found]
        rows.append(
            [
                f"{density:.2f}",
                "guaranteed" if guaranteed else ("unrestricted" if guaranteed is False else "—"),
                ms(median([item.time_ns for item in items])),
                f"{mean([item.expanded for item in items]):,.0f}",
                percent(len(found) / len(items)),
            ]
        )
    return table(
        ["Density", "Mode", "Median time", "Mean expanded", "Success"],
        rows,
    )


def heuristic_table(trials) -> str:
    selected = [
        trial
        for trial in trials
        if trial.size == 51
        and trial.generator == "dfs_backtracker"
        and trial.weighted is False
        and trial.algorithm == "astar"
        and trial.guaranteed is None
    ]
    groups = aggregate(selected, ("heuristic",))
    rows = []
    for (heuristic,), items in sorted(groups.items()):
        rows.append(
            [
                heuristic,
                ms(median([item.time_ns for item in items])),
                f"{mean([item.expanded for item in items]):,.0f}",
                f"{mean([item.max_frontier for item in items]):,.0f}",
            ]
        )
    return table(
        ["Heuristic", "Median time", "Mean expanded", "Mean max frontier"],
        rows,
    )


def sorting_table(trials) -> str:
    selected = [trial for trial in trials if trial.distribution == "random"]
    groups = aggregate(selected, ("size", "algorithm"))
    rows = []
    for (size, algorithm), items in sorted(groups.items()):
        rows.append(
            [
                str(size),
                algorithm,
                ms(median([item.time_ns for item in items])),
                f"{mean([item.comparisons for item in items]):,.0f}",
                f"{mean([item.swaps for item in items]):,.0f}",
                f"{mean([item.writes for item in items]):,.0f}",
            ]
        )
    return table(
        [
            "n",
            "Algorithm",
            "Median time",
            "Mean comparisons",
            "Mean swaps",
            "Mean writes",
        ],
        rows,
    )


def distribution_table(trials) -> str:
    selected = [trial for trial in trials if trial.size == 512]
    groups = aggregate(selected, ("distribution", "algorithm"))
    rows = []
    for (distribution, algorithm), items in sorted(groups.items()):
        rows.append(
            [
                distribution.replace("_", " "),
                algorithm,
                ms(median([item.time_ns for item in items])),
                f"{mean([item.comparisons for item in items]):,.0f}",
            ]
        )
    return table(
        ["Distribution", "Algorithm", "Median time (n=512)", "Mean comparisons"],
        rows,
    )


def build_markdown(report: dict, report_path: Path, charts: dict[str, Path]) -> str:
    from types import SimpleNamespace

    environment = report["environment"]
    config = report["config"]
    search_trials = [SimpleNamespace(**trial) for trial in report["search_trials"]]
    sort_trials = [SimpleNamespace(**trial) for trial in report["sort_trials"]]

    dfs51 = dict(
        size=51, generator="dfs_backtracker", weighted=False, guaranteed=None
    )
    dfs101 = dict(
        size=101, generator="dfs_backtracker", weighted=False, guaranteed=None
    )
    weighted_obstacles = dict(
        size=51,
        generator="random_obstacles",
        guaranteed=True,
        density=0.2,
        weighted=True,
    )

    bfs51 = median_time(search_trials, algorithm="bfs", **dfs51)
    astar51 = median_time(
        search_trials, algorithm="astar", heuristic="manhattan", **dfs51
    )
    dijkstra51 = median_time(search_trials, algorithm="dijkstra", **dfs51)
    bfs_exp51 = mean_value(search_trials, "expanded", algorithm="bfs", **dfs51)
    astar_exp51 = mean_value(
        search_trials, "expanded", algorithm="astar", heuristic="manhattan", **dfs51
    )
    bfs101 = median_time(search_trials, algorithm="bfs", **dfs101)
    astar101 = median_time(
        search_trials, algorithm="astar", heuristic="manhattan", **dfs101
    )
    dijkstra101 = median_time(search_trials, algorithm="dijkstra", **dfs101)

    bfs_moves = mean_value(
        search_trials, "path_length", algorithm="bfs", **weighted_obstacles
    )
    bfs_cost = mean_value(
        search_trials, "path_cost", algorithm="bfs", **weighted_obstacles
    )
    dijkstra_moves = mean_value(
        search_trials, "path_length", algorithm="dijkstra", **weighted_obstacles
    )
    dijkstra_cost = mean_value(
        search_trials, "path_cost", algorithm="dijkstra", **weighted_obstacles
    )

    sorted512 = dict(size=512, distribution="sorted")
    bubble_sorted = median_time(sort_trials, algorithm="bubble", **sorted512)
    insertion_sorted = median_time(
        sort_trials, algorithm="insertion", **sorted512
    )
    quick_sorted = median_time(sort_trials, algorithm="quick", **sorted512)
    quick_sorted_cmp = mean_value(
        sort_trials, "comparisons", algorithm="quick", **sorted512
    )
    quick_reverse = median_time(
        sort_trials, size=512, distribution="reverse", algorithm="quick"
    )
    worst_distinct_cmp = sorted512["size"] * (sorted512["size"] - 1) // 2
    selection_times = [
        value
        for value in (
            median_time(
                sort_trials,
                size=512,
                distribution=distribution,
                algorithm="selection",
            )
            for distribution in ("random", "sorted", "reverse", "duplicates")
        )
        if value is not None
    ]

    random_sort = [
        trial
        for trial in sort_trials
        if trial.distribution == "random" and trial.size == 1024
    ]
    fastest_sort = None
    for algorithm in {trial.algorithm for trial in random_sort}:
        samples = [
            float(trial.time_ns)
            for trial in random_sort
            if trial.algorithm == algorithm
        ]
        value = median(samples)
        if fastest_sort is None or value < fastest_sort[1]:
            fastest_sort = (algorithm, value)

    quadratic_growth = []
    nlogn_growth = []
    for algorithm in ("bubble", "insertion", "selection", "quick", "merge"):
        small = median_time(
            sort_trials, size=64, distribution="random", algorithm=algorithm
        )
        large = median_time(
            sort_trials, size=1024, distribution="random", algorithm=algorithm
        )
        if small and large:
            ratio = large / small
            if algorithm in {"bubble", "insertion", "selection"}:
                quadratic_growth.append(ratio)
            else:
                nlogn_growth.append(ratio)

    manhattan51 = mean_value(
        search_trials, "expanded", algorithm="astar", heuristic="manhattan", **dfs51
    )
    zero51 = mean_value(
        search_trials, "expanded", algorithm="astar", heuristic="zero", **dfs51
    )
    manhattan101 = mean_value(
        search_trials, "expanded", algorithm="astar", heuristic="manhattan", **dfs101
    )
    zero101 = mean_value(
        search_trials, "expanded", algorithm="astar", heuristic="zero", **dfs101
    )

    chart_section = []
    titles = {
        "runtime_vs_size": "Search runtime versus maze size",
        "expanded_vs_size": "Expanded nodes versus maze size",
        "memory_vs_size": "Peak traced memory versus maze size",
        "sorting_runtime_vs_size": "Sorting runtime versus array size",
        "sorting_comparisons_vs_size": "Comparisons versus array size",
        "performance_vs_density": "Runtime versus obstacle density",
        "success_rate_vs_density": "Success rate versus density",
        "astar_heuristic_expanded": "A* expansions by heuristic",
        "astar_heuristic_runtime": "A* runtime by heuristic",
        "empirical_vs_theoretical": "Measured growth versus reference curves",
        "path_length_comparison": "Path length comparison",
        "path_cost_comparison": "Weighted path cost comparison",
    }
    for name, title in titles.items():
        target = charts.get(name)
        if target is not None:
            chart_section.append(
                f"### {title}\n\n![{title}](assets/charts/{target.name})\n"
            )
    charts_text = "\n".join(chart_section) if chart_section else "_No charts were generated._"

    run_command = (
        "python experiments/run_benchmark.py --mode comprehensive "
        f"--trials {config.get('trials')} --seed {config.get('seed_base')}"
    )

    return f"""# Benchmark results

This page is generated by `tools/publish_results.py` from the archived JSON
report at `results/comprehensive/benchmark.json`, originally written as
`{report_path.relative_to(PROJECT_ROOT)}`. The tables and charts below are
derived from that report.

## Run

```bash
{run_command}
```

| Field | Value |
|---|---|
| Report label | `{report['label']}` |
| Created (UTC) | `{report['created_utc']}` |
| Wall-clock duration | {duration(report['duration_ns'])} |
| Search trials | {len(search_trials):,} |
| Sorting trials | {len(sort_trials):,} |
| Trials per cell | {config.get('trials')} |
| Seed base | {config.get('seed_base')} |

## Environment

| Field | Value |
|---|---|
| Python | {environment.get('python_version', '—')} ({environment.get('python_implementation', '—')}) |
| Platform | {environment.get('platform', '—')} |
| CPU | {environment.get('processor', '—')} |
| Logical cores | {environment.get('cpu_count', '—')} |
| Total memory | {round((environment.get('total_memory_bytes') or 0) / (1024 ** 3), 1)} GiB |
| Git commit | `{environment.get('git_commit') or 'not recorded'}` |

## Search: DFS backtracking mazes, unweighted

Generator held constant at DFS backtracking; Manhattan A* is one series. Values
are medians or means across all trials in that cell. The JSON report also
contains Prim and Kruskal trials, which are not mixed into this table.

{search_table(search_trials)}

## Search: moves versus cost at 51×51

Guaranteed obstacle mazes at density 0.20, both weighted modes. Cycles allow BFS
and Dijkstra to choose different routes, so moves and weighted cost diverge.

{weighted_table(search_trials)}

## Search: obstacle density at 51×51

BFS only, unweighted. Guaranteed mode keeps the goal reachable; unrestricted
mode can disconnect it.

{obstacle_table(search_trials)}

## A* heuristics at 51×51

DFS backtracking mazes, unweighted. Lower expansions mean the heuristic pruned
more of the search space.

{heuristic_table(search_trials)}

## Sorting: random arrays

{sorting_table(sort_trials)}

## Sorting: distribution effects at n = 512

{distribution_table(sort_trials)}

## Charts

{charts_text}

## Observations

- On the 51×51 DFS mazes, BFS had the lowest median time
  (**{fmt_ms(bfs51)}**) even though A* expanded fewer nodes
  (**{fmt_num(astar_exp51, 0)}** vs **{fmt_num(bfs_exp51, 0)}**). At 101×101
  the same pattern held: BFS **{fmt_ms(bfs101)}**, A* **{fmt_ms(astar101)}**,
  Dijkstra **{fmt_ms(dijkstra101)}**. The heap and heuristic calls cost more
  than the expansions they save on these unweighted mazes.
- On the weighted 51×51 obstacle mazes, BFS found the shorter route in moves
  (**{fmt_num(bfs_moves)}** vs **{fmt_num(dijkstra_moves)}**) but the more
  expensive one in cost (**{fmt_num(bfs_cost)}** vs
  **{fmt_num(dijkstra_cost)}**). BFS optimises moves; Dijkstra optimises cost.
- At n = 1024 random arrays, **{fastest_sort[0] if fastest_sort else '—'}** had
  the lowest median time
  (**{fmt_ms(fastest_sort[1] if fastest_sort else None)}**). From n = 64 to
  n = 1024, the quadratic sorts grew by roughly
  **{growth_range(quadratic_growth)}**, while quick and merge grew by roughly
  **{growth_range(nlogn_growth)}**.
- Distribution changes the ranking. At n = 512 sorted input, bubble took
  **{fmt_ms(bubble_sorted)}** and insertion **{fmt_ms(insertion_sorted)}**,
  while quick took **{fmt_ms(quick_sorted)}**. The sorted input is drawn from
  1–100 and still contains duplicates, so quick used
  **{fmt_num(quick_sorted_cmp, 0)}** comparisons on average rather than the
  **{fmt_num(worst_distinct_cmp, 0)}** a strictly increasing distinct array
  would require. On reverse input quick took **{fmt_ms(quick_reverse)}**.
  Selection stayed between **{range_ms(selection_times)}** across the four
  distributions because its comparison count does not depend on order.
- Manhattan expanded the fewest nodes of the four heuristics at both 51×51
  (**{fmt_num(manhattan51, 0)}**) and 101×101
  (**{fmt_num(manhattan101, 0)}**). The zero heuristic expanded about
  **{fmt_ratio(zero51 / manhattan51 if manhattan51 else None)}** more at 51×51
  and **{fmt_ratio(zero101 / manhattan101 if manhattan101 else None)}** more at
  101×101; the geometric heuristics were close.

## Limitations

Read [Benchmark methodology](BENCHMARK_METHODOLOGY.md) for the full discussion.
In short:

- Results describe **this machine and this Python version**.
- Timing is wall-clock time, not CPU time.
- Memory is peak **traced Python memory**, not RSS.
- Trial counts are modest; small differences are not meaningful.
- No confidence intervals or significance tests are reported.
- Weighted mazes use uniform random weights from 1 to 9.
- Movement is four-directional.

## Raw data

- `results/comprehensive/benchmark.json` — complete report
- `results/comprehensive/trials.csv` — one row per trial
- `results/comprehensive/summary.csv` — grouped summaries
- `docs/assets/charts/` — the same figures shown above, as PNG and SVG
"""


def main() -> int:
    report_path = find_report()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    charts = copy_assets(report_path)
    DOC.write_text(build_markdown(report, report_path, charts), encoding="utf-8")
    print(f"wrote {DOC.relative_to(PROJECT_ROOT)}")
    print(f"stable results in {STABLE.relative_to(PROJECT_ROOT)}")
    print(f"copied {len(charts)} chart stems to {CHARTS.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
