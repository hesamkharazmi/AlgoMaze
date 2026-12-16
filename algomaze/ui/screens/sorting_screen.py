"""Sorting Visualizer screen with step-forward and step-back replay."""

from __future__ import annotations

import time
from dataclasses import dataclass

import pygame

from algomaze.algorithms.sorting import (
    DISTRIBUTION_LABELS,
    SORT_LABELS,
    generate_values,
    run_sort,
)
from algomaze.core.metrics import SortResult
from algomaze.ui.components.base import WidgetHost
from algomaze.ui.components.controls import (
    Button,
    IconButton,
    Select,
    Slider,
    TextInput,
)
from algomaze.ui.components.primitives import draw_badge, draw_text, wrap_text
from algomaze.ui.screens.base import Screen
from algomaze.ui.theme import fonts
from algomaze.utils.formatting import (
    format_bytes,
    format_duration_ns,
    format_number,
)
from algomaze.utils.rng import new_seed, parse_seed
from algomaze.utils.timing import measure_peak_memory
from algomaze.visualization.sorting_renderer import SortingRenderer
from algomaze.visualization.trace import SortFrame, SortReplay

ALGORITHM_OPTIONS = [(key, label) for key, label in SORT_LABELS.items()]
DISTRIBUTION_OPTIONS = [(key, label) for key, label in DISTRIBUTION_LABELS.items()]


@dataclass(slots=True)
class SortSession:
    """One recorded sorting run plus the memory measurement."""

    result: SortResult
    replay: SortReplay
    peak_memory_bytes: int
    index: int = -1
    accumulator: float = 0.0

    @property
    def total(self) -> int:
        return self.replay.total

    @property
    def at_end(self) -> bool:
        return self.index >= max(0, self.total - 1)

    def frame(self) -> SortFrame:
        return self.replay.frame_at(self.index)

    def advance(self, events: int) -> None:
        if self.total:
            self.index = min(self.total - 1, self.index + events)


