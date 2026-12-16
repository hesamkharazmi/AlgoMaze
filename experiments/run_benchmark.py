"""Run a reproducible benchmark from the command line.

Examples:
    python experiments/run_benchmark.py --mode quick
    python experiments/run_benchmark.py --mode comprehensive --trials 3
    python experiments/run_benchmark.py --mode quick --no-charts

The script writes the raw trials, a summary CSV, a full JSON report, and
Matplotlib figures.  Every number comes from the machine that ran it.
"""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import replace
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from algomaze.benchmarking import (  # noqa: E402
    COMPREHENSIVE_CONFIG,
    QUICK_CONFIG,
    export_csv,
    export_json,
    export_summary_csv,
    run_benchmark,
)
from algomaze.benchmarking.charts import generate_all_charts  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode", choices=("quick", "comprehensive"), default="quick"
    )
    parser.add_argument(
        "--trials", type=int, default=None, help="Override trials per cell."
    )
    parser.add_argument("--seed", type=int, default=None, help="Override seed base.")
    parser.add_argument("--label", default=None, help="Override the report label.")
    parser.add_argument(
        "--no-charts", action="store_true", help="Skip Matplotlib chart generation."
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    base = QUICK_CONFIG if args.mode == "quick" else COMPREHENSIVE_CONFIG
    overrides: dict[str, object] = {}
    if args.trials is not None:
        if args.trials < 1:
            raise SystemExit("--trials must be at least 1")
        overrides["trials"] = args.trials
    if args.seed is not None:
        overrides["seed_base"] = args.seed
    if args.label is not None:
        overrides["label"] = args.label
    config = replace(base, **overrides) if overrides else base

    started = time.perf_counter()
    last_printed = -1

    def progress(fraction: float, message: str) -> None:
        nonlocal last_printed
        percent = int(fraction * 100)
        if percent != last_printed:
            last_printed = percent
            print(f"{percent:3d}%  {message}", flush=True)

    print(f"Running {config.label} benchmark on {len(config.sizes)} maze sizes…")
    report = run_benchmark(config, progress=progress)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    stem = f"{report.label}-{stamp}"
    runs = PROJECT_ROOT / "results" / "runs"
    charts_dir = PROJECT_ROOT / "results" / "charts" / stem

    json_path = export_json(report, runs / f"{stem}.json")
    csv_path = export_csv(report, runs / f"{stem}.csv")
    summary_path = export_summary_csv(report, runs / f"{stem}-summary.csv")
    print(f"JSON    {json_path.relative_to(PROJECT_ROOT)}")
    print(f"CSV     {csv_path.relative_to(PROJECT_ROOT)}")
    print(f"Summary {summary_path.relative_to(PROJECT_ROOT)}")

    if not args.no_charts:
        charts = generate_all_charts(report, charts_dir)
        print(f"Charts  {len(charts)} figures in {charts_dir.relative_to(PROJECT_ROOT)}")

    wall = time.perf_counter() - started
    print(
        f"Done in {wall:.1f}s · {len(report.search_trials):,} search trials · "
        f"{len(report.sort_trials):,} sorting trials"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
