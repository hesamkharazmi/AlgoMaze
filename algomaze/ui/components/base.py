"""Widget base class and host that dispatches input and draws tooltips."""

from __future__ import annotations

import pygame

from algomaze.ui.components.primitives import draw_text, wrap_text
from algomaze.ui.theme import Theme, fonts


class Widget:
    """Base class for a rectangular, optionally interactive control."""

    def __init__(self, rect: pygame.Rect | tuple[int, int, int, int]) -> None:
        self.rect = pygame.Rect(rect)
        self.visible = True
        self.enabled = True
        self.hovered = False
        self.tooltip = ""

    def handle_event(self, event: pygame.event.Event) -> bool:
        return False

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        raise NotImplementedError


class WidgetHost:
    """Owns widgets, dropdowns, hover state, and tooltips for one screen."""

    def __init__(self) -> None:
        self.widgets: list[Widget] = []
        self.dropdown: Widget | None = None
        self.mouse_pos: tuple[int, int] = (0, 0)
        self._hovered: Widget | None = None
        self._hover_since = 0
        self._mouse_down = False

    def add(self, *widgets: Widget) -> None:
        self.widgets.extend(widgets)

    def clear(self) -> None:
        self.widgets.clear()
        self.dropdown = None
        self._hovered = None

    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEMOTION:
            self.mouse_pos = event.pos
            self._update_hover(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._mouse_down = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._mouse_down = False

        # Keyboard input goes to the focused text field first.
        from algomaze.ui.components.controls import TextInput

        if TextInput.active is not None and event.type in (
            pygame.KEYDOWN,
            pygame.TEXTINPUT,
        ):
            if TextInput.active.handle_event(event):
                return True

        if self.dropdown is not None:
            dropdown = self.dropdown
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self._close_dropdown()
                return True
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if hasattr(dropdown, "handle_popup_click"):
                    if dropdown.handle_popup_click(event.pos):  # type: ignore[attr-defined]
                        self._close_dropdown()
                        return True
                self._close_dropdown()
                return True
            if event.type == pygame.MOUSEMOTION:
                if hasattr(dropdown, "handle_popup_motion"):
                    dropdown.handle_popup_motion(event.pos)  # type: ignore[attr-defined]
            return False

        for widget in reversed(self.widgets):
            if not widget.visible or not widget.enabled:
                continue
            if widget.handle_event(event):
                if getattr(widget, "open", False):
                    self.dropdown = widget
                return True
        return False

    def _close_dropdown(self) -> None:
        if self.dropdown is not None:
            if hasattr(self.dropdown, "close"):
                self.dropdown.close()  # type: ignore[attr-defined]
            self.dropdown = None

    def _update_hover(self, position: tuple[int, int]) -> None:
        hovered: Widget | None = None
        for widget in reversed(self.widgets):
            if widget.visible and widget.rect.collidepoint(position):
                hovered = widget
                break
        for widget in self.widgets:
            widget.hovered = widget is hovered
        if hovered is not self._hovered:
            self._hovered = hovered
            self._hover_since = pygame.time.get_ticks()

    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        self.draw_widgets(surface, theme)
        self.draw_overlays(surface, theme)

    def draw_widgets(self, surface: pygame.Surface, theme: Theme) -> None:
        for widget in self.widgets:
            if widget.visible:
                widget.draw(surface, theme)

    def draw_overlays(self, surface: pygame.Surface, theme: Theme) -> None:
        if self.dropdown is not None and hasattr(self.dropdown, "draw_popup"):
            self.dropdown.draw_popup(surface, theme)  # type: ignore[attr-defined]
        self._draw_tooltip(surface, theme)

    def _draw_tooltip(self, surface: pygame.Surface, theme: Theme) -> None:
        if (
            self._hovered is None
            or not self._hovered.tooltip
            or self._mouse_down
            or pygame.time.get_ticks() - self._hover_since < 550
        ):
            return
        font = fonts().get(theme.type.caption)
        lines = wrap_text(font, self._hovered.tooltip, 260)
        width = max(font.size(line)[0] for line in lines) + 20
        height = len(lines) * (theme.type.caption + 4) + 14
        x = min(self.mouse_pos[0] + 14, surface.get_width() - width - 8)
        y = min(self.mouse_pos[1] + 18, surface.get_height() - height - 8)
        rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(
            surface,
            theme.palette.surface_alt,
            rect,
            border_radius=theme.radii.md,
        )
        pygame.draw.rect(
            surface,
            theme.palette.border_strong,
            rect,
            width=1,
            border_radius=theme.radii.md,
        )
        for index, line in enumerate(lines):
            draw_text(
                surface,
                line,
                font,
                theme.palette.text,
                (x + 10, y + 7 + index * (theme.type.caption + 4)),
            )
