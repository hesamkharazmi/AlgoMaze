"""Benchmark Laboratory screen.

The experiment itself runs in a worker thread.  The render loop only drains a
queue of progress messages, so the window remains responsive even during the
comprehensive configuration.
"""

from __future__ import annotations

import queue
import threading
import time
import traceback
from dataclasses import replace
from pathlib import Path

import pygame

from algomaze.algorithms.pathfinding import ALGORITHM_LABELS
from algomaze.algorithms.sorting import SORT_LABELS
from algomaze.benchmarking import (
    COMPREHENSIVE_CONFIG,
    QUICK_CONFIG,
    BenchmarkConfig,
    BenchmarkReport,
    export_csv,
    export_json,
    export_summary_csv,
    run_benchmark,
)
from algomaze.benchmarking.charts import generate_all_charts
from algomaze.ui.components.base import WidgetHost
from algomaze.ui.components.controls import (
    Button,
    Column,
    DataTable,
    SegmentedControl,
    Select,
    Stepper,
    TextInput,
    Toggle,
)
from algomaze.ui.components.primitives import draw_badge, draw_text
from algomaze.ui.screens.base import Screen
from algomaze.ui.theme import fonts
from algomaze.utils.formatting import (
    format_bytes,
    format_duration_ns,
    format_number,
    format_percent,
)
from algomaze.utils.rng import parse_seed

PROJECT_ROOT = Path(__file__).resolve().parents[3]
RESULTS_DIR = PROJECT_ROOT / "results"

CHART_TITLES = {
    "runtime_vs_size": "Search runtime vs maze size",
    "expanded_vs_size": "Expanded nodes vs maze size",
    "memory_vs_size": "Peak traced memory vs maze size",
    "performance_vs_density": "Runtime vs obstacle density",
    "path_length_comparison": "Path length comparison",
    "path_cost_comparison": "Weighted path cost",
    "success_rate_vs_density": "Success rate vs density",
    "sorting_runtime_vs_size": "Sorting runtime vs size",
    "sorting_comparisons_vs_size": "Comparisons vs size",
    "empirical_vs_theoretical": "Measured growth vs references",
    "astar_heuristic_expanded": "A* expansions by heuristic",
    "astar_heuristic_runtime": "A* runtime by heuristic",
}


class _Cancelled(Exception):
    """Raised inside the worker when the user cancels."""


