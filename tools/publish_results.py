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
from collections import defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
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


def ms(nanoseconds: float) -> str:
    if nanoseconds < 1_000_000:
        return f"{nanoseconds / 1_000:.1f} µs"
    return f"{nanoseconds / 1_000_000:.2f} ms"


def percent(value: float) -> str:
    return f"{value * 100:.1f}%"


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

    chart_source = PROJECT_ROOT / "results" / "charts" / stamp
    copied: dict[str, Path] = {}
    if chart_source.exists():
        for source in sorted(chart_source.iterdir()):
            target = CHARTS / source.name
            shutil.copy2(source, target)
            copied[source.stem] = target
    return copied


def aggregate(trials, key_fields):
    groups: dict[tuple, list] = defaultdict(list)
    for trial in trials:
        key = tuple(getattr(trial, field) for field in key_fields)
        groups[key].append(trial)
    return groups


def search_table(trials) -> str:
    perfect = {"dfs_backtracker", "prims", "kruskal"}
    selected = [
        trial
        for trial in trials
        if trial.generator in perfect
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
    perfect = {"dfs_backtracker", "prims", "kruskal"}
    selected = [
        trial
        for trial in trials
        if trial.size == 51
        and trial.generator in perfect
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
    perfect = {"dfs_backtracker", "prims", "kruskal"}
    selected = [
        trial
        for trial in trials
        if trial.size == 51
        and trial.generator in perfect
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
            ]
        )
    return table(
        ["n", "Algorithm", "Median time", "Mean comparisons", "Mean swaps"],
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
    environment = report["environment"]
    config = report["config"]
    search_trials = report["search_trials"]
    sort_trials = report["sort_trials"]

    fastest_search = None
    perfect = {"dfs_backtracker", "prims", "kruskal"}
    for algorithm in ("bfs", "dfs", "dijkstra", "astar"):
        samples = [
            trial["time_ns"]
            for trial in search_trials
            if trial["generator"] in perfect
            and trial["weighted"] is False
            and trial["algorithm"] == algorithm
            and (algorithm != "astar" or trial["heuristic"] == "manhattan")
        ]
        if samples:
            value = median([float(item) for item in samples])
            if fastest_search is None or value < fastest_search[1]:
                fastest_search = (algorithm, value)

    astar_expanded = {}
    for trial in search_trials:
        if (
            trial["size"] == 51
            and trial["generator"] in perfect
            and trial["weighted"] is False
            and trial["algorithm"] == "astar"
            and trial["guaranteed"] is None
        ):
            astar_expanded.setdefault(trial["heuristic"], []).append(trial["expanded"])
    best_heuristic = (
        min(astar_expanded, key=lambda name: mean(astar_expanded[name]))
        if astar_expanded
        else None
    )

    random_sort = [trial for trial in sort_trials if trial["distribution"] == "random" and trial["size"] == 1024]
    fastest_sort = None
    for algorithm in {trial["algorithm"] for trial in random_sort}:
        samples = [float(trial["time_ns"]) for trial in random_sort if trial["algorithm"] == algorithm]
        value = median(samples)
        if fastest_sort is None or value < fastest_sort[1]:
            fastest_sort = (algorithm, value)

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

This page is generated by `tools/publish_results.py` from
`{report_path.relative_to(PROJECT_ROOT)}`. Every number below comes from that
JSON report. It is not a mock-up or a hand-written estimate.

## Run

```bash
{run_command}
```

| Field | Value |
|---|---|
| Report label | `{report['label']}` |
| Created (UTC) | `{report['created_utc']}` |
| Wall-clock duration | {ms(report['duration_ns'])} |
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

## Search: perfect mazes, unweighted

Perfect generators combined (DFS, Prim, Kruskal), Manhattan A*. Values are
medians or means across all trials in that cell.

{search_table(search_trials)}

## Search: moves versus cost at 51×51

Perfect mazes, both weighted modes. This is the core demonstration that BFS
minimises moves while Dijkstra minimises cost.

{weighted_table(search_trials)}

## Search: obstacle density at 51×51

BFS only, unweighted. Guaranteed mode keeps the goal reachable; unrestricted
mode can disconnect it.

{obstacle_table(search_trials)}

## A* heuristics at 51×51

Perfect mazes, unweighted. Lower expansions mean the heuristic pruned more of
the search space.

{heuristic_table(search_trials)}

## Sorting: random arrays

{sorting_table(sort_trials)}

## Sorting: distribution effects at n = 512

{distribution_table(sort_trials)}

## Charts

{charts_text}

## Observations

- The fastest search by median time across the perfect-maze cells was
  **{fastest_search[0] if fastest_search else '—'}** at
  **{ms(fastest_search[1]) if fastest_search else '—'}**. This mixes sizes, so
  use the size-by-size table above for a fair comparison.
- At 51×51 perfect mazes, the A* heuristic with the fewest mean expansions was
  **{best_heuristic or '—'}**.
- At n = 1024 random arrays, the fastest sort by median time was
  **{fastest_sort[0] if fastest_sort else '—'}** at
  **{ms(fastest_sort[1]) if fastest_sort else '—'}**.
- BFS minimises moves, while Dijkstra can choose a longer route with lower
  weighted cost. The two metrics must not be conflated.
- A* is not guaranteed to expand fewer nodes than Dijkstra on every instance;
  the heuristic comparison table shows the measured outcome for this run.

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
- `results/charts/{report_path.stem}/` — original charts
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
