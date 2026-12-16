"""Tests for descriptive statistics, the runner, exports, and charts."""

from __future__ import annotations

import csv
import json
from dataclasses import replace
from pathlib import Path

import pytest

from algomaze.benchmarking import (
    QUICK_CONFIG,
    BenchmarkConfig,
    export_csv,
    export_json,
    export_summary_csv,
    run_benchmark,
)
from algomaze.benchmarking.charts import generate_all_charts
from algomaze.benchmarking.statistics import percentile, summarize


def test_summarize_known_sample() -> None:
    summary = summarize([1.0, 2.0, 3.0, 4.0])
    assert summary.count == 4
    assert summary.mean == pytest.approx(2.5)
    assert summary.median == pytest.approx(2.5)
    assert summary.minimum == 1.0
    assert summary.maximum == 4.0
    assert summary.stdev == pytest.approx(1.2909944, rel=1e-6)
    assert summary.p95 == pytest.approx(3.85)


def test_summarize_empty_and_single() -> None:
    empty = summarize([])
    assert empty.count == 0
    assert empty.as_dict()["mean"] == 0.0
    single = summarize([7.0])
    assert single.stdev == 0.0
    assert single.median == 7.0


def test_percentile_interpolation() -> None:
    values = [10.0, 20.0, 30.0, 40.0]
    assert percentile(values, 0.0) == 10.0
    assert percentile(values, 1.0) == 40.0
    assert percentile(values, 0.5) == 25.0
    assert percentile(values, 0.25) == 17.5
    assert percentile([], 0.5) == 0.0
    assert percentile([5.0], 0.9) == 5.0


def test_config_serialises_tuples_as_lists() -> None:
    payload = QUICK_CONFIG.as_dict()
    assert isinstance(payload["sizes"], list)
    assert payload["label"] == "quick"
    assert isinstance(BenchmarkConfig(), BenchmarkConfig)


@pytest.fixture(scope="module")
def small_report():
    config = replace(
        QUICK_CONFIG,
        sizes=(15, 21),
        generators=("dfs_backtracker", "random_obstacles"),
        densities=(0.2, 0.4),
        algorithms=("bfs", "dfs", "dijkstra", "astar"),
        heuristics=("manhattan", "zero"),
        weighted_modes=(False,),
        trials=1,
        obstacle_guaranteed=(True,),
        sort_sizes=(16, 32),
        sort_distributions=("random", "sorted"),
        sort_algorithms=("bubble", "insertion", "selection", "merge", "quick"),
    )
    progress: list[float] = []
    report = run_benchmark(
        config, progress=lambda fraction, _message: progress.append(fraction)
    )
    return report, progress


def test_runner_produces_the_expected_trials(small_report) -> None:
    report, progress = small_report
    # Per generator scenario: 4 algorithms + 1 extra A* heuristic = 5 trials.
    assert len(report.search_trials) == 2 * (1 + 2) * 5
    assert len(report.sort_trials) == 2 * 2 * 5
    assert report.label == "quick"
    assert report.duration_ns > 0
    assert report.created_utc
    assert "python_version" in report.environment
    assert progress == sorted(progress)
    assert progress[0] >= 0.0
    assert progress[-1] == pytest.approx(1.0)


def test_runner_trials_carry_real_measurements(small_report) -> None:
    report, _ = small_report
    for trial in report.search_trials:
        assert trial.time_ns > 0
        assert trial.peak_memory_bytes >= 0
        assert trial.found is True
        assert trial.path_length is not None
        assert trial.path_cost is not None
    for trial in report.sort_trials:
        assert trial.time_ns > 0
        assert trial.peak_memory_bytes >= 0
        assert trial.sorted_ok is True
        assert trial.comparisons >= 0


def test_grouped_summaries_aggregate_trials(small_report) -> None:
    report, _ = small_report
    assert report.search_groups
    assert report.sort_groups
    assert sum(group.runs for group in report.search_groups) == len(
        report.search_trials
    )
    assert sum(group.runs for group in report.sort_groups) == len(
        report.sort_trials
    )
    for group in report.search_groups:
        assert 0.0 <= group.success_rate <= 1.0
        assert group.time_ns.count == group.runs
    for group in report.sort_groups:
        assert group.comparisons.mean >= 0


def test_export_json_round_trip(small_report, tmp_path) -> None:
    report, _ = small_report
    path = export_json(report, tmp_path / "nested" / "report.json")
    assert path.exists()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["label"] == report.label
    assert len(payload["search_trials"]) == len(report.search_trials)
    assert len(payload["sort_trials"]) == len(report.sort_trials)
    assert len(payload["search_groups"]) == len(report.search_groups)
    assert payload["config"]["trials"] == 1
    assert set(payload["search_trials"][0]) >= {
        "algorithm",
        "time_ns",
        "peak_memory_bytes",
    }


def test_export_csv_has_one_row_per_trial(small_report, tmp_path) -> None:
    report, _ = small_report
    path = export_csv(report, tmp_path / "trials.csv")
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == len(report.search_trials) + len(report.sort_trials)
    assert {row["kind"] for row in rows} == {"search", "sorting"}
    assert "algorithm" in rows[0]


def test_export_summary_csv_sections(small_report, tmp_path) -> None:
    report, _ = small_report
    path = export_summary_csv(report, tmp_path / "summary.csv")
    text = path.read_text(encoding="utf-8")
    assert "# search summaries" in text
    assert "# sorting summaries" in text


def test_charts_are_generated_from_the_report(small_report, tmp_path) -> None:
    report, _ = small_report
    charts = generate_all_charts(report, tmp_path / "charts")
    assert charts
    assert "runtime_vs_size" in charts
    for png, svg in charts.values():
        assert png.exists() and png.stat().st_size > 0
        assert svg.exists() and svg.stat().st_size > 0


def test_empty_report_exports_cleanly(tmp_path) -> None:
    report = run_benchmark(
        replace(
            QUICK_CONFIG,
            include_search=False,
            include_sorting=False,
        )
    )
    assert report.search_trials == []
    assert report.sort_trials == []
    json_path = export_json(report, tmp_path / "empty.json")
    assert json.loads(json_path.read_text())["search_trials"] == []
    csv_path = export_csv(report, tmp_path / "empty.csv")
    assert csv_path.exists()