class BenchmarkScreen(Screen):
    key = "benchmark"
    title = "Benchmark Laboratory"
    subtitle = "Run reproducible, headless experiments and inspect the measured distributions."

    def __init__(self, app) -> None:
        super().__init__(app)
        self.host = WidgetHost()
        self.config_host = WidgetHost()
        self._config_bases: list[tuple[object, pygame.Rect]] = []
        self._config_labels: list[tuple[str, int, int]] = []
        self._config_offset = 0
        self._config_content_height = 0

        self.mode = "quick"
        self.include_search = True
        self.include_sorting = True
        self.trials = 2
        self.seed_text = "2026"
        self.view = "search"

        self._running = False
        self._progress = 0.0
        self._status = "Idle. Choose a configuration and run."
        self._queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._cancel = threading.Event()
        self._report: BenchmarkReport | None = None
        self._charts: dict[str, tuple[Path, Path]] = {}
        self._chart_name = ""
        self._chart_image: pygame.Surface | None = None
        self._export_paths: list[Path] = []

        self._config_panel = pygame.Rect(0, 0, 0, 0)
        self._info_panel = pygame.Rect(0, 0, 0, 0)
        self._main_panel = pygame.Rect(0, 0, 0, 0)
        self._table_rect = pygame.Rect(0, 0, 0, 0)
        self._chart_rect = pygame.Rect(0, 0, 0, 0)
        self._table: DataTable | None = None

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def resize(self, rect: pygame.Rect) -> None:
        super().resize(rect)
        self._config_offset = min(
            self._config_offset,
            max(0, self._config_content_height - self._config_panel.height),
        )
        self._position_config()

    def build(self) -> None:
        self.host.clear()
        self.config_host.clear()
        self._config_bases.clear()
        self._config_labels.clear()
        self._table = None

        narrow = self.rect.width < 1080
        config_w = 252 if narrow else 276
        info_w = 244 if narrow else 272
        self._config_panel = pygame.Rect(self.rect.x, self.rect.y, config_w, self.rect.height)
        self._info_panel = pygame.Rect(
            self.rect.right - info_w, self.rect.y, info_w, self.rect.height
        )
        gap = 14
        main_left = self._config_panel.right + gap
        self._main_panel = pygame.Rect(
            main_left,
            self.rect.y,
            self._info_panel.left - main_left - gap,
            self.rect.height,
        )
        table_height = 292
        self._table_rect = pygame.Rect(
            self._main_panel.x + 12,
            self._main_panel.y + 76,
            self._main_panel.width - 24,
            table_height,
        )
        self._chart_rect = pygame.Rect(
            self._main_panel.x + 12,
            self._table_rect.bottom + 16,
            self._main_panel.width - 24,
            max(140, self._main_panel.bottom - self._table_rect.bottom - 28),
        )
        self._build_config()
        self._build_main()
        self._build_table()

    def _build_config(self) -> None:
        panel = self._config_panel
        x = panel.x + 14
        w = panel.width - 28
        y = panel.y + 14

        def add(widget) -> None:
            self.config_host.add(widget)
            self._config_bases.append((widget, widget.rect.copy()))

        def label(text: str, y_position: int) -> None:
            self._config_labels.append((text, x, y_position))

        label("Experiment", y)
        y += 22
        add(
            SegmentedControl(
                (x, y, w, 30),
                [("quick", "Quick"), ("comprehensive", "Comprehensive")],
                self.mode,
                self._on_mode,
                tooltip="Quick is suitable for a laptop; comprehensive runs every generator and size.",
            )
        )
        y += 40
        add(
            Toggle(
                (x, y, w, 26),
                "Include pathfinding",
                self.include_search,
                self._on_include_search,
                tooltip="Generate mazes and time BFS, DFS, Dijkstra, and A*.",
            )
        )
        y += 28
        add(
            Toggle(
                (x, y, w, 26),
                "Include sorting",
                self.include_sorting,
                self._on_include_sorting,
                tooltip="Time all five sorts across distributions and sizes.",
            )
        )
        y += 32
        add(
            Stepper(
                (x, y, w, 28),
                "Trials per cell",
                self.trials,
                1,
                7,
                self._on_trials,
                tooltip="Independent repetitions. More trials stabilise the mean and SD.",
            )
        )
        y += 34
        seed_input = TextInput(
            (x, y, w, 48),
            "Seed base",
            self.seed_text,
            self._on_seed,
            placeholder="2026",
            max_length=12,
            tooltip="Every scenario derives a stable seed from this base.",
        )
        add(seed_input)
        y += 54

        label("The experiment runs in a background thread.", y)
        y += 18
        label("Timing and memory are measured in separate runs.", y)
        y += 28

        add(
            Button(
                (x, y, w, 32),
                "Running…" if self._running else "Run benchmark",
                self._start_run,
                variant="primary",
                icon="chart",
                tooltip="Run the selected configuration without blocking the interface.",
            )
        )
        y += 38
        add(
            Button(
                (x, y, w, 30),
                "Cancel run",
                self._cancel_run,
                variant="danger",
                icon="close",
                tooltip="Stop after the current trial.",
            )
        )
        y += 40

        label("Export", y)
        y += 18
        half = (w - 8) // 2
        for index, (text, kind) in enumerate(
            (("JSON", "json"), ("CSV", "csv"), ("Summary", "summary"))
        ):
            col = index % 2
            row = index // 2
            add(
                Button(
                    (
                        x + col * (half + 8),
                        y + row * 34,
                        half if index < 2 else w,
                        30,
                    ),
                    text,
                    lambda k=kind: self._export(k),
                    variant="secondary",
                    icon="download",
                    tooltip="Export the latest report." if self._report else "Run a benchmark first.",
                )
            )
        y += 74

        chart_options = [
            (name, CHART_TITLES.get(name, name)) for name in self._charts
        ]
        if chart_options:
            add(
                Select(
                    (x, y, w, 48),
                    "Chart preview",
                    chart_options,
                    self._chart_name or chart_options[0][0],
                    self._on_chart,
                    tooltip="Charts are generated from the measured report, not stock images.",
                )
            )
            y += 54
        self._config_content_height = y - panel.y + 8

    def _build_main(self) -> None:
        panel = self._main_panel
        draw = pygame.Rect(panel.x + 12, panel.y + 12, panel.width - 24, 52)
        self.host.add(
            SegmentedControl(
                (draw.x, draw.y + 26, 210, 28),
                [("search", "Search results"), ("sorting", "Sorting results")],
                self.view,
                self._on_view,
                tooltip="Switch between pathfinding and sorting summaries.",
            )
        )
        if self._report is not None:
            self.host.add(
                Button(
                    (draw.right - 118, draw.y + 26, 118, 28),
                    "Open results",
                    self._open_results,
                    variant="secondary",
                    icon="download",
                    tooltip="Show where the report and charts were written.",
                )
            )

    def _build_table(self) -> None:
        if self._report is None:
            return
        if self.view == "search":
            columns = [
                Column("algorithm", "Algorithm", 100),
                Column("size", "Maze", 46, "right"),
                Column("generator", "Generator", 100),
                Column("mean", "Mean", 72, "right"),
                Column("median", "Median", 72, "right"),
                Column("sd", "SD", 66, "right"),
                Column("expanded", "Expanded", 62, "right"),
                Column("success", "Success", 56, "right"),
            ]
        else:
            columns = [
                Column("algorithm", "Algorithm", 96),
                Column("size", "n", 40, "right"),
                Column("distribution", "Distribution", 88),
                Column("mean", "Mean", 72, "right"),
                Column("median", "Median", 72, "right"),
                Column("sd", "SD", 66, "right"),
                Column("comparisons", "Comparisons", 78, "right"),
                Column("swaps", "Swaps", 68, "right"),
            ]
        self._table = DataTable(
            self._table_rect,
            columns,
            row_height=26,
            empty_message="No rows for this view.",
        )
        self.host.add(self._table)
        self._refresh_table()

    def _refresh_table(self) -> None:
        if self._table is None or self._report is None:
            return
        rows: list[dict[str, str]] = []
        if self.view == "search":
            for group in self._report.search_groups:
                label = {
                    "bfs": "BFS",
                    "dfs": "DFS",
                    "dijkstra": "Dijkstra",
                    "astar": "A*",
                }.get(group.algorithm, group.algorithm)
                if group.algorithm == "astar" and group.heuristic:
                    label += " · " + {
                        "manhattan": "Manhattan",
                        "euclidean": "Euclidean",
                        "chebyshev": "Chebyshev",
                        "zero": "Zero",
                    }.get(group.heuristic, group.heuristic)
                rows.append(
                    {
                        "algorithm": label,
                        "size": f"{group.size}²",
                        "generator": {
                            "dfs_backtracker": "DFS",
                            "prims": "Prim",
                            "kruskal": "Kruskal",
                            "random_obstacles": "Obstacles",
                        }.get(group.generator, group.generator.replace("_", " ")),
                        "mean": format_duration_ns(group.time_ns.mean),
                        "median": format_duration_ns(group.time_ns.median),
                        "sd": format_duration_ns(group.time_ns.stdev),
                        "expanded": format_number(group.expanded.mean),
                        "success": format_percent(group.success_rate),
                    }
                )
        else:
            for group in self._report.sort_groups:
                rows.append(
                    {
                        "algorithm": SORT_LABELS.get(group.algorithm, group.algorithm),
                        "size": str(group.size),
                        "distribution": group.distribution.replace("_", " "),
                        "mean": format_duration_ns(group.time_ns.mean),
                        "median": format_duration_ns(group.time_ns.median),
                        "sd": format_duration_ns(group.time_ns.stdev),
                        "comparisons": format_number(group.comparisons.mean),
                        "swaps": format_number(group.swaps.mean),
                    }
                )
        self._table.set_rows(rows)

    def _position_config(self) -> None:
        for widget, base in self._config_bases:
            widget.rect.y = base.y - self._config_offset

    # ------------------------------------------------------------------
    # Worker thread
    # ------------------------------------------------------------------
    def _base_config(self) -> BenchmarkConfig:
        return QUICK_CONFIG if self.mode == "quick" else COMPREHENSIVE_CONFIG

    def _start_run(self) -> None:
        if self._running:
            return
        seed = parse_seed(self.seed_text)
        config = replace(
            self._base_config(),
            trials=self.trials,
            seed_base=seed if seed is not None else 2026,
            include_search=self.include_search,
            include_sorting=self.include_sorting,
        )
        self._running = True
        self._cancel.clear()
        self._progress = 0.0
        self._status = "Starting…"
        self._report = None
        self._charts = {}
        self._chart_name = ""
        self._chart_image = None
        self._export_paths = []
        self.build()

        self._thread = threading.Thread(
            target=self._worker,
            args=(config,),
            name="algomaze-benchmark",
            daemon=True,
        )
        self._thread.start()

    def _worker(self, config: BenchmarkConfig) -> None:
        try:
            def progress(fraction: float, message: str) -> None:
                if self._cancel.is_set():
                    raise _Cancelled
                self._queue.put(("progress", (fraction, message)))

            report = run_benchmark(config, progress=progress)
            if self._cancel.is_set():
                raise _Cancelled
            stamp = time.strftime("%Y%m%d-%H%M%S")
            stem = f"{report.label}-{stamp}"
            base = RESULTS_DIR / "runs" / stem
            paths = [
                export_json(report, base.with_suffix(".json")),
                export_csv(report, base.with_suffix(".csv")),
                export_summary_csv(report, base.with_name(stem + "-summary.csv")),
            ]
            charts = generate_all_charts(report, RESULTS_DIR / "charts" / stem)
            self._queue.put(("done", (report, charts, paths)))
        except _Cancelled:
            self._queue.put(("cancelled", None))
        except Exception:
            self._queue.put(("error", traceback.format_exc()))

    def _cancel_run(self) -> None:
        if self._running:
            self._cancel.set()
            self._status = "Cancelling after the current trial…"

    def update(self, dt: float) -> None:
        handled = 0
        while handled < 32:
            try:
                kind, payload = self._queue.get_nowait()
            except queue.Empty:
                break
            handled += 1
            if kind == "progress":
                fraction, message = payload  # type: ignore[misc]
                self._progress = float(fraction)
                self._status = str(message)
            elif kind == "done":
                report, charts, paths = payload  # type: ignore[misc]
                self._report = report
                self._charts = charts
                self._export_paths = list(paths)
                self._running = False
                self._progress = 1.0
                self._status = (
                    f"Complete · {len(report.search_trials):,} search trials · "
                    f"{len(report.sort_trials):,} sorting trials"
                )
                self._chart_name = next(iter(charts), "")
                self._load_chart(self._chart_name)
                self.build()
                self.app.toast("Benchmark complete · results exported")
            elif kind == "cancelled":
                self._running = False
                self._status = "Cancelled. Partial data was discarded."
                self.build()
            elif kind == "error":
                self._running = False
                self._status = "The benchmark failed. See the terminal for details."
                print(payload)
                self.build()

    # ------------------------------------------------------------------
    # Charts and export
    # ------------------------------------------------------------------
    def _on_chart(self, name: str) -> None:
        self._chart_name = name
        self._load_chart(name)

    def _load_chart(self, name: str) -> None:
        entry = self._charts.get(name)
        if entry is None:
            self._chart_image = None
            return
        png = entry[0]
        try:
            self._chart_image = pygame.image.load(str(png)).convert_alpha()
        except (pygame.error, FileNotFoundError):
            self._chart_image = None

    def _export(self, kind: str) -> None:
        report = self._report
        if report is None:
            self.app.toast("Run a benchmark before exporting.")
            return
        stamp = time.strftime("%Y%m%d-%H%M%S")
        stem = f"{report.label}-{stamp}"
        base = RESULTS_DIR / "exports" / stem
        if kind == "json":
            path = export_json(report, base.with_suffix(".json"))
        elif kind == "csv":
            path = export_csv(report, base.with_suffix(".csv"))
        else:
            path = export_summary_csv(report, base.with_name(stem + "-summary.csv"))
        self.app.toast(f"Exported {path.name}")

    def _open_results(self) -> None:
        if not self._export_paths:
            self.app.toast("No results have been written yet.")
            return
        self.app.toast(f"Results: {self._export_paths[0].parent}")

    # ------------------------------------------------------------------
    # Callbacks
    # ------------------------------------------------------------------
    def _on_mode(self, value: str) -> None:
        self.mode = value
        config = self._base_config()
        self.trials = config.trials
        self.build()

    def _on_include_search(self, value: bool) -> None:
        self.include_search = value

    def _on_include_sorting(self, value: bool) -> None:
        self.include_sorting = value

    def _on_trials(self, value: int) -> None:
        self.trials = value

    def _on_seed(self, value: str) -> None:
        self.seed_text = value

    def _on_view(self, value: str) -> None:
        self.view = value
        if self._table is not None:
            self.host.widgets.remove(self._table)
            self._table = None
        self._build_table()

    # ------------------------------------------------------------------
    # Input and drawing
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> bool:
        if self.config_host.handle_event(event):
            return True
        if self.host.handle_event(event):
            return True
        if event.type == pygame.MOUSEWHEEL and self._config_panel.collidepoint(
            pygame.mouse.get_pos()
        ):
            max_offset = max(0, self._config_content_height - self._config_panel.height)
            self._config_offset = max(
                0, min(max_offset, self._config_offset - event.y * 44)
            )
            self._position_config()
            return True
        return False

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        self._draw_config(surface)
        self._draw_main(surface)
        self._draw_info(surface)
        self.host.draw_widgets(surface, theme)
        self.host.draw_overlays(surface, theme)
        self.config_host.draw_overlays(surface, theme)

    def _draw_config(self, surface: pygame.Surface) -> None:
        theme = self.theme
        panel = self._config_panel
        self.panel(surface, panel)
        previous = surface.get_clip()
        surface.set_clip(panel.inflate(-1, -1))
        for text, lx, ly in self._config_labels:
            heading = text in {"Experiment", "Export"}
            draw_text(
                surface,
                text.upper() if heading else text,
                fonts().get(theme.type.micro, "semibold" if heading else "regular"),
                theme.palette.text_faint if heading else theme.palette.text_muted,
                (lx, ly - self._config_offset),
            )
        self.config_host.draw_widgets(surface, theme)
        surface.set_clip(previous)
        max_offset = max(0, self._config_content_height - panel.height)
        if max_offset > 0:
            track = pygame.Rect(panel.right - 7, panel.y + 10, 4, panel.height - 20)
            pygame.draw.rect(surface, theme.palette.border, track, border_radius=2)
            thumb_height = max(
                28, int(track.height * panel.height / self._config_content_height)
            )
            thumb_y = track.y + int(
                (track.height - thumb_height) * self._config_offset / max_offset
            )
            pygame.draw.rect(
                surface,
                theme.palette.border_strong,
                (track.x, thumb_y, 4, thumb_height),
                border_radius=2,
            )

    def _draw_main(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        panel = self._main_panel
        self.panel(surface, panel)
        draw_text(
            surface,
            "Results",
            fonts().get(theme.type.body_large, "semibold"),
            palette.text,
            (panel.x + 14, panel.y + 12),
        )
        status_color = palette.success if self._report is not None else palette.text_muted
        draw_badge(
            surface,
            (panel.right - 80, panel.y + 13),
            "complete" if self._report is not None else ("running" if self._running else "idle"),
            theme,
            color=status_color,
            filled=self._report is not None,
        )
        if self._table is None:
            draw_text(
                surface,
                "Run an experiment to populate this table.",
                fonts().get(theme.type.small),
                palette.text_faint,
                (self._table_rect.x + 8, self._table_rect.y + 18),
            )
        # Chart card
        chart_rect = self._chart_rect
        pygame.draw.rect(surface, palette.surface_alt, chart_rect, border_radius=theme.radii.md)
        pygame.draw.rect(
            surface, palette.border, chart_rect, width=1, border_radius=theme.radii.md
        )
        title = CHART_TITLES.get(self._chart_name, "Chart preview")
        draw_text(
            surface,
            title,
            fonts().get(theme.type.small, "semibold"),
            palette.text,
            (chart_rect.x + 12, chart_rect.y + 10),
        )
        image_area = pygame.Rect(
            chart_rect.x + 12,
            chart_rect.y + 34,
            chart_rect.width - 24,
            chart_rect.height - 46,
        )
        if self._chart_image is not None:
            image = self._chart_image
            scale = min(
                image_area.width / max(1, image.get_width()),
                image_area.height / max(1, image.get_height()),
            )
            size = (
                max(1, int(image.get_width() * scale)),
                max(1, int(image.get_height() * scale)),
            )
            scaled = pygame.transform.smoothscale(image, size)
            surface.blit(scaled, scaled.get_rect(center=image_area.center))
        else:
            draw_text(
                surface,
                "Charts are generated from measured data after a run.",
                fonts().get(theme.type.caption),
                palette.text_faint,
                image_area.center,
                anchor="center",
            )

    def _draw_info(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        panel = self._info_panel
        self.panel(surface, panel)
        x = panel.x + 14
        y = panel.y + 14
        draw_text(
            surface,
            "Experiment state",
            fonts().get(theme.type.body_large, "semibold"),
            palette.text,
            (x, y),
        )
        y += 28
        draw_text(
            surface,
            self._status,
            fonts().get(theme.type.caption),
            palette.text_muted,
            (x, y),
        )
        y += 24

        track = pygame.Rect(x, y, panel.width - 28, 6)
        pygame.draw.rect(surface, palette.surface_alt, track, border_radius=3)
        pygame.draw.rect(surface, palette.border, track, width=1, border_radius=3)
        fill = pygame.Rect(track.x, track.y, int(track.width * self._progress), 6)
        if fill.width:
            pygame.draw.rect(surface, palette.accent, fill, border_radius=3)
        y += 18
        draw_text(
            surface,
            f"{self._progress * 100:.0f}%",
            fonts().get(theme.type.micro, "medium"),
            palette.text_muted,
            (x + track.width, y),
            anchor="topright",
        )
        y += 24

        if self._report is not None:
            report = self._report
            rows = [
                ("Mode", report.label.title()),
                ("Search trials", format_number(len(report.search_trials))),
                ("Sorting trials", format_number(len(report.sort_trials))),
                ("Wall-clock", format_duration_ns(report.duration_ns)),
                ("Trials per cell", str(report.config.get("trials", "—"))),
            ]
            y = self._metric_rows(surface, x, y, panel.width - 28, rows)
            y += 8
        else:
            draw_text(
                surface,
                "No report yet.",
                fonts().get(theme.type.caption),
                palette.text_faint,
                (x, y),
            )
            y += 22

        self.section_title(surface, "Environment", x, y)
        y += 18
        environment = (
            self._report.environment
            if self._report is not None
            else _environment_preview()
        )
        for label, key in (
            ("Python", "python_version"),
            ("Platform", "platform"),
            ("CPU", "processor"),
            ("Cores", "cpu_count"),
            ("Memory", "total_memory_bytes"),
        ):
            value = environment.get(key, "—")
            if key == "total_memory_bytes" and isinstance(value, int):
                value = format_bytes(value)
            if key == "platform" and isinstance(value, str):
                value = value.split("-")[0]
            if key == "processor" and isinstance(value, str):
                value = value[:30]
            draw_text(
                surface,
                label,
                fonts().get(theme.type.micro),
                palette.text_faint,
                (x, y),
            )
            draw_text(
                surface,
                str(value),
                fonts().get(theme.type.micro, "medium"),
                palette.text_muted,
                (x + 66, y),
            )
            y += 17
        y += 8
        self.section_title(surface, "Interpretation", x, y)
        y += 18
        notes = (
            "Timing uses time.perf_counter_ns.",
            "Memory is peak tracemalloc, not RSS.",
            "Timing and memory use separate runs.",
            "Identical instances and seeds per trial.",
            "Results describe this machine only.",
        )
        for note in notes:
            draw_text(
                surface,
                note,
                fonts().get(theme.type.micro),
                palette.text_faint,
                (x, y),
            )
            y += 14

        if self._export_paths:
            y = panel.bottom - 52
            draw_text(
                surface,
                "Written to",
                fonts().get(theme.type.micro, "semibold"),
                palette.text_faint,
                (x, y),
            )
            draw_text(
                surface,
                str(self._export_paths[0].parent.relative_to(PROJECT_ROOT)),
                fonts().get(theme.type.micro),
                palette.text_muted,
                (x, y + 15),
            )

    def _metric_rows(
        self,
        surface: pygame.Surface,
        x: int,
        y: int,
        width: int,
        rows: list[tuple[str, str]],
    ) -> int:
        theme = self.theme
        palette = theme.palette
        for label, value in rows:
            pygame.draw.line(
                surface, palette.border, (x, y + 20), (x + width, y + 20)
            )
            draw_text(
                surface,
                label,
                fonts().get(theme.type.small),
                palette.text_muted,
                (x, y + 3),
            )
            draw_text(
                surface,
                value,
                fonts().get(theme.type.small, "medium"),
                palette.text,
                (x + width, y + 3),
                anchor="topright",
            )
            y += 23
        return y

    def shortcuts(self) -> list[tuple[str, str]]:
        return []


def _environment_preview() -> dict[str, object]:
    """Environment values shown before the first report is available."""
    import platform
    import sys

    from algomaze.utils.environment import cpu_model, total_memory_bytes

    return {
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "processor": cpu_model(),
        "cpu_count": __import__("os").cpu_count(),
        "total_memory_bytes": total_memory_bytes(),
    }