class SortingScreen(Screen):
    key = "sorting"
    title = "Sorting Visualizer"
    subtitle = "Compare how five classic sorts move data, one recorded event at a time."

    def __init__(self, app) -> None:
        super().__init__(app)
        self.host = WidgetHost()
        self.config_host = WidgetHost()
        self._config_bases: list[tuple[object, pygame.Rect]] = []
        self._config_labels: list[tuple[str, int, int]] = []
        self._config_offset = 0
        self._config_content_height = 0

        self.algorithm = "bubble"
        self.size = 64
        self.distribution = "random"
        self.seed_text = "7"
        self.speed = 180.0
        self._seed_used: int | None = None

        self.values: list[int] = []
        self.session: SortSession | None = None
        self._playing = False
        self.renderer = SortingRenderer()

        self._config_panel = pygame.Rect(0, 0, 0, 0)
        self._metrics_panel = pygame.Rect(0, 0, 0, 0)
        self._canvas_panel = pygame.Rect(0, 0, 0, 0)
        self._toolbar_panel = pygame.Rect(0, 0, 0, 0)
        self._bars_area = pygame.Rect(0, 0, 0, 0)
        self._seed_input: TextInput | None = None
        self._frame: SortFrame | None = None

        self._generate()

    # ------------------------------------------------------------------
    # Data
    # ------------------------------------------------------------------
    def _generate(self) -> None:
        seed = parse_seed(self.seed_text)
        if seed is None:
            seed = new_seed()
        self._seed_used = seed
        self.values = generate_values(self.size, self.distribution, seed)
        self._run()

    def _run(self) -> None:
        recorded = run_sort(self.algorithm, self.values, record_events=True)
        _, peak = measure_peak_memory(
            lambda: run_sort(self.algorithm, self.values, record_events=False)
        )
        self.session = SortSession(
            result=recorded,
            replay=SortReplay(recorded.events, recorded.initial_values or self.values),
            peak_memory_bytes=peak,
        )
        self._playing = True

    def _toggle_play(self) -> None:
        session = self.session
        if session is None:
            return
        if session.at_end:
            session.index = -1
            session.accumulator = 0.0
            self._playing = True
            return
        self._playing = not self._playing

    def _step(self, delta: int) -> None:
        session = self.session
        if session is None:
            return
        self._playing = False
        session.index = max(-1, min(max(0, session.total - 1), session.index + delta))
        session.accumulator = 0.0

    def _restart(self) -> None:
        if self.session is None:
            return
        self.session.index = -1
        self.session.accumulator = 0.0
        self._playing = True

    def _reset_only(self) -> None:
        if self.session is None:
            return
        self.session.index = -1
        self.session.accumulator = 0.0
        self._playing = False

    def _skip(self) -> None:
        if self.session is None:
            return
        self.session.index = max(0, self.session.total - 1)
        self.session.accumulator = 0.0
        self._playing = False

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

        narrow = self.rect.width < 1080
        config_w = 252 if narrow else 276
        metrics_w = 244 if narrow else 272
        self._config_panel = pygame.Rect(self.rect.x, self.rect.y, config_w, self.rect.height)
        self._metrics_panel = pygame.Rect(
            self.rect.right - metrics_w, self.rect.y, metrics_w, self.rect.height
        )
        gap = 14
        main_left = self._config_panel.right + gap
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

        label("Configuration", y)
        y += 22

        add(
            Select(
                (x, y, w, 48),
                "Algorithm",
                ALGORITHM_OPTIONS,
                self.algorithm,
                self._on_algorithm,
                tooltip="All five sorts share the same counting rules.",
            )
        )
        y += 54

        add(
            Slider(
                (x, y, w, 40),
                "Array size",
                8,
                512,
                self.size,
                self._on_size,
                step=8,
                formatter=lambda value: f"{int(value)}",
                tooltip="Number of elements (8–512).",
            )
        )
        y += 46

        add(
            Select(
                (x, y, w, 48),
                "Input distribution",
                DISTRIBUTION_OPTIONS,
                self.distribution,
                self._on_distribution,
                tooltip="Adversarial and duplicate-heavy inputs expose different behaviour.",
            )
        )
        y += 54

        self._seed_input = TextInput(
            (x, y, w - 64, 48),
            "Seed",
            self.seed_text,
            self._on_seed,
            placeholder="blank = random",
            tooltip="Reproducible input arrays. Leave blank for a random seed.",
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
            Slider(
                (x, y, w, 40),
                "Playback speed",
                10,
                600,
                self.speed,
                self._on_speed,
                step=10,
                formatter=lambda value: f"{value:.0f} ev/s",
                tooltip="Recorded events replayed per second. Execution time is measured separately.",
            )
        )
        y += 46

        label("Values are integers from 1 to 100.", y)
        y += 22
        label("Writes count assignments; a swap is two writes.", y)
        y += 26

        add(
            Button(
                (x, y, w, 32),
                "Generate array",
                self._generate,
                variant="primary",
                icon="generate",
                shortcut="G",
                tooltip="Create a new array and run the selected sort (G).",
            )
        )
        y += 38
        add(
            Button(
                (x, y, w, 30),
                "Run again",
                self._run,
                variant="secondary",
                icon="restart",
                shortcut="R",
                tooltip="Re-run the selected algorithm on the same values (R).",
            )
        )
        y += 36
        self._config_content_height = y - panel.y + 8

    def _build_toolbar(self) -> None:
        panel = self._toolbar_panel
        x = panel.x + 10
        y = panel.y + 11
        playing = self._playing
        self.host.add(
            Button(
                (x, y, 88, 30),
                "Pause" if playing else "Play",
                self._toggle_play,
                variant="primary",
                icon="pause" if playing else "play",
                shortcut="Space",
                tooltip="Play or pause the recorded event stream (Space).",
            )
        )
        x += 94
        for icon_name, callback, tip in (
            ("prev", lambda: self._step(-1), "Previous step (P)"),
            ("next", lambda: self._step(1), "Next step (N)"),
            ("restart", self._restart, "Restart from the input array (R)"),
            ("skip", self._skip, "Skip to the sorted result (S)"),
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
                tooltip="Return to the untouched input and pause.",
            )
        )

    def _position_config(self) -> None:
        for widget, base in self._config_bases:
            widget.rect.y = base.y - self._config_offset

    # ------------------------------------------------------------------
    # Callbacks
    # ------------------------------------------------------------------
    def _on_algorithm(self, value: str) -> None:
        self.algorithm = value
        self._run()

    def _on_size(self, value: float) -> None:
        self.size = int(value)
        self._generate()

    def _on_distribution(self, value: str) -> None:
        self.distribution = value
        self._generate()

    def _on_seed(self, value: str) -> None:
        self.seed_text = value

    def _new_seed(self) -> None:
        self.seed_text = str(new_seed())
        if self._seed_input is not None:
            self._seed_input.value = self.seed_text
        self._generate()

    def _on_speed(self, value: float) -> None:
        self.speed = value

    # ------------------------------------------------------------------
    # Input and update
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> bool:
        if TextInput.active is None and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_g:
                self._generate()
                return True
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

    def update(self, dt: float) -> None:
        session = self.session
        if session is None or not self._playing:
            return
        session.accumulator += dt * self.speed
        steps = int(session.accumulator)
        session.accumulator -= steps
        if steps:
            session.advance(steps)
        if session.at_end:
            self._playing = False

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        self._draw_config(surface)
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
            heading = text in {"Configuration"}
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

    def _draw_canvas(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        panel = self._canvas_panel
        self.panel(surface, panel)
        draw_text(
            surface,
            "Array",
            fonts().get(theme.type.body_large, "semibold"),
            palette.text,
            (panel.x + 14, panel.y + 14),
        )
        badges_x = panel.x + 64
        if self.session is not None:
            for text, color in (
                (f"n = {self.size}", palette.text_muted),
                (DISTRIBUTION_LABELS[self.distribution], palette.text_muted),
                (SORT_LABELS[self.algorithm], palette.text_muted),
            ):
                badges_x += (
                    draw_badge(
                        surface,
                        (badges_x, panel.y + 12),
                        text,
                        theme,
                        color=color,
                    ).width
                    + 6
                )
        if self._seed_used is not None:
            draw_text(
                surface,
                f"seed {self._seed_used}",
                fonts().get(theme.type.micro),
                palette.text_faint,
                (panel.right - 14, panel.y + 16),
                anchor="topright",
            )

        self._bars_area = pygame.Rect(
            panel.x + 12,
            panel.y + 42,
            panel.width - 24,
            panel.height - 54,
        )
        frame = self.session.frame() if self.session else None
        self._frame = frame
        if frame is not None:
            self.renderer.draw(surface, self._bars_area, frame, theme)
            if frame.done:
                draw_badge(
                    surface,
                    (self._bars_area.right - 76, self._bars_area.y + 2),
                    "sorted",
                    theme,
                    color=palette.success,
                    filled=True,
                )
        else:
            draw_text(
                surface,
                "Generate an array to begin.",
                fonts().get(theme.type.small),
                palette.text_faint,
                self._bars_area.center,
                anchor="center",
            )

    def _draw_metrics(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        panel = self._metrics_panel
        self.panel(surface, panel)
        x = panel.x + 14
        y = panel.y + 14
        draw_text(
            surface,
            "Run metrics",
            fonts().get(theme.type.body_large, "semibold"),
            palette.text,
            (x, y),
        )
        y += 28
        session = self.session
        if session is None:
            return
        frame = self._frame or session.frame()
        if frame.done:
            status, color = "Complete", palette.success
        elif self._playing:
            status, color = "Playing", palette.accent
        elif session.index < 0:
            status, color = "Ready", palette.text_muted
        else:
            status, color = "Paused", palette.accent
        draw_badge(
            surface,
            (x, y),
            status,
            theme,
            color=color,
            filled=frame.done,
        )
        draw_text(
            surface,
            SORT_LABELS[self.algorithm],
            fonts().get(theme.type.small, "medium"),
            palette.text,
            (x, y + 26),
        )
        y += 56

        rows = [
            ("Array size", format_number(self.size)),
            ("Comparisons", format_number(frame.comparisons)),
            ("Swaps", format_number(frame.swaps)),
            ("Writes", format_number(frame.writes)),
            ("Execution", format_duration_ns(session.result.elapsed_ns)),
            ("Peak memory", format_bytes(session.peak_memory_bytes)),
            ("Sorted", "Yes" if frame.done and session.result.is_sorted else "In progress"),
            ("Distribution", DISTRIBUTION_LABELS[self.distribution]),
        ]
        y = self._metric_rows(surface, x, y, panel.width - 28, rows)
        y += 8
        draw_text(
            surface,
            frame.label or "Ready",
            fonts().get(theme.type.caption, "medium"),
            palette.text_muted,
            (x, y),
        )
        y += 22
        draw_text(
            surface,
            f"Event {max(0, session.index + 1):,} / {session.total:,}",
            fonts().get(theme.type.micro),
            palette.text_faint,
            (x, y),
        )
        y += 24
        self.section_title(surface, "Legend", x, y)
        y += 18
        items = (
            ("Active", palette.accent),
            ("Pivot", palette.warning),
            ("Sorted", palette.success),
            ("Subrange", palette.accent),
            ("Unsorted", palette.text_muted),
        )
        for index, (label, color) in enumerate(items):
            sy = y + index * 19
            pygame.draw.rect(surface, color, (x, sy + 3, 9, 9), border_radius=2)
            draw_text(
                surface,
                label,
                fonts().get(theme.type.micro),
                palette.text_muted,
                (x + 15, sy),
            )
        y += len(items) * 19 + 10
        note_font = fonts().get(theme.type.micro)
        for note in (
            "A comparison inspects two elements.",
            "A swap exchanges two slots and writes twice.",
            "Merge sort uses writes, not swaps.",
        ):
            for line in wrap_text(note_font, note, panel.width - 28):
                draw_text(surface, line, note_font, palette.text_faint, (x, y))
                y += 14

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
                surface, palette.border, (x, y + 21), (x + width, y + 21)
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

    def _draw_toolbar(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        panel = self._toolbar_panel
        self.draw_toolbar(surface, panel)
        session = self.session
        if session is None:
            return
        progress = (session.index + 1) / max(1, session.total)
        progress = max(0.0, min(1.0, progress))
        bar_x = panel.x + 316
        track = pygame.Rect(bar_x, panel.centery - 2, max(40, panel.right - bar_x - 96), 4)
        pygame.draw.rect(surface, palette.surface_alt, track, border_radius=2)
        pygame.draw.rect(surface, palette.border, track, width=1, border_radius=2)
        fill = pygame.Rect(track.x, track.y, int(track.width * progress), 4)
        if fill.width:
            pygame.draw.rect(surface, palette.accent, fill, border_radius=2)
        draw_text(
            surface,
            f"{max(0, session.index + 1):,} / {session.total:,}",
            fonts().get(theme.type.micro, "medium"),
            palette.text_muted,
            (panel.right - 12, panel.centery),
            anchor="midright",
        )

    def shortcuts(self) -> list[tuple[str, str]]:
        return [
            ("G", "Generate array"),
            ("Space", "Play / pause"),
            ("N / P", "Next / previous step"),
            ("R", "Restart from input"),
            ("S", "Skip to sorted result"),
        ]
