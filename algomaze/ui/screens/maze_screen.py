"""Maze Explorer screen: generation, manual play, tracing, and comparison."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from pathlib import Path

import pygame

from algomaze.algorithms.generation import GENERATOR_LABELS, generate_maze
from algomaze.algorithms.pathfinding import ALGORITHM_LABELS, run_search
from algomaze.algorithms.pathfinding.heuristics import HEURISTIC_LABELS
from algomaze.core.maze import Maze
from algomaze.core.metrics import SearchResult
from algomaze.ui.components.base import WidgetHost
from algomaze.ui.components.controls import (
    Button,
    Checkbox,
    Column,
    DataTable,
    IconButton,
    SegmentedControl,
    Select,
    Slider,
    Stepper,
    TextInput,
    Toggle,
)
from algomaze.ui.components.icons import draw_icon
from algomaze.ui.components.primitives import draw_badge, draw_text, truncate, wrap_text
from algomaze.ui.screens.base import Screen
from algomaze.ui.theme import fonts
from algomaze.utils.formatting import (
    format_bytes,
    format_duration_ns,
    format_number,
    format_percent,
)
from algomaze.utils.rng import new_seed, parse_seed
from algomaze.utils.timing import measure_peak_memory
from algomaze.visualization.maze_renderer import MazeGeometry, MazeRenderer
from algomaze.visualization.trace import (
    SearchFrame,
    SearchTraceView,
    apply_generation_events,
)

SIZE_PRESETS: dict[str, tuple[int, int]] = {
    "small": (15, 15),
    "medium": (31, 31),
    "large": (51, 51),
    "xl": (101, 101),
}
PRESET_OPTIONS = [
    ("small", "Small · 15 × 15"),
    ("medium", "Medium · 31 × 31"),
    ("large", "Large · 51 × 51"),
    ("xl", "Extra large · 101 × 101"),
    ("custom", "Custom size"),
]
GENERATOR_OPTIONS = [(key, label) for key, label in GENERATOR_LABELS.items()]
ALGORITHM_OPTIONS = [(key, label) for key, label in ALGORITHM_LABELS.items()]
HEURISTIC_OPTIONS = [(key, label) for key, label in HEURISTIC_LABELS.items()]
COMPARE_TABLE_HEIGHT = 196


@dataclass(slots=True)
class SearchSession:
    algorithm: str
    heuristic: str | None
    result: SearchResult
    trace: SearchTraceView
    peak_memory_bytes: int
    index: int = 0
    accumulator: float = 0.0

    @property
    def total(self) -> int:
        return self.trace.total

    @property
    def at_end(self) -> bool:
        return self.index >= max(0, self.total - 1)

    def frame(self, include_values: bool = False) -> SearchFrame:
        return self.trace.frame_at(self.index, include_values=include_values)

    def advance(self, events: int) -> None:
        if self.total:
            self.index = min(self.total - 1, self.index + events)


@dataclass(slots=True)
class GenerationPlayback:
    result: object
    partial: Maze
    events: list
    index: int = 0
    elapsed: float = 0.0
    duration: float = 2.0


class MazeScreen(Screen):
    key = "maze"
    title = "Maze Explorer"
    subtitle = "Generate a grid, navigate it by hand, or trace a search algorithm step by step."

    def __init__(self, app) -> None:
        super().__init__(app)
        self.host = WidgetHost()
        self.config_host = WidgetHost()
        self._config_bases: list[tuple[object, pygame.Rect]] = []
        self._config_labels: list[tuple[str, int, int]] = []
        self._config_offset = 0
        self._config_content_height = 0

        self.width = 31
        self.height = 31
        self.preset = "medium"
        self.generator = "dfs_backtracker"
        self.density = 0.25
        self.seed_text = "42"
        self.weighted = False
        self.guaranteed = True
        self.animate_generation = False
        self.speed = 120.0
        self.mode = "search"
        self.algorithm = "astar"
        self.heuristic = "manhattan"
        self.show_values = False
        self.compare_selected = {"bfs", "dfs", "dijkstra", "astar"}
        self.edit_mode: str | None = None
        self.custom_start: tuple[int, int] | None = None
        self.custom_goal: tuple[int, int] | None = None

        self.maze: Maze | None = None
        self.revision = 0
        self.renderer = MazeRenderer()
        self.session: SearchSession | None = None
        self.compare_sessions: list[SearchSession] = []
        self._playing = False
        self._generation: GenerationPlayback | None = None
        self._seed_used: int | None = None

        self.player = (0, 0)
        self.moves = 0
        self.manual_cost = 0
        self._manual_started_at: float | None = None
        self._manual_finished_at: float | None = None
        self._manual_finished = False
        self._optimal_moves: int | None = None
        self._optimal_cost: int | None = None

        self._config_panel = pygame.Rect(0, 0, 0, 0)
        self._metrics_panel = pygame.Rect(0, 0, 0, 0)
        self._canvas_panel = pygame.Rect(0, 0, 0, 0)
        self._toolbar_panel = pygame.Rect(0, 0, 0, 0)
        self._maze_area = pygame.Rect(0, 0, 0, 0)
        self._single_geometry: MazeGeometry | None = None
        self._compare_table: DataTable | None = None
        self._compare_table_rect = pygame.Rect(0, 0, 0, 0)
        self._seed_input: TextInput | None = None
        self._frame: SearchFrame | None = None
        self._compare_frames: list[SearchFrame] = []

        self._generate(animate=False)

    # ------------------------------------------------------------------
    # Generation and runs
    # ------------------------------------------------------------------
    def _endpoints(self) -> tuple[tuple[int, int], tuple[int, int]]:
        start = self.custom_start or (0, 0)
        goal = self.custom_goal or (self.height - 1, self.width - 1)
        if not (0 <= start[0] < self.height and 0 <= start[1] < self.width):
            start = (0, 0)
        if not (0 <= goal[0] < self.height and 0 <= goal[1] < self.width):
            goal = (self.height - 1, self.width - 1)
        return start, goal

    def _ensure_solvable(self, maze: Maze) -> None:
        """Clear a shortest grid route if custom endpoints are cut off.

        Obstacle generation guarantees the corner-to-corner route, but the
        user may move the start or destination afterwards.  This keeps the
        "guarantee a path" promise without regenerating the whole field.
        """
        if maze.is_solvable():
            return
        from collections import deque

        start = maze.start
        goal = maze.goal
        assert goal is not None
        previous: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
        queue: deque[tuple[int, int]] = deque([start])
        while queue and goal not in previous:
            row, col = queue.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nxt = (row + dr, col + dc)
                if maze.in_bounds(nxt) and nxt not in previous:
                    previous[nxt] = (row, col)
                    queue.append(nxt)
        cursor: tuple[int, int] | None = goal
        while cursor is not None:
            maze.cell(cursor).blocked = False
            cursor = previous.get(cursor)
        self.revision += 1

    def _generate(self, *, animate: bool | None = None) -> None:
        animate = self.animate_generation if animate is None else animate
        seed = parse_seed(self.seed_text)
        if seed is None:
            seed = new_seed()
        self._seed_used = seed
        start, goal = self._endpoints()
        result = generate_maze(
            self.generator,
            self.width,
            self.height,
            seed=seed,
            weighted=self.weighted,
            density=self.density,
            guaranteed_solvable=self.guaranteed,
            record_events=animate,
        )
        maze = result.maze
        maze.start = start
        maze.goal = goal
        for position in (start, goal):
            if maze.cell(position).blocked:
                maze.cell(position).blocked = False
        if self.generator == "random_obstacles" and self.guaranteed:
            self._ensure_solvable(maze)
        if animate and result.events:
            base = Maze(
                self.width,
                self.height,
                start=start,
                goal=goal,
                generator=self.generator,
                seed=seed,
            )
            if self.generator == "random_obstacles":
                base.open_all()
            self._generation = GenerationPlayback(
                result=result,
                partial=base,
                events=result.events,
                duration=2.0,
            )
            self.session = None
            self.compare_sessions = []
            self._playing = False
            return
        self._set_maze(maze)

    def _set_maze(self, maze: Maze) -> None:
        self.maze = maze
        self.revision += 1
        self._generation = None
        self._compute_optimal()
        self._reset_manual()
        self._reset_run(auto_play=True)

    def _compute_optimal(self) -> None:
        if self.maze is None:
            self._optimal_moves = None
            self._optimal_cost = None
            return
        bfs = run_search("bfs", self.maze, record_events=False)
        dijkstra = run_search("dijkstra", self.maze, record_events=False)
        self._optimal_moves = bfs.path_length if bfs.found else None
        self._optimal_cost = dijkstra.path_cost if dijkstra.found else None

    def _make_session(self, algorithm: str, heuristic: str) -> SearchSession:
        assert self.maze is not None
        clean = run_search(
            algorithm, self.maze, heuristic=heuristic, record_events=False
        )
        _, peak = measure_peak_memory(
            lambda: run_search(
                algorithm, self.maze, heuristic=heuristic, record_events=False
            )
        )
        recorded = run_search(
            algorithm, self.maze, heuristic=heuristic, record_events=True
        )
        return SearchSession(
            algorithm=algorithm,
            heuristic=heuristic if algorithm == "astar" else None,
            result=clean,
            trace=SearchTraceView(recorded),
            peak_memory_bytes=peak,
        )

    def _start_search(self) -> None:
        if self.maze is None or self._generation is not None:
            return
        self.session = self._make_session(self.algorithm, self.heuristic)
        self.compare_sessions = []
        self._playing = True

    def _start_compare(self) -> None:
        if self.maze is None or self._generation is not None:
            return
        order = ("bfs", "dfs", "dijkstra", "astar")
        self.compare_sessions = [
            self._make_session(algorithm, self.heuristic)
            for algorithm in order
            if algorithm in self.compare_selected
        ]
        self.session = None
        self._playing = True
        self._update_compare_table()

    def _reset_run(self, *, auto_play: bool = True) -> None:
        if self.mode == "manual":
            self._reset_manual()
        elif self.mode == "search":
            self._start_search()
            self._playing = auto_play
        elif self.mode == "compare":
            self._start_compare()
            self._playing = auto_play

    def _reset_manual(self) -> None:
        self.player = self.maze.start if self.maze else (0, 0)
        self.moves = 0
        self.manual_cost = 0
        self._manual_started_at = None
        self._manual_finished_at = None
        self._manual_finished = False

    def _restart(self) -> None:
        if self.mode == "manual":
            self._reset_manual()
        elif self.mode == "search" and self.session:
            self.session.index = 0
            self.session.accumulator = 0
            self._playing = True
        elif self.mode == "compare":
            for session in self.compare_sessions:
                session.index = 0
                session.accumulator = 0
            self._playing = True

    def _reset_only(self) -> None:
        if self.mode == "manual":
            self._reset_manual()
        elif self.mode == "search" and self.session:
            self.session.index = 0
            self.session.accumulator = 0
            self._playing = False
        elif self.mode == "compare":
            for session in self.compare_sessions:
                session.index = 0
                session.accumulator = 0
            self._playing = False

    def _toggle_play(self) -> None:
        sessions = self.compare_sessions if self.mode == "compare" else ([self.session] if self.session else [])
        if not sessions:
            return
        if all(session.at_end for session in sessions):
            for session in sessions:
                session.index = 0
                session.accumulator = 0
            self._playing = True
            return
        self._playing = not self._playing

    def _step(self, delta: int) -> None:
        sessions = self.compare_sessions if self.mode == "compare" else ([self.session] if self.session else [])
        self._playing = False
        for session in sessions:
            session.index = max(0, min(max(0, session.total - 1), session.index + delta))
            session.accumulator = 0

    def _skip(self) -> None:
        sessions = self.compare_sessions if self.mode == "compare" else ([self.session] if self.session else [])
        self._playing = False
        for session in sessions:
            session.index = max(0, session.total - 1)
            session.accumulator = 0

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def resize(self, rect: pygame.Rect) -> None:
        super().resize(rect)
        self._config_offset = min(self._config_offset, max(0, self._config_content_height - self._config_panel.height))
        self._position_config()

    def build(self) -> None:
        self.host.clear()
        self.config_host.clear()
        self._config_bases.clear()
        self._config_labels.clear()
        self._compare_table = None

        narrow = self.rect.width < 1080
        config_w = 252 if narrow else 276
        metrics_w = 244 if narrow else 272
        self._config_panel = pygame.Rect(self.rect.x, self.rect.y, config_w, self.rect.height)
        self._metrics_panel = pygame.Rect(
            self.rect.right - metrics_w, self.rect.y, metrics_w, self.rect.height
        )
        gap = 14
        main_left = self._config_panel.right + gap
        main_width = self.rect.right - main_left
        if self.mode == "compare":
            toolbar_y = self.rect.bottom - COMPARE_TABLE_HEIGHT - 10 - 52
            self._toolbar_panel = pygame.Rect(main_left, toolbar_y, main_width, 52)
            self._canvas_panel = pygame.Rect(
                main_left,
                self.rect.y,
                main_width,
                toolbar_y - self.rect.y - 10,
            )
        else:
            self._canvas_panel = pygame.Rect(
                main_left,
                self.rect.y,
                self._metrics_panel.left - main_left - gap,
                self.rect.height - 52 - 10,
            )
            self._toolbar_panel = pygame.Rect(
                self._canvas_panel.x,
                self._canvas_panel.bottom + 10,
                self._canvas_panel.width,
                52,
            )
        self._build_config()
        self._build_toolbar()
        if self.mode == "compare":
            self._build_compare_table()

    def _build_config(self) -> None:
        panel = self._config_panel
        x = panel.x + 14
        w = panel.width - 28
        y = panel.y + 14

        def add(widget):
            self.config_host.add(widget)
            self._config_bases.append((widget, widget.rect.copy()))

        def label(text: str, y_position: int) -> None:
            self._config_labels.append((text, x, y_position))

        label("Configuration", y)
        y += 22
        add(
            SegmentedControl(
                (x, y, w, 30),
                [("manual", "Manual"), ("search", "Search"), ("compare", "Compare")],
                self.mode,
                self._on_mode,
                tooltip="Manual navigation, single-algorithm trace, or side-by-side comparison.",
            )
        )
        y += 40

        add(
            Select(
                (x, y, w, 48),
                "Maze size",
                PRESET_OPTIONS,
                self.preset,
                self._on_preset,
                tooltip="Presets set both dimensions. Use the steppers for custom sizes.",
            )
        )
        y += 54
        add(
            Stepper(
                (x, y, w, 28),
                "Width",
                self.width,
                5,
                151,
                self._on_width,
                tooltip="Number of columns (5–151).",
            )
        )
        y += 30
        add(
            Stepper(
                (x, y, w, 28),
                "Height",
                self.height,
                5,
                151,
                self._on_height,
                tooltip="Number of rows (5–151).",
            )
        )
        y += 34

        add(
            Select(
                (x, y, w, 48),
                "Generation method",
                GENERATOR_OPTIONS,
                self.generator,
                self._on_generator,
                tooltip="Perfect generators carve a spanning tree. Obstacles create cycles.",
            )
        )
        y += 54

        if self.generator == "random_obstacles":
            add(
                Slider(
                    (x, y, w, 40),
                    "Obstacle density",
                    0.05,
                    0.55,
                    self.density,
                    self._on_density,
                    step=0.01,
                    formatter=lambda value: f"{value * 100:.0f}%",
                    tooltip="Fraction of cells blocked. Guaranteed-solvable mode may place fewer.",
                )
            )
            y += 44
            add(
                Toggle(
                    (x, y, w, 26),
                    "Guarantee a path",
                    self.guaranteed,
                    self._on_guaranteed,
                    tooltip="Keep the start and destination connected. Disable to study unreachable cases.",
                )
            )
            y += 30

        self._seed_input = TextInput(
            (x, y, w - 64, 48),
            "Seed",
            self.seed_text,
            self._on_seed,
            placeholder="blank = random",
            tooltip="Reproducible generation and weights. Leave blank for a random seed.",
        )
        add(self._seed_input)
        add(
            Button(
                (x + w - 58, y + 18, 58, 30),
                "New",
                self._new_seed,
                variant="secondary",
                tooltip="Generate a fresh random seed.",
            )
        )
        y += 54

        add(
            Toggle(
                (x, y, w, 26),
                "Weighted traversal",
                self.weighted,
                self._on_weighted,
                tooltip="Assign entry costs 1–9. BFS still minimises moves, not cost.",
            )
        )
        y += 28
        add(
            Toggle(
                (x, y, w, 26),
                "Animate generation",
                self.animate_generation,
                self._on_animate,
                tooltip="Replay carving events instead of showing the finished maze.",
            )
        )
        y += 30
        add(
            Slider(
                (x, y, w, 40),
                "Animation speed",
                10,
                400,
                self.speed,
                self._on_speed,
                step=10,
                formatter=lambda value: f"{value:.0f} ev/s",
                tooltip="Recorded events replayed per second. Execution time is measured separately.",
            )
        )
        y += 46

        label("Placement", y)
        y += 18
        button_w = (w - 8) // 3
        for index, (button_label, placement_mode) in enumerate(
            (("Start", "start"), ("Goal", "goal"), ("Corners", "corners"))
        ):
            variant = "primary" if self.edit_mode == placement_mode else "secondary"
            add(
                Button(
                    (x + index * (button_w + 4), y, button_w, 28),
                    button_label,
                    lambda m=placement_mode: self._on_placement(m),
                    variant=variant,
                    tooltip="Click a cell to place the start." if placement_mode == "start" else (
                        "Click a cell to place the destination." if placement_mode == "goal" else "Reset both to opposite corners."
                    ),
                )
            )
        y += 36

        if self.mode == "search":
            add(
                Select(
                    (x, y, w, 48),
                    "Algorithm",
                    ALGORITHM_OPTIONS,
                    self.algorithm,
                    self._on_algorithm,
                    tooltip="BFS, DFS, Dijkstra, or A*.",
                )
            )
            y += 54
            if self.algorithm == "astar":
                add(
                    Select(
                        (x, y, w, 48),
                        "A* heuristic",
                        HEURISTIC_OPTIONS,
                        self.heuristic,
                        self._on_heuristic,
                        tooltip="All bundled heuristics are admissible for 4-directional movement with costs ≥ 1.",
                    )
                )
                y += 54
            add(
                Toggle(
                    (x, y, w, 26),
                    "Show g / f values",
                    self.show_values,
                    self._on_show_values,
                    tooltip="Display distance or priority values on cells large enough to read.",
                )
            )
            y += 32
        elif self.mode == "compare":
            label("Algorithms", y)
            y += 18
            half = (w - 8) // 2
            for index, algorithm in enumerate(("bfs", "dfs", "dijkstra", "astar")):
                col = index % 2
                row = index // 2
                add(
                    Checkbox(
                        (x + col * (half + 8), y + row * 26, half, 24),
                        ALGORITHM_LABELS[algorithm].replace(" Search", ""),
                        algorithm in self.compare_selected,
                        lambda value, a=algorithm: self._on_compare_toggle(a, value),
                        tooltip="Run this algorithm on the identical maze.",
                    )
                )
            y += 58
            if "astar" in self.compare_selected:
                add(
                    Select(
                        (x, y, w, 48),
                        "A* heuristic",
                        HEURISTIC_OPTIONS,
                        self.heuristic,
                        self._on_heuristic,
                        tooltip="Applied only to the A* panel.",
                    )
                )
                y += 54
            add(
                Toggle(
                    (x, y, w, 26),
                    "Show g / f values",
                    self.show_values,
                    self._on_show_values,
                )
            )
            y += 32
        else:
            label("Arrow keys or WASD to move.", y)
            y += 20

        y += 4
        add(
            Button(
                (x, y, w, 32),
                "Generate maze",
                lambda: self._generate(),
                variant="primary",
                icon="generate",
                shortcut="G",
                tooltip="Generate a new maze with the current configuration (G).",
            )
        )
        y += 38
        add(
            Button(
                (x, y, w, 30),
                "Save maze",
                self._save_maze,
                variant="secondary",
                icon="save",
                tooltip="Save the current maze as JSON in saved_mazes/.",
            )
        )
        y += 36
        self._config_content_height = y - panel.y + 8

    def _build_toolbar(self) -> None:
        panel = self._toolbar_panel
        y = panel.y + 11
        x = panel.x + 10
        if self.mode == "manual":
            self.host.add(
                Button(
                    (x, y, 84, 30),
                    "Restart",
                    self._reset_manual,
                    variant="secondary",
                    icon="restart",
                    shortcut="R",
                    tooltip="Return the player to the start and reset the timer.",
                )
            )
            self.host.add(
                Button(
                    (x + 90, y, 74, 30),
                    "Reset",
                    self._reset_only,
                    variant="ghost",
                    icon="reset",
                    tooltip="Clear the current manual run.",
                )
            )
        else:
            playing = self._playing
            label = "Pause" if playing else "Play"
            icon = "pause" if playing else "play"
            self.host.add(
                Button(
                    (x, y, 88, 30),
                    label,
                    self._toggle_play,
                    variant="primary",
                    icon=icon,
                    shortcut="Space",
                    tooltip="Play or pause the recorded event stream (Space).",
                )
            )
            x += 94
            for icon_name, callback, tip in (
                ("prev", lambda: self._step(-1), "Previous step (P)"),
                ("next", lambda: self._step(1), "Next step (N)"),
                ("restart", self._restart, "Restart animation (R)"),
                ("skip", self._skip, "Skip to completion (S)"),
            ):
                self.host.add(
                    IconButton(
                        (x, y, 30, 30),
                        icon_name,
                        callback,
                        tooltip=tip,
                        variant="toolbar",
                    )
                )
                x += 34
            self.host.add(
                Button(
                    (x + 4, y, 66, 30),
                    "Reset",
                    self._reset_only,
                    variant="ghost",
                    icon="reset",
                    tooltip="Return to the first event and pause.",
                )
            )

    def _build_compare_table(self) -> None:
        main_left = self._config_panel.right + 14
        main_width = self.rect.right - main_left
        table_rect = pygame.Rect(
            main_left,
            self.rect.bottom - COMPARE_TABLE_HEIGHT,
            main_width,
            COMPARE_TABLE_HEIGHT,
        )
        self._compare_table_rect = table_rect
        self._compare_table = DataTable(
            table_rect.inflate(-2, -2),
            [
                Column("algorithm", "Algorithm", 142),
                Column("found", "Found", 56),
                Column("expanded", "Expanded", 74, "right"),
                Column("discovered", "Discovered", 82, "right"),
                Column("frontier", "Max frontier", 88, "right"),
                Column("path", "Path", 52, "right"),
                Column("cost", "Cost", 52, "right"),
                Column("memory", "Memory", 78, "right"),
                Column("time", "Runtime", 82, "right"),
            ],
            row_height=28,
            empty_message="Select at least one algorithm.",
        )
        self.host.add(self._compare_table)
        self._update_compare_table()

    def _update_compare_table(self) -> None:
        if self._compare_table is None:
            return
        rows = []
        for session in self.compare_sessions:
            result = session.result
            label = ALGORITHM_LABELS[session.algorithm].replace(" Search", "")
            if session.algorithm == "astar":
                label += f" · {HEURISTIC_LABELS.get(session.heuristic or '', '')}"
            rows.append(
                {
                    "algorithm": label,
                    "found": "Yes" if result.found else "No",
                    "expanded": format_number(result.expanded),
                    "discovered": format_number(result.discovered),
                    "frontier": format_number(result.max_frontier),
                    "path": format_number(result.path_length) if result.found else "—",
                    "cost": format_number(result.path_cost) if result.found else "—",
                    "memory": format_bytes(session.peak_memory_bytes),
                    "time": format_duration_ns(result.elapsed_ns),
                }
            )
        self._compare_table.set_rows(rows)

    # ------------------------------------------------------------------
    # Callbacks
    # ------------------------------------------------------------------
    def _on_mode(self, value: str) -> None:
        self.mode = value
        self.edit_mode = None
        self.build()
        self._reset_run(auto_play=True)

    def _on_preset(self, value: str) -> None:
        self.preset = value
        if value in SIZE_PRESETS:
            self.width, self.height = SIZE_PRESETS[value]
            self.custom_start = None
            self.custom_goal = None
            self._generate(animate=False)
        self.build()

    def _on_width(self, value: int) -> None:
        self.width = value
        self.preset = "custom"
        self.custom_start = None
        self.custom_goal = None
        self._generate(animate=False)
        self.build()

    def _on_height(self, value: int) -> None:
        self.height = value
        self.preset = "custom"
        self.custom_start = None
        self.custom_goal = None
        self._generate(animate=False)
        self.build()

    def _on_generator(self, value: str) -> None:
        self.generator = value
        self.build()
        self._generate(animate=self.animate_generation)

    def _on_density(self, value: float) -> None:
        self.density = value

    def _on_guaranteed(self, value: bool) -> None:
        self.guaranteed = value
        self._generate(animate=False)

    def _on_seed(self, value: str) -> None:
        self.seed_text = value

    def _new_seed(self) -> None:
        self.seed_text = str(new_seed())
        if self._seed_input is not None:
            self._seed_input.value = self.seed_text
        self._generate(animate=self.animate_generation)

    def _on_weighted(self, value: bool) -> None:
        self.weighted = value
        self._generate(animate=False)

    def _on_animate(self, value: bool) -> None:
        self.animate_generation = value

    def _on_speed(self, value: float) -> None:
        self.speed = value

    def _on_show_values(self, value: bool) -> None:
        self.show_values = value

    def _on_algorithm(self, value: str) -> None:
        self.algorithm = value
        self.build()
        self._start_search()

    def _on_heuristic(self, value: str) -> None:
        self.heuristic = value
        if self.mode == "compare":
            self._start_compare()
        else:
            self._start_search()

    def _on_compare_toggle(self, algorithm: str, enabled: bool) -> None:
        if enabled:
            self.compare_selected.add(algorithm)
        else:
            self.compare_selected.discard(algorithm)
        self.build()
        self._start_compare()

    def _on_placement(self, mode: str) -> None:
        if mode == "corners":
            self.custom_start = None
            self.custom_goal = None
            self.edit_mode = None
            if self.maze is not None:
                self.maze.start = (0, 0)
                self.maze.goal = (self.height - 1, self.width - 1)
                self.revision += 1
                self._compute_optimal()
                self._reset_manual()
                self._reset_run(auto_play=True)
            self.build()
            return
        self.edit_mode = None if self.edit_mode == mode else mode
        self.build()

    def _save_maze(self) -> None:
        if self.maze is None:
            return
        stamp = time.strftime("%Y%m%d-%H%M%S")
        root = Path(__file__).resolve().parents[3]
        path = (
            root
            / "saved_mazes"
            / f"maze_{self.width}x{self.height}_seed{self._seed_used}_{stamp}.json"
        )
        self.maze.save(path)
        self.app.toast(f"Saved {path.name}")

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> bool:
        if TextInput.active is None and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_g:
                self._generate()
                return True
            if self.mode in ("search", "compare"):
                if event.key == pygame.K_SPACE:
                    self._toggle_play()
                    return True
                if event.key == pygame.K_n:
                    self._step(1)
                    return True
                if event.key == pygame.K_p:
                    self._step(-1)
                    return True
                if event.key == pygame.K_r:
                    self._restart()
                    return True
                if event.key == pygame.K_s:
                    self._skip()
                    return True
            elif self.mode == "manual" and event.key == pygame.K_r:
                self._reset_manual()
                return True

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

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.edit_mode and self.mode != "compare" and self._maze_area.collidepoint(event.pos):
                geometry = self._single_geometry
                if geometry is not None and self.maze is not None:
                    position = geometry.position_at(event.pos)
                    if position is not None:
                        if self.maze.cell(position).blocked:
                            self.app.toast("That cell is a wall. Choose an open cell.")
                        else:
                            if self.edit_mode == "start":
                                self.maze.start = position
                                self.custom_start = position
                            else:
                                self.maze.goal = position
                                self.custom_goal = position
                            self.edit_mode = None
                            self.revision += 1
                            self._compute_optimal()
                            self._reset_manual()
                            self._reset_run(auto_play=True)
                            self.build()
                        return True

        if self.mode == "manual" and TextInput.active is None and event.type == pygame.KEYDOWN:
            directions = {
                pygame.K_UP: (-1, 0),
                pygame.K_w: (-1, 0),
                pygame.K_DOWN: (1, 0),
                pygame.K_s: (1, 0),
                pygame.K_LEFT: (0, -1),
                pygame.K_a: (0, -1),
                pygame.K_RIGHT: (0, 1),
                pygame.K_d: (0, 1),
            }
            if event.key in directions and not self._manual_finished:
                dr, dc = directions[event.key]
                target = (self.player[0] + dr, self.player[1] + dc)
                if (
                    self.maze is not None
                    and self.maze.in_bounds(target)
                    and self.maze.is_open_between(self.player, target)
                ):
                    if self._manual_started_at is None:
                        self._manual_started_at = time.monotonic()
                    self.player = target
                    self.moves += 1
                    self.manual_cost += self.maze.enter_cost(target)
                    if target == self.maze.goal:
                        self._manual_finished = True
                        self._manual_finished_at = time.monotonic()
                        optimal = self._optimal_moves
                        if optimal is not None:
                            extra = self.moves - optimal
                            suffix = "optimal" if extra == 0 else f"{extra} over optimal"
                            self.app.toast(f"Destination reached · {self.moves} moves ({suffix})")
                return True
        return False

    def _position_config(self) -> None:
        for widget, base in self._config_bases:
            widget.rect.y = base.y - self._config_offset

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(self, dt: float) -> None:
        if self._generation is not None:
            playback = self._generation
            playback.elapsed += dt
            fraction = min(1.0, playback.elapsed / max(0.1, playback.duration))
            target = int(len(playback.events) * fraction)
            if target > playback.index:
                for event in playback.events[playback.index : target]:
                    from algomaze.core.events import GenerationEventKind

                    if event.kind is GenerationEventKind.CARVE and event.other is not None:
                        playback.partial.carve(event.position, event.other)
                    elif event.kind is GenerationEventKind.BLOCK:
                        if event.position not in (playback.partial.start, playback.partial.goal):
                            playback.partial.cell(event.position).blocked = True
                playback.index = target
                self.revision += 1
            if fraction >= 1.0:
                self._set_maze(playback.result.maze)
            return

        sessions = (
            self.compare_sessions
            if self.mode == "compare"
            else ([self.session] if self.session else [])
        )
        if not sessions or not self._playing:
            return
        all_done = True
        for session in sessions:
            session.accumulator += dt * self.speed
            steps = int(session.accumulator)
            session.accumulator -= steps
            if steps:
                session.advance(steps)
            if not session.at_end:
                all_done = False
        if all_done:
            self._playing = False

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        self._draw_config(surface)
        if self.mode == "compare":
            self._draw_compare(surface)
        else:
            self._draw_canvas(surface)
            self._draw_metrics(surface)
            self._draw_toolbar(surface)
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
            draw_text(
                surface,
                text.upper() if text in {"Configuration", "Placement", "Algorithms"} else text,
                fonts().get(
                    theme.type.micro,
                    "semibold" if text in {"Configuration", "Placement", "Algorithms"} else "regular",
                ),
                theme.palette.text_faint if text in {"Configuration", "Placement", "Algorithms"} else theme.palette.text_muted,
                (lx, ly - self._config_offset),
            )
        self.config_host.draw_widgets(surface, theme)
        surface.set_clip(previous)
        max_offset = max(0, self._config_content_height - panel.height)
        if max_offset > 0:
            track = pygame.Rect(panel.right - 7, panel.y + 10, 4, panel.height - 20)
            pygame.draw.rect(surface, theme.palette.border, track, border_radius=2)
            thumb_height = max(28, int(track.height * panel.height / self._config_content_height))
            thumb_y = track.y + int((track.height - thumb_height) * self._config_offset / max_offset)
            pygame.draw.rect(
                surface,
                theme.palette.border_strong,
                (track.x, thumb_y, 4, thumb_height),
                border_radius=2,
            )

    def _draw_canvas(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        panel = self._canvas_panel
        self.panel(surface, panel)
        header_y = panel.y + 14
        draw_text(
            surface,
            "Maze",
            fonts().get(theme.type.body_large, "semibold"),
            palette.text,
            (panel.x + 14, header_y),
        )
        badges_x = panel.x + 64
        if self.maze is not None:
            badges_x += draw_badge(
                surface,
                (badges_x, header_y - 2),
                f"{self.maze.width} × {self.maze.height}",
                theme,
                color=palette.text_muted,
            ).width + 6
            generator_label = GENERATOR_LABELS.get(self.maze.generator, self.maze.generator)
            badges_x += draw_badge(
                surface,
                (badges_x, header_y - 2),
                generator_label,
                theme,
                color=palette.text_muted,
            ).width + 6
            if self.generator == "random_obstacles":
                badges_x += draw_badge(
                    surface,
                    (badges_x, header_y - 2),
                    f"obstacles {self.maze.count_blocked()}",
                    theme,
                    color=palette.text_muted,
                ).width + 6
            if self.maze.weighted:
                draw_badge(
                    surface,
                    (badges_x, header_y - 2),
                    "weighted",
                    theme,
                    color=palette.warning,
                )
        seed_label = f"seed {self._seed_used}" if self._seed_used is not None else ""
        draw_text(
            surface,
            seed_label,
            fonts().get(theme.type.micro),
            palette.text_faint,
            (panel.right - 14, header_y + 2),
            anchor="topright",
        )

        self._maze_area = pygame.Rect(
            panel.x + 10,
            panel.y + 40,
            panel.width - 20,
            panel.height - 50,
        )
        if self._generation is not None:
            maze = self._generation.partial
            self._single_geometry = self.renderer.draw(
                surface,
                maze,
                self._maze_area,
                theme,
                player=None,
                revision=self.revision,
                highlight_path=False,
            )
            progress = min(1.0, self._generation.elapsed / max(0.1, self._generation.duration))
            overlay = pygame.Rect(
                self._maze_area.centerx - 120,
                self._maze_area.bottom - 44,
                240,
                28,
            )
            pygame.draw.rect(surface, palette.surface_alt, overlay, border_radius=theme.radii.md)
            pygame.draw.rect(surface, palette.border, overlay, width=1, border_radius=theme.radii.md)
            pygame.draw.rect(
                surface,
                palette.accent,
                (overlay.x + 8, overlay.centery - 2, int((overlay.width - 16) * progress), 4),
                border_radius=2,
            )
            draw_text(
                surface,
                "Generating…",
                fonts().get(theme.type.micro, "medium"),
                palette.text_muted,
                (overlay.centerx, overlay.y - 10),
                anchor="midbottom",
            )
        elif self.maze is not None:
            frame = None
            player = None
            if self.mode == "manual":
                player = self.player
            elif self.mode == "search" and self.session is not None:
                frame = self.session.frame(include_values=self.show_values)
                self._frame = frame
            self._single_geometry = self.renderer.draw(
                surface,
                self.maze,
                self._maze_area,
                theme,
                frame=frame,
                player=player,
                show_values=self.show_values,
                revision=self.revision,
            )
            if self.mode == "search" and self.session is not None and self.session.result.found:
                if self.session.at_end:
                    draw_badge(
                        surface,
                        (self._maze_area.right - 76, self._maze_area.y + 6),
                        "path found",
                        theme,
                        color=palette.success,
                        filled=True,
                    )
            elif self.mode == "search" and self.session is not None:
                if self.session.at_end:
                    draw_badge(
                        surface,
                        (self._maze_area.right - 82, self._maze_area.y + 6),
                        "no path",
                        theme,
                        color=palette.danger,
                        filled=True,
                    )
            if self.edit_mode:
                hint = f"Click an open cell to set the {self.edit_mode}."
                draw_text(
                    surface,
                    hint,
                    fonts().get(theme.type.caption),
                    palette.text_muted,
                    (self._maze_area.centerx, self._maze_area.bottom - 4),
                    anchor="midbottom",
                )

    def _draw_toolbar(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        panel = self._toolbar_panel
        self.draw_toolbar(surface, panel)
        if self.mode == "manual":
            elapsed = self._manual_elapsed()
            draw_text(
                surface,
                f"{self.moves} moves  ·  {elapsed:.1f}s  ·  "
                + ("complete" if self._manual_finished else "in progress"),
                fonts().get(theme.type.caption),
                palette.text_muted,
                (panel.right - 12, panel.centery),
                anchor="midright",
            )
            return
        sessions = self.compare_sessions if self.mode == "compare" else ([self.session] if self.session else [])
        if not sessions:
            return
        if self.mode == "compare":
            progress = min((session.index + 1) / max(1, session.total) for session in sessions)
            step_text = f"{int(progress * 100)}%"
        else:
            session = sessions[0]
            progress = (session.index + 1) / max(1, session.total)
            step_text = f"{session.index + 1:,} / {session.total:,}"
        bar_x = panel.x + 316
        bar_width = panel.right - bar_x - 96
        track = pygame.Rect(bar_x, panel.centery - 2, max(40, bar_width), 4)
        pygame.draw.rect(surface, palette.surface_alt, track, border_radius=2)
        pygame.draw.rect(surface, palette.border, track, width=1, border_radius=2)
        fill = pygame.Rect(track.x, track.y, int(track.width * progress), 4)
        if fill.width:
            pygame.draw.rect(surface, palette.accent, fill, border_radius=2)
        draw_text(
            surface,
            step_text,
            fonts().get(theme.type.micro, "medium"),
            palette.text_muted,
            (panel.right - 12, panel.centery),
            anchor="midright",
        )

    def _manual_elapsed(self) -> float:
        if self._manual_started_at is None:
            return 0.0
        end = self._manual_finished_at or time.monotonic()
        return max(0.0, end - self._manual_started_at)

    def _draw_metrics(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        panel = self._metrics_panel
        self.panel(surface, panel)
        x = panel.x + 14
        y = panel.y + 14
        draw_text(
            surface,
            "Run metrics" if self.mode == "search" else "Manual run",
            fonts().get(theme.type.body_large, "semibold"),
            palette.text,
            (x, y),
        )
        y += 28

        if self.mode == "manual":
            self._draw_manual_metrics(surface, x, y)
            return

        session = self.session
        if session is None:
            draw_text(
                surface,
                "Generate a maze to begin.",
                fonts().get(theme.type.small),
                palette.text_faint,
                (x, y),
            )
            return
        frame = self._frame or session.frame()
        result = session.result
        status = "Complete" if session.at_end else ("Exploring" if self._playing else "Paused")
        if session.at_end and not result.found:
            status = "No path"
        status_color = palette.success if result.found and session.at_end else (
            palette.danger if session.at_end else palette.accent
        )
        draw_badge(surface, (x, y), status, theme, color=status_color, filled=session.at_end)
        algorithm_label = ALGORITHM_LABELS[session.algorithm].replace(" Search", "")
        if session.algorithm == "astar":
            algorithm_label += f" · {HEURISTIC_LABELS.get(session.heuristic or '', '')}"
        draw_text(
            surface,
            algorithm_label,
            fonts().get(theme.type.small, "medium"),
            palette.text,
            (x, y + 26),
        )
        y += 56

        live_expanded = len(frame.visited)
        live_frontier = len(frame.frontier)
        live_discovered = live_expanded + live_frontier
        rows = [
            ("Expanded", format_number(live_expanded)),
            ("Frontier", format_number(live_frontier)),
            ("Discovered", format_number(live_discovered)),
            ("Max frontier", format_number(result.max_frontier)),
            ("Path length", format_number(result.path_length) if result.found else "—"),
            ("Path cost", format_number(result.path_cost) if result.found else "—"),
            ("Execution", format_duration_ns(result.elapsed_ns)),
            ("Peak memory", format_bytes(session.peak_memory_bytes)),
        ]
        y = self._metric_rows(surface, x, y, panel.width - 28, rows)
        y += 6

        if frame.event is not None:
            event = frame.event
            detail = f"Event {frame.index + 1:,} / {session.total:,}"
            if event.position is not None:
                detail += f"  ·  ({event.position[0]}, {event.position[1]})"
            if event.distance is not None:
                detail += f"  ·  g={event.distance:g}"
            if event.priority is not None:
                detail += f"  ·  f={event.priority:g}"
            draw_text(
                surface,
                detail,
                fonts().get(theme.type.micro),
                palette.text_muted,
                (x, y),
            )
            y += 20

        y += 6
        self.section_title(surface, "Legend", x, y)
        y += 18
        self._draw_legend(surface, x, y, panel.width - 28)
        y += 78
        note_font = fonts().get(theme.type.micro)
        for note in (
            "Expanded = processed nodes. Discovered = ever added to the frontier.",
            "Cost sums entered weights; it is not the same as path length.",
        ):
            for line in wrap_text(note_font, note, panel.width - 28):
                draw_text(surface, line, note_font, palette.text_faint, (x, y))
                y += 14
            y += 2

    def _draw_manual_metrics(self, surface: pygame.Surface, x: int, y: int) -> None:
        theme = self.theme
        palette = theme.palette
        elapsed = self._manual_elapsed()
        status = "Complete" if self._manual_finished else ("Moving" if self.moves else "Ready")
        draw_badge(
            surface,
            (x, y),
            status,
            theme,
            color=palette.success if self._manual_finished else palette.accent,
            filled=self._manual_finished,
        )
        y += 28
        rows = [
            ("Position", f"({self.player[0]}, {self.player[1]})"),
            ("Destination", f"({self.maze.goal[0]}, {self.maze.goal[1]})" if self.maze else "—"),
            ("Moves", format_number(self.moves)),
            ("Elapsed", f"{elapsed:.1f} s"),
            ("Your cost", format_number(self.manual_cost)),
            ("Optimal moves", format_number(self._optimal_moves) if self._optimal_moves is not None else "—"),
            ("Optimal cost", format_number(self._optimal_cost) if self._optimal_cost is not None else "—"),
        ]
        y = self._metric_rows(surface, x, y, self._metrics_panel.width - 28, rows)
        if self._manual_finished and self._optimal_moves is not None:
            extra = self.moves - self._optimal_moves
            message = "You matched the optimal move count." if extra == 0 else f"{extra} moves above optimal."
            draw_text(
                surface,
                message,
                fonts().get(theme.type.caption),
                palette.text_muted,
                (x, y + 8),
            )
        y += 46
        self.section_title(surface, "Controls", x, y)
        y += 18
        for key, label in (("↑ ↓ ← →", "Move"), ("W A S D", "Move"), ("R", "Restart")):
            draw_text(
                surface,
                key,
                fonts().get(theme.type.micro, "medium"),
                palette.text_muted,
                (x, y),
            )
            draw_text(
                surface,
                label,
                fonts().get(theme.type.micro),
                palette.text_faint,
                (x + 74, y),
            )
            y += 18
        y += 10
        self.section_title(surface, "Legend", x, y)
        y += 18
        self._draw_legend(surface, x, y, self._metrics_panel.width - 28)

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
        font = fonts().get(theme.type.small)
        value_font = fonts().get(theme.type.small, "medium")
        for label, value in rows:
            pygame.draw.line(
                surface,
                palette.border,
                (x, y + 21),
                (x + width, y + 21),
            )
            draw_text(surface, label, font, palette.text_muted, (x, y + 4))
            draw_text(
                surface,
                value,
                value_font,
                palette.text,
                (x + width, y + 4),
                anchor="topright",
            )
            y += 24
        return y

    def _draw_legend(self, surface: pygame.Surface, x: int, y: int, width: int) -> None:
        theme = self.theme
        palette = theme.palette
        items = [
            ("Visited", palette.cell_visited),
            ("Frontier", palette.cell_frontier),
            ("Current", palette.cell_current),
            ("Path", palette.cell_path),
            ("Start", palette.cell_start),
            ("Goal", palette.cell_goal),
            ("Wall", palette.wall),
        ]
        font = fonts().get(theme.type.micro)
        column_width = width // 2
        for index, (label, color) in enumerate(items):
            col = index % 2
            row = index // 2
            sx = x + col * column_width
            sy = y + row * 20
            pygame.draw.rect(surface, color, (sx, sy + 3, 9, 9), border_radius=2)
            draw_text(surface, label, font, palette.text_muted, (sx + 15, sy))

    def _draw_compare(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        main_left = self._config_panel.right + 14
        main_width = self.rect.right - main_left
        table_height = COMPARE_TABLE_HEIGHT
        toolbar_height = 62
        grid_height = self.rect.height - table_height - toolbar_height - 10
        sessions = self.compare_sessions
        if not sessions:
            rect = pygame.Rect(main_left, self.rect.y, main_width, self.rect.height - table_height - toolbar_height)
            self.panel(surface, rect)
            draw_text(
                surface,
                "Select at least one algorithm to compare.",
                fonts().get(theme.type.body),
                palette.text_faint,
                rect.center,
                anchor="center",
            )
            self._draw_toolbar(surface)
            self.panel(surface, self._compare_table_rect)
            return
        columns = 2 if len(sessions) > 1 else 1
        rows = math.ceil(len(sessions) / columns)
        gap = 10
        cell_w = (main_width - gap * (columns - 1)) / columns
        cell_h = (grid_height - gap * (rows - 1)) / rows
        frames = []
        for index, session in enumerate(sessions):
            col = index % columns
            row = index // columns
            rect = pygame.Rect(
                int(main_left + col * (cell_w + gap)),
                int(self.rect.y + row * (cell_h + gap)),
                int(cell_w),
                int(cell_h),
            )
            self.panel(surface, rect)
            label = ALGORITHM_LABELS[session.algorithm].replace(" Search", "")
            if session.algorithm == "astar":
                label += f" · {HEURISTIC_LABELS.get(session.heuristic or '', '')}"
            draw_text(
                surface,
                label,
                fonts().get(theme.type.small, "semibold"),
                palette.text,
                (rect.x + 12, rect.y + 10),
            )
            frame = session.frame(include_values=self.show_values)
            frames.append(frame)
            live = f"{len(frame.visited):,} expanded · {len(frame.frontier):,} frontier"
            draw_text(
                surface,
                live,
                fonts().get(theme.type.micro),
                palette.text_faint,
                (rect.x + 12, rect.y + 28),
            )
            status = "done" if session.at_end else ("running" if self._playing else "paused")
            color = palette.success if session.at_end and session.result.found else (
                palette.danger if session.at_end else palette.text_muted
            )
            draw_badge(
                surface,
                (rect.right - 72, rect.y + 9),
                status,
                theme,
                color=color,
            )
            maze_area = pygame.Rect(
                rect.x + 8,
                rect.y + 44,
                rect.width - 16,
                rect.height - 52,
            )
            self.renderer.draw(
                surface,
                self.maze,
                maze_area,
                theme,
                frame=frame,
                show_values=self.show_values,
                revision=self.revision,
            )
        self._compare_frames = frames
        self._draw_toolbar(surface)
        self.panel(surface, self._compare_table_rect)

    def shortcuts(self) -> list[tuple[str, str]]:
        return [
            ("G", "Generate maze"),
            ("Space", "Play / pause"),
            ("N / P", "Next / previous step"),
            ("R", "Restart"),
            ("S", "Skip to completion"),
            ("Arrows", "Manual movement"),
        ]
