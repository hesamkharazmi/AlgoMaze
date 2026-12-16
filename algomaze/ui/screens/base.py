"""Base class and shared drawing helpers for application screens."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from algomaze.ui.components.base import WidgetHost
from algomaze.ui.components.primitives import draw_text
from algomaze.ui.theme import Theme, fonts

if TYPE_CHECKING:
    from algomaze.app import AlgoMazeApp


class Screen:
    """A full-content view with its own widgets and state."""

    key = "screen"
    title = "Screen"
    subtitle = ""

    def __init__(self, app: "AlgoMazeApp") -> None:
        self.app = app
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.host = WidgetHost()

    @property
    def theme(self) -> Theme:
        return self.app.theme

    def on_enter(self) -> None:
        pass

    def on_leave(self) -> None:
        pass

    def resize(self, rect: pygame.Rect) -> None:
        self.rect = rect.copy()
        self.build()

    def build(self) -> None:
        """Recreate widgets for the current layout and state."""
        self.host.clear()

    def handle_event(self, event: pygame.event.Event) -> bool:
        return self.host.handle_event(event)

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass

    def shortcuts(self) -> list[tuple[str, str]]:
        return []

    # ------------------------------------------------------------------
    def section_title(
        self,
        surface: pygame.Surface,
        text: str,
        x: int,
        y: int,
        *,
        uppercase: bool = True,
    ) -> int:
        font = fonts().get(
            self.theme.type.micro, "semibold"
        )
        draw_text(
            surface,
            text.upper() if uppercase else text,
            font,
            self.theme.palette.text_faint,
            (x, y),
        )
        return y + 18

    def label(
        self,
        surface: pygame.Surface,
        text: str,
        x: int,
        y: int,
        *,
        color=None,
        size: int | None = None,
        weight: str = "regular",
    ) -> None:
        draw_text(
            surface,
            text,
            fonts().get(size or self.theme.type.small, weight),
            color or self.theme.palette.text,
            (x, y),
        )

    def panel(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        palette = self.theme.palette
        pygame.draw.rect(
            surface,
            palette.surface,
            rect,
            border_radius=self.theme.radii.lg,
        )
        pygame.draw.rect(
            surface,
            palette.border,
            rect,
            width=1,
            border_radius=self.theme.radii.lg,
        )

    def draw_toolbar(
        self, surface: pygame.Surface, rect: pygame.Rect
    ) -> None:
        pygame.draw.rect(
            surface,
            self.theme.palette.surface,
            rect,
            border_radius=self.theme.radii.lg,
        )
        pygame.draw.rect(
            surface,
            self.theme.palette.border,
            rect,
            width=1,
            border_radius=self.theme.radii.lg,
        )
