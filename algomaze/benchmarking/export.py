"""CSV and JSON export for benchmark reports."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path

from algomaze.benchmarking.runner import BenchmarkReport


def _ensure_parent(path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def export_json(report: BenchmarkReport, path: str | Path) -> Path:
    """Write the complete report, including raw trials and summaries."""
    target = _ensure_parent(path)
    payload = {
        "label": report.label,
        "created_utc": report.created_utc,
        "duration_ns": report.duration_ns,
        "config": report.config,
        "environment": report.environment,
        "search_trials": [asdict(trial) for trial in report.search_trials],
        "sort_trials": [asdict(trial) for trial in report.sort_trials],
        "search_groups": [group.as_dict() for group in report.search_groups],
        "sort_groups": [group.as_dict() for group in report.sort_groups],
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return target


def export_csv(report: BenchmarkReport, path: str | Path) -> Path:
    """Write one row per trial.  Search and sorting trials share a CSV.

    Columns that do not apply to a row are left empty.  A ``kind`` column
    distinguishes search from sorting records.
    """
    target = _ensure_parent(path)
    search_fields = list(asdict(report.search_trials[0]).keys()) if report.search_trials else [
        "size", "generator", "density", "weighted", "guaranteed", "algorithm",
        "heuristic", "trial", "seed", "found", "path_length", "path_cost",
        "expanded", "discovered", "max_frontier", "time_ns", "peak_memory_bytes",
    ]
    sort_fields = list(asdict(report.sort_trials[0]).keys()) if report.sort_trials else [
        "algorithm", "size", "distribution", "trial", "seed", "time_ns",
        "peak_memory_bytes", "comparisons", "swaps", "writes", "sorted_ok",
    ]
    fieldnames = ["kind"] + sorted(set(search_fields + sort_fields))
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for trial in report.search_trials:
            row = asdict(trial)
            row["kind"] = "search"
            writer.writerow(row)
        for trial in report.sort_trials:
            row = asdict(trial)
            row["kind"] = "sorting"
            writer.writerow(row)
    return target


def export_summary_csv(report: BenchmarkReport, path: str | Path) -> Path:
    """Write aggregated search and sorting summaries as two sections."""
    target = _ensure_parent(path)
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["# search summaries"])
        writer.writerow(
            [
                "size", "generator", "density", "weighted", "guaranteed",
                "algorithm", "heuristic", "runs", "successes", "success_rate",
                "mean_time_ns", "median_time_ns", "stdev_time_ns",
                "mean_memory_bytes", "median_memory_bytes",
                "mean_expanded", "mean_discovered", "mean_max_frontier",
                "mean_path_length", "mean_path_cost",
            ]
        )
        for group in report.search_groups:
            writer.writerow(
                [
                    group.size, group.generator, group.density, group.weighted,
                    group.guaranteed, group.algorithm, group.heuristic,
                    group.runs, group.successes, f"{group.success_rate:.6f}",
                    f"{group.time_ns.mean:.0f}", f"{group.time_ns.median:.0f}",
                    f"{group.time_ns.stdev:.0f}",
                    f"{group.peak_memory_bytes.mean:.0f}",
                    f"{group.peak_memory_bytes.median:.0f}",
                    f"{group.expanded.mean:.1f}",
                    f"{group.discovered.mean:.1f}",
                    f"{group.max_frontier.mean:.1f}",
                    f"{group.path_length.mean:.2f}",
                    f"{group.path_cost.mean:.2f}",
                ]
            )
        writer.writerow([])
        writer.writerow(["# sorting summaries"])
        writer.writerow(
            [
                "algorithm", "size", "distribution", "runs",
                "mean_time_ns", "median_time_ns", "stdev_time_ns",
                "mean_memory_bytes", "mean_comparisons", "mean_swaps",
                "mean_writes",
            ]
        )
        for group in report.sort_groups:
            writer.writerow(
                [
                    group.algorithm, group.size, group.distribution, group.runs,
                    f"{group.time_ns.mean:.0f}", f"{group.time_ns.median:.0f}",
                    f"{group.time_ns.stdev:.0f}",
                    f"{group.peak_memory_bytes.mean:.0f}",
                    f"{group.comparisons.mean:.1f}",
                    f"{group.swaps.mean:.1f}", f"{group.writes.mean:.1f}",
                ]
            )
    return target
