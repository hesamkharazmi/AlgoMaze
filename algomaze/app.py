"""Application shell: window, navigation, theme, help, and screen routing."""

from __future__ import annotations

import os
import sys
import time

import pygame

from algomaze import __version__
from algomaze.ui.components.controls import IconButton, TextInput
from algomaze.ui.components.icons import draw_icon
from algomaze.ui.components.primitives import draw_keycap, draw_text
from algomaze.ui.screens.benchmark_screen import BenchmarkScreen
from algomaze.ui.screens.learning_screen import LearningScreen
from algomaze.ui.screens.maze_screen import MazeScreen
from algomaze.ui.screens.sorting_screen import SortingScreen
from algomaze.ui.theme import Theme, fonts, get_theme

NAV_ITEMS = (
    ("maze", "Maze Explorer", "maze"),
    ("sorting", "Sorting Visualizer", "sort"),
    ("benchmark", "Benchmark Lab", "lab"),
    ("learning", "Learning Center", "learn"),
)

GLOBAL_SHORTCUTS = (
    ("Ctrl 1–4", "Switch section"),
    ("T", "Toggle theme"),
    ("?", "Open help"),
    ("Esc", "Close dialog"),
)


class AlgoMazeApp:
    """Owns the window, global state, and the four screens."""

    def __init__(
        self,
        size: tuple[int, int] = (1440, 900),
        *,
        headless: bool = False,
        theme_mode: str = "dark",
    ) -> None:
        if headless:
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        pygame.init()
        pygame.display.set_caption("AlgoMaze")
        flags = pygame.RESIZABLE
        self.screen = pygame.display.set_mode(size, flags)
        self.headless = headless
        self.clock = pygame.time.Clock()
        self.theme_mode = theme_mode
        self.theme: Theme = get_theme(theme_mode)
        self.running = True
        self.help_open = False
        self._toast_message = ""
        self._toast_until = 0.0
        self._nav_hover: str | None = None
        self._sidebar_rect = pygame.Rect(0, 0, 0, 0)
        self._header_rect = pygame.Rect(0, 0, 0, 0)
        self._content_rect = pygame.Rect(0, 0, 0, 0)
        self._nav_rects: dict[str, pygame.Rect] = {}
        self._theme_button = IconButton((0, 0, 30, 30), "sun", self.toggle_theme, tooltip="Toggle theme (T)")
        self._sidebar_theme_button = IconButton((18, 0, 30, 30), "sun", self.toggle_theme, tooltip="Toggle theme (T)")
        self._help_button = IconButton((0, 0, 30, 30), "learn", self.toggle_help, tooltip="Keyboard shortcuts (?)")
        self._help_close = IconButton((0, 0, 28, 28), "close", self.close_help, tooltip="Close")

        self.screens = {
            "maze": MazeScreen(self),
            "sorting": SortingScreen(self),
            "benchmark": BenchmarkScreen(self),
            "learning": LearningScreen(self),
        }
        self.current_key = "maze"
        self._layout()
        self.screens[self.current_key].on_enter()

    # ------------------------------------------------------------------
    @property
    def current_screen(self):
        return self.screens[self.current_key]

    def _layout(self) -> None:
        width, height = self.screen.get_size()
        theme = self.theme
        self._sidebar_rect = pygame.Rect(0, 0, theme.dims.sidebar_width, height)
        self._header_rect = pygame.Rect(
            theme.dims.sidebar_width, 0, width - theme.dims.sidebar_width, theme.dims.header_height
        )
        pad = theme.dims.content_padding
        self._content_rect = pygame.Rect(
            theme.dims.sidebar_width + pad,
            theme.dims.header_height + pad,
            width - theme.dims.sidebar_width - pad * 2,
            height - theme.dims.header_height - pad * 2,
        )
        self._theme_button.rect.topleft = (width - 84, 14)
        self._help_button.rect.topleft = (width - 46, 14)
        self._sidebar_theme_button.rect.topleft = (18, height - 78)
        self.current_screen.resize(self._content_rect)

    def switch_screen(self, key: str) -> None:
        if key not in self.screens or key == self.current_key:
            return
        self.screens[self.current_key].on_leave()
        TextInput.active = None
        self.current_key = key
        self.screens[key].resize(self._content_rect)
        self.screens[key].on_enter()

    def toggle_theme(self) -> None:
        self.theme_mode = "light" if self.theme_mode == "dark" else "dark"
        self.theme = get_theme(self.theme_mode)
        icon = "sun" if self.theme_mode == "dark" else "moon"
        self._theme_button.icon = icon
        self._sidebar_theme_button.icon = icon

    def toggle_help(self) -> None:
        self.help_open = not self.help_open
        TextInput.active = None

    def close_help(self) -> None:
        self.help_open = False

    def toast(self, message: str, seconds: float = 3.0) -> None:
        self._toast_message = message
        self._toast_until = time.monotonic() + seconds

    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.VIDEORESIZE:
            self.screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)
            self._layout()
            return

        if self.help_open:
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_SLASH, pygame.K_F1):
                self.close_help()
                return
            if self._help_close.handle_event(event):
                return
            if event.type == pygame.MOUSEBUTTONDOWN:
                return
            return

        if event.type == pygame.KEYDOWN and TextInput.active is None:
            modifiers = pygame.key.get_mods()
            command = modifiers & (pygame.KMOD_CTRL | pygame.KMOD_META)
            if command and pygame.K_1 <= event.key <= pygame.K_4:
                self.switch_screen(NAV_ITEMS[event.key - pygame.K_1][0])
                return
            if event.key == pygame.K_t:
                self.toggle_theme()
                return
            if event.key == pygame.K_F1 or (
                event.key == pygame.K_SLASH and modifiers & pygame.KMOD_SHIFT
            ):
                self.toggle_help()
                return

        if self._theme_button.handle_event(event) or self._help_button.handle_event(event):
            return
        if self._sidebar_theme_button.handle_event(event):
            return

        if event.type == pygame.MOUSEMOTION:
            self._nav_hover = None
            for key, rect in self._nav_rects.items():
                if rect.collidepoint(event.pos):
                    self._nav_hover = key
                    break
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for key, rect in self._nav_rects.items():
                if rect.collidepoint(event.pos):
                    self.switch_screen(key)
                    return

        self.current_screen.handle_event(event)

    def update(self, dt: float) -> None:
        self.current_screen.update(dt)
        position = pygame.mouse.get_pos()
        self._theme_button.hovered = self._theme_button.rect.collidepoint(position)
        self._help_button.hovered = self._help_button.rect.collidepoint(position)
        self._sidebar_theme_button.hovered = self._sidebar_theme_button.rect.collidepoint(position)

    # ------------------------------------------------------------------
    def draw(self) -> None:
        surface = self.screen
        theme = self.theme
        surface.fill(theme.palette.bg)
        self._draw_sidebar(surface)
        self._draw_header(surface)
        self.current_screen.draw(surface)
        self._draw_toast(surface)
        if self.help_open:
            self._draw_help(surface)

    def _draw_sidebar(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        sidebar = self._sidebar_rect
        pygame.draw.rect(surface, palette.surface, sidebar)
        pygame.draw.line(
            surface, palette.border, (sidebar.right - 1, 0), (sidebar.right - 1, sidebar.height)
        )

        # Brand mark: a small stylised maze.
        mark = pygame.Rect(18, 22, 24, 24)
        pygame.draw.rect(surface, palette.accent, mark, width=1, border_radius=5)
        pygame.draw.line(surface, palette.accent, (mark.x + 6, mark.y + 6), (mark.x + 18, mark.y + 6), 1)
        pygame.draw.line(surface, palette.accent, (mark.x + 6, mark.y + 6), (mark.x + 6, mark.y + 16), 1)
        pygame.draw.line(surface, palette.accent, (mark.x + 12, mark.y + 12), (mark.x + 12, mark.y + 19), 1)
        pygame.draw.line(surface, palette.accent, (mark.x + 12, mark.y + 12), (mark.x + 18, mark.y + 12), 1)
        draw_text(
            surface,
            "AlgoMaze",
            fonts().get(theme.type.subtitle, "semibold"),
            palette.text,
            (52, 22),
        )
        draw_text(
            surface,
            "Algorithms, made visible",
            fonts().get(theme.type.micro),
            palette.text_faint,
            (52, 40),
        )

        y = 82
        self._nav_rects = {}
        for key, label, icon in NAV_ITEMS:
            rect = pygame.Rect(12, y, sidebar.width - 24, 36)
            self._nav_rects[key] = rect
            active = key == self.current_key
            hovered = key == self._nav_hover
            if active:
                pygame.draw.rect(
                    surface,
                    palette.surface_alt,
                    rect,
                    border_radius=theme.radii.md,
                )
                pygame.draw.rect(
                    surface,
                    palette.accent,
                    (rect.x, rect.y + 8, 2, rect.height - 16),
                    border_radius=1,
                )
            elif hovered:
                pygame.draw.rect(
                    surface,
                    palette.surface_hover,
                    rect,
                    border_radius=theme.radii.md,
                )
            color = palette.accent if active else (palette.text if hovered else palette.text_muted)
            draw_icon(surface, icon, pygame.Rect(rect.x + 12, rect.y + 10, 16, 16), color)
            draw_text(
                surface,
                label,
                fonts().get(theme.type.small, "medium" if active else "regular"),
                color,
                (rect.x + 38, rect.centery),
                anchor="midleft",
            )
            y += 40

        # Footer
        footer_y = sidebar.height - 94
        pygame.draw.line(
            surface,
            palette.border,
            (16, footer_y),
            (sidebar.width - 16, footer_y),
        )
        self._sidebar_theme_button.draw(surface, theme)
        draw_text(
            surface,
            "Light theme" if self.theme_mode == "dark" else "Dark theme",
            fonts().get(theme.type.small, "medium"),
            palette.text_muted,
            (56, self._sidebar_theme_button.rect.centery),
            anchor="midleft",
        )
        draw_text(
            surface,
            f"v{__version__}",
            fonts().get(theme.type.micro),
            palette.text_faint,
            (18, sidebar.height - 28),
        )
        draw_text(
            surface,
            "Python · Pygame · Matplotlib",
            fonts().get(theme.type.micro),
            palette.text_faint,
            (18, sidebar.height - 14),
        )

    def _draw_header(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        header = self._header_rect
        pygame.draw.rect(surface, palette.bg, header)
        screen = self.current_screen
        draw_text(
            surface,
            screen.title,
            fonts().get(theme.type.subtitle, "semibold"),
            palette.text,
            (header.x + 18, 12),
        )
        draw_text(
            surface,
            screen.subtitle,
            fonts().get(theme.type.caption),
            palette.text_muted,
            (header.x + 18, 34),
        )
        self._theme_button.draw(surface, theme)
        self._help_button.draw(surface, theme)
        draw_text(
            surface,
            "T",
            fonts().get(theme.type.micro, "medium"),
            palette.text_faint,
            (header.right - 96, 46),
            anchor="topright",
        )
        draw_text(
            surface,
            "?",
            fonts().get(theme.type.micro, "medium"),
            palette.text_faint,
            (header.right - 58, 46),
            anchor="topright",
        )
        pygame.draw.line(
            surface,
            palette.border,
            (header.x, header.bottom - 1),
            (header.right, header.bottom - 1),
        )

    def _draw_toast(self, surface: pygame.Surface) -> None:
        if not self._toast_message or time.monotonic() > self._toast_until:
            return
        theme = self.theme
        palette = theme.palette
        font = fonts().get(theme.type.small)
        text_width = font.size(self._toast_message)[0]
        rect = pygame.Rect(
            surface.get_width() - text_width - 56,
            surface.get_height() - 62,
            text_width + 32,
            36,
        )
        pygame.draw.rect(surface, palette.surface_alt, rect, border_radius=theme.radii.md)
        pygame.draw.rect(surface, palette.border_strong, rect, width=1, border_radius=theme.radii.md)
        pygame.draw.circle(surface, palette.success, (rect.x + 16, rect.centery), 3)
        draw_text(
            surface,
            self._toast_message,
            font,
            palette.text,
            (rect.x + 28, rect.centery),
            anchor="midleft",
        )

    def _draw_help(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        layer.fill((0, 0, 0, 120))
        surface.blit(layer, (0, 0))
        width, height = 600, 640
        rect = pygame.Rect(
            (surface.get_width() - width) // 2,
            (surface.get_height() - height) // 2,
            width,
            height,
        )
        pygame.draw.rect(surface, palette.surface, rect, border_radius=theme.radii.lg)
        pygame.draw.rect(surface, palette.border_strong, rect, width=1, border_radius=theme.radii.lg)
        draw_text(
            surface,
            "Keyboard shortcuts",
            fonts().get(theme.type.title, "semibold"),
            palette.text,
            (rect.x + 24, rect.y + 20),
        )
        self._help_close.rect.topleft = (rect.right - 40, rect.y + 16)
        self._help_close.draw(surface, theme)

        y = rect.y + 66
        sections = [
            ("Global", GLOBAL_SHORTCUTS),
            ("Maze Explorer", self.screens["maze"].shortcuts()),
            ("Sorting Visualizer", self.screens["sorting"].shortcuts()),
        ]
        for heading, shortcuts in sections:
            draw_text(
                surface,
                heading.upper(),
                fonts().get(theme.type.micro, "semibold"),
                palette.text_faint,
                (rect.x + 24, y),
            )
            y += 20
            for key, description in shortcuts:
                draw_keycap(
                    surface,
                    pygame.Rect(rect.x + 24, y, max(44, 8 + len(key) * 7), 20),
                    key,
                    theme,
                )
                draw_text(
                    surface,
                    description,
                    fonts().get(theme.type.small),
                    palette.text_muted,
                    (rect.x + 86, y + 10),
                    anchor="midleft",
                )
                y += 26
            y += 8

        draw_text(
            surface,
            "AlgoMaze is an educational, local-first application. "
            "All algorithms are implemented from scratch.",
            fonts().get(theme.type.caption),
            palette.text_faint,
            (rect.x + 24, rect.bottom - 48),
        )
        draw_text(
            surface,
            "Press Esc or ? to close.",
            fonts().get(theme.type.caption),
            palette.text_muted,
            (rect.x + 24, rect.bottom - 28),
        )

    # ------------------------------------------------------------------
    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.draw()
            pygame.display.flip()
        pygame.quit()

    def render_once(self) -> pygame.Surface:
        """Render a frame without entering the event loop (used for captures)."""
        self.update(1 / 60)
        self.draw()
        pygame.display.flip()
        return self.screen.copy()


def main(argv: list[str] | None = None) -> int:
    argv = argv or sys.argv[1:]
    theme = "dark"
    if "--light" in argv:
        theme = "light"
    app = AlgoMazeApp(theme_mode=theme)
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
