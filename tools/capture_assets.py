"""Generate the real screenshots and GIFs used by the documentation.

The application is rendered headlessly with SDL's dummy driver.  Nothing is
drawn by hand: every image is a frame of the actual Pygame interface, and the
benchmark screen and documentation charts are populated from a real JSON report
produced by ``experiments/run_benchmark.py``.

Usage:
    .venv/bin/python tools/capture_assets.py
    .venv/bin/python tools/capture_assets.py --width 1600 --height 1000
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

from algomaze.algorithms.pathfinding import breadth_first_search  # noqa: E402
from algomaze.app import AlgoMazeApp  # noqa: E402
from algomaze.benchmarking.charts import generate_all_charts  # noqa: E402
from algomaze.benchmarking.runner import (  # noqa: E402
    BenchmarkReport,
    SearchTrial,
    SortTrial,
)

ASSETS = PROJECT_ROOT / "docs" / "assets"
SCREENSHOTS = ASSETS / "screenshots"
GIFS = ASSETS / "gifs"
CHARTS = ASSETS / "charts"


def ensure_directories() -> None:
    for directory in (SCREENSHOTS, GIFS, CHARTS):
        directory.mkdir(parents=True, exist_ok=True)


def save_surface(surface: pygame.Surface, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(surface, str(path))
    print(f"wrote {path.relative_to(PROJECT_ROOT)}")


def surface_to_image(surface: pygame.Surface) -> Image.Image:
    data = pygame.image.tostring(surface, "RGB")
    return Image.frombytes("RGB", surface.get_size(), data)


def latest_report() -> tuple[BenchmarkReport, Path, Path] | None:
    runs = sorted((PROJECT_ROOT / "results" / "runs").glob("comprehensive-*.json"))
    if not runs:
        runs = sorted((PROJECT_ROOT / "results" / "runs").glob("*.json"))
    if not runs:
        return None
    path = runs[-1]
    data = json.loads(path.read_text(encoding="utf-8"))
    report = BenchmarkReport(
        label=data["label"],
        config=data["config"],
        environment=data["environment"],
        created_utc=data["created_utc"],
        duration_ns=data["duration_ns"],
        search_trials=[SearchTrial(**trial) for trial in data["search_trials"]],
        sort_trials=[SortTrial(**trial) for trial in data["sort_trials"]],
    )
    charts_dir = CHARTS
    return report, path, charts_dir


def populate_benchmark(app: AlgoMazeApp, view: str, chart: str) -> bool:
    found = latest_report()
    if found is None:
        print("No benchmark report found; benchmark screenshots will stay empty.")
        return False
    app.switch_screen("benchmark")
    report, json_path, charts_dir = found
    screen = app.screens["benchmark"]
    screen._report = report
    screen.mode = str(report.config.get("label", report.label))
    if screen.mode not in {"quick", "comprehensive"}:
        screen.mode = "comprehensive"
    screen.trials = int(report.config.get("trials", screen.trials))
    screen.seed_text = str(report.config.get("seed_base", screen.seed_text))
    screen._charts = {
        png.stem: (png, png.with_suffix(".svg"))
        for png in sorted(charts_dir.glob("*.png"))
    }
    screen._chart_name = chart if chart in screen._charts else ""
    screen._export_paths = [json_path]
    screen._progress = 1.0
    screen._running = False
    screen._status = (
        f"Complete · {len(report.search_trials):,} search trials · "
        f"{len(report.sort_trials):,} sorting trials"
    )
    screen.view = view
    screen.build()
    screen._load_chart(screen._chart_name)
    return True


def prepare_maze(app: AlgoMazeApp) -> None:
    app.switch_screen("maze")
    screen = app.screens["maze"]
    screen.width = 31
    screen.height = 31
    screen._on_generator("dfs_backtracker")
    screen._on_algorithm("astar")
    screen._on_heuristic("manhattan")
    screen._on_mode("search")
    if screen.session is not None:
        screen.session.index = int(screen.session.total * 0.58)
    screen._playing = False


def prepare_compare(app: AlgoMazeApp) -> None:
    app.switch_screen("maze")
    screen = app.screens["maze"]
    screen.width = 31
    screen.height = 31
    screen._on_generator("prims")
    screen._on_mode("compare")
    screen.compare_selected = {"bfs", "dfs", "dijkstra", "astar"}
    screen._start_compare()
    for index, session in enumerate(screen.compare_sessions):
        session.index = int(session.total * (0.42 + index * 0.08))
    screen._playing = False


def prepare_manual(app: AlgoMazeApp) -> None:
    app.switch_screen("maze")
    screen = app.screens["maze"]
    screen.width = 31
    screen.height = 31
    screen._on_generator("kruskal")
    screen._on_mode("manual")
    screen._reset_manual()
    result = breadth_first_search(screen.maze, record_events=False)
    if result.found:
        path = result.path
        reached = path[: max(2, len(path) // 2)]
        screen.player = reached[-1]
        screen.moves = len(reached) - 1
        screen.manual_cost = sum(
            screen.maze.enter_cost(position) for position in reached[1:]
        )
        screen._manual_started_at = time.monotonic() - 63.4


def prepare_sorting(app: AlgoMazeApp, algorithm: str = "quick") -> None:
    app.switch_screen("sorting")
    screen = app.screens["sorting"]
    screen._on_size(96)
    screen._on_distribution("random")
    screen._on_algorithm(algorithm)
    screen.build()
    if screen.session is not None:
        screen.session.index = int(screen.session.total * 0.46)
    screen._playing = False


def capture_screens(app: AlgoMazeApp) -> None:
    prepare_maze(app)
    save_surface(app.render_once(), SCREENSHOTS / "maze-search-dark.png")

    prepare_compare(app)
    save_surface(app.render_once(), SCREENSHOTS / "maze-compare-dark.png")

    prepare_manual(app)
    save_surface(app.render_once(), SCREENSHOTS / "maze-manual-dark.png")

    prepare_sorting(app, "quick")
    save_surface(app.render_once(), SCREENSHOTS / "sorting-quick-dark.png")

    if populate_benchmark(app, "search", "runtime_vs_size"):
        save_surface(app.render_once(), SCREENSHOTS / "benchmark-search-dark.png")
        populate_benchmark(app, "sorting", "sorting_runtime_vs_size")
        save_surface(app.render_once(), SCREENSHOTS / "benchmark-sorting-dark.png")

    app.switch_screen("learning")
    learning = app.screens["learning"]
    learning._select_category("Pathfinding")
    learning._select_article("astar")
    learning.scroll = 0
    save_surface(app.render_once(), SCREENSHOTS / "learning-astar-dark.png")

    # Light theme variants.
    app.toggle_theme()
    prepare_maze(app)
    save_surface(app.render_once(), SCREENSHOTS / "maze-search-light.png")
    prepare_sorting(app, "bubble")
    save_surface(app.render_once(), SCREENSHOTS / "sorting-bubble-light.png")
    app.toggle_theme()


def capture_search_gif(app: AlgoMazeApp, path: Path) -> None:
    prepare_maze(app)
    screen = app.screens["maze"]
    session = screen.session
    if session is None or session.total == 0:
        return
    frames: list[Image.Image] = []
    count = 56
    for step in range(count):
        session.index = int((session.total - 1) * step / (count - 1))
        surface = app.render_once()
        small = pygame.transform.smoothscale(surface, (900, 562))
        frames.append(surface_to_image(small))
    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        duration=70,
        loop=0,
        optimize=True,
    )
    print(f"wrote {path.relative_to(PROJECT_ROOT)}")


def capture_sorting_gif(app: AlgoMazeApp, path: Path) -> None:
    prepare_sorting(app, "bubble")
    screen = app.screens["sorting"]
    session = screen.session
    if session is None or session.total == 0:
        return
    frames: list[Image.Image] = []
    count = 52
    for step in range(count):
        session.index = int((session.total - 1) * step / (count - 1))
        surface = app.render_once()
        small = pygame.transform.smoothscale(surface, (900, 562))
        frames.append(surface_to_image(small))
    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        duration=70,
        loop=0,
        optimize=True,
    )
    print(f"wrote {path.relative_to(PROJECT_ROOT)}")


def refresh_benchmark_charts() -> None:
    """Redraw the documentation charts from the latest JSON report."""
    found = latest_report()
    if found is None:
        return
    report, _json_path, _charts_dir = found
    charts = generate_all_charts(report, CHARTS)
    print(f"wrote {len(charts)} chart pairs to {CHARTS.relative_to(PROJECT_ROOT)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=1440)
    parser.add_argument("--height", type=int, default=900)
    parser.add_argument("--skip-gifs", action="store_true")
    args = parser.parse_args()

    ensure_directories()
    pygame.init()
    app = AlgoMazeApp(
        size=(args.width, args.height), headless=True, theme_mode="dark"
    )
    try:
        refresh_benchmark_charts()
        capture_screens(app)
        if not args.skip_gifs:
            capture_search_gif(app, GIFS / "maze-search.gif")
            capture_sorting_gif(app, GIFS / "bubble-sort.gif")
    finally:
        pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
