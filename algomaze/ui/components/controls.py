"""Interactive controls for the AlgoMaze interface."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pygame

from algomaze.ui.components.base import Widget
from algomaze.ui.components.icons import draw_icon
from algomaze.ui.components.primitives import (
    draw_keycap,
    draw_text,
    truncate,
)
from algomaze.ui.theme import Color, Theme, fonts, mix

Variant = str


class Button(Widget):
    """Compact push button with optional icon and keyboard hint."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        label: str,
        on_click: Callable[[], None] | None = None,
        *,
        variant: Variant = "secondary",
        icon: str | None = None,
        shortcut: str = "",
        tooltip: str = "",
    ) -> None:
        super().__init__(rect)
        self.label = label
        self.on_click = on_click
        self.variant = variant
        self.icon = icon
        self.shortcut = shortcut
        self.tooltip = tooltip or (f"{label} ({shortcut})" if shortcut else label)
        self._pressed = False

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self._pressed = True
                return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self._pressed:
                self._pressed = False
                if self.rect.collidepoint(event.pos):
                    if self.on_click:
                        self.on_click()
                return True
        return False

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        palette = theme.palette
        hovered = self.hovered and self.enabled
        if self.variant == "primary":
            background = palette.accent_hover if hovered else palette.accent
            foreground = palette.accent_text
            border = None
        elif self.variant == "ghost":
            background = palette.surface_hover if hovered else None
            foreground = palette.text if hovered else palette.text_muted
            border = None
        elif self.variant == "danger":
            background = mix(palette.surface_alt, palette.danger, 0.12) if hovered else palette.surface_alt
            foreground = palette.danger
            border = palette.border
        elif self.variant == "toolbar":
            background = palette.surface_hover if hovered else palette.surface_alt
            foreground = palette.text
            border = palette.border
        else:
            background = palette.surface_hover if hovered else palette.surface_alt
            foreground = palette.text
            border = palette.border

        rect = self.rect.move(0, 1 if self._pressed else 0)
        if background is not None:
            pygame.draw.rect(
                surface, background, rect, border_radius=theme.radii.md
            )
        if border is not None:
            pygame.draw.rect(
                surface,
                border,
                rect,
                width=1,
                border_radius=theme.radii.md,
            )
        if not self.enabled:
            foreground = palette.text_faint

        font = fonts().get(theme.type.small, "medium")
        label = self.label
        icon_size = 14 if self.icon else 0
        gap = 6 if self.icon and label else 0
        text_w = font.size(label)[0] if label else 0
        total = icon_size + gap + text_w
        start_x = rect.centerx - total // 2
        if self.icon:
            icon_rect = pygame.Rect(start_x, rect.centery - 7, 14, 14)
            draw_icon(surface, self.icon, icon_rect, foreground)
            start_x += icon_size + gap
        if label:
            draw_text(
                surface,
                label,
                font,
                foreground,
                (start_x, rect.centery),
                anchor="midleft",
            )


class IconButton(Button):
    """Square icon-only button."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        icon: str,
        on_click: Callable[[], None] | None = None,
        *,
        tooltip: str = "",
        variant: Variant = "ghost",
    ) -> None:
        super().__init__(
            rect,
            "",
            on_click,
            variant=variant,
            icon=icon,
            tooltip=tooltip,
        )


class SegmentedControl(Widget):
    """A small segmented selector."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        options: list[tuple[str, str]],
        selected: str,
        on_change: Callable[[str], None] | None = None,
        *,
        tooltip: str = "",
    ) -> None:
        super().__init__(rect)
        self.options = options
        self.selected = selected
        self.on_change = on_change
        self.tooltip = tooltip

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if not self.rect.collidepoint(event.pos):
                return False
            index = (event.pos[0] - self.rect.x) * len(self.options) // max(1, self.rect.width)
            index = max(0, min(index, len(self.options) - 1))
            value = self.options[index][0]
            if value != self.selected:
                self.selected = value
                if self.on_change:
                    self.on_change(value)
            return True
        return False

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        palette = theme.palette
        pygame.draw.rect(
            surface, palette.surface_alt, self.rect, border_radius=theme.radii.md
        )
        pygame.draw.rect(
            surface,
            palette.border,
            self.rect,
            width=1,
            border_radius=theme.radii.md,
        )
        segment_width = self.rect.width / max(1, len(self.options))
        font = fonts().get(theme.type.caption, "medium")
        for index, (value, label) in enumerate(self.options):
            segment = pygame.Rect(
                int(self.rect.x + index * segment_width) + 2,
                self.rect.y + 2,
                int(segment_width) - 4,
                self.rect.height - 4,
            )
            active = value == self.selected
            if active:
                pygame.draw.rect(
                    surface,
                    mix(palette.surface, palette.accent, 0.18),
                    segment,
                    border_radius=theme.radii.sm,
                )
                pygame.draw.rect(
                    surface,
                    mix(palette.border, palette.accent, 0.45),
                    segment,
                    width=1,
                    border_radius=theme.radii.sm,
                )
            color = palette.accent if active else palette.text_muted
            draw_text(
                surface,
                truncate(font, label, segment.width - 8),
                font,
                color,
                segment.center,
                anchor="center",
            )


class Select(Widget):
    """Labelled dropdown selector with a popup list."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        label: str,
        options: list[tuple[str, str]],
        value: str,
        on_change: Callable[[str], None] | None = None,
        *,
        tooltip: str = "",
        label_height: int = 18,
    ) -> None:
        super().__init__(rect)
        self.label = label
        self.options = options
        self.value = value
        self.on_change = on_change
        self.tooltip = tooltip
        self.open = False
        self.label_height = label_height
        self._popup_rect = pygame.Rect(0, 0, 0, 0)
        self._hover_index = -1
        self.row_height = 28

    @property
    def box_rect(self) -> pygame.Rect:
        return pygame.Rect(
            self.rect.x,
            self.rect.y + self.label_height,
            self.rect.width,
            30,
        )

    def label_for(self, value: str) -> str:
        for key, label in self.options:
            if key == value:
                return label
        return value

    def set_value(self, value: str) -> None:
        if value == self.value:
            return
        self.value = value
        if self.on_change:
            self.on_change(value)

    def close(self) -> None:
        self.open = False

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.box_rect.collidepoint(event.pos):
                self.open = not self.open
                return True
        return False

    def _compute_popup(self, screen_height: int) -> pygame.Rect:
        height = len(self.options) * self.row_height + 8
        box = self.box_rect
        y = box.bottom + 4
        if y + height > screen_height - 8:
            y = max(8, box.top - height - 4)
        return pygame.Rect(box.x, y, box.width, height)

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        palette = theme.palette
        font_label = fonts().get(theme.type.caption, "medium")
        draw_text(
            surface,
            self.label,
            font_label,
            palette.text_muted,
            (self.rect.x, self.rect.y),
        )
        box = self.box_rect
        hovered = self.hovered or self.open
        pygame.draw.rect(
            surface,
            palette.surface_hover if hovered else palette.surface_alt,
            box,
            border_radius=theme.radii.md,
        )
        pygame.draw.rect(
            surface,
            mix(palette.border, palette.accent, 0.4) if self.open else palette.border,
            box,
            width=1,
            border_radius=theme.radii.md,
        )
        font = fonts().get(theme.type.small, "medium")
        draw_text(
            surface,
            truncate(font, self.label_for(self.value), box.width - 34),
            font,
            palette.text,
            (box.x + 10, box.centery),
            anchor="midleft",
        )
        draw_icon(
            surface,
            "chevron_down",
            pygame.Rect(box.right - 24, box.centery - 7, 14, 14),
            palette.text_muted,
        )

    def draw_popup(self, surface: pygame.Surface, theme: Theme) -> None:
        palette = theme.palette
        self._popup_rect = self._compute_popup(surface.get_height())
        popup = self._popup_rect
        shadow = popup.move(0, 2)
        shadow_layer = pygame.Surface(shadow.size, pygame.SRCALPHA)
        pygame.draw.rect(
            shadow_layer,
            (*palette.shadow, 55),
            shadow_layer.get_rect(),
            border_radius=theme.radii.md,
        )
        surface.blit(shadow_layer, shadow.topleft)
        pygame.draw.rect(
            surface, palette.surface_alt, popup, border_radius=theme.radii.md
        )
        pygame.draw.rect(
            surface,
            palette.border_strong,
            popup,
            width=1,
            border_radius=theme.radii.md,
        )
        font = fonts().get(theme.type.small, "medium")
        for index, (key, label) in enumerate(self.options):
            row = pygame.Rect(
                popup.x + 4,
                popup.y + 4 + index * self.row_height,
                popup.width - 8,
                self.row_height,
            )
            if index == self._hover_index:
                pygame.draw.rect(
                    surface, palette.surface_hover, row, border_radius=theme.radii.sm
                )
            color = palette.accent if key == self.value else palette.text
            draw_text(
                surface,
                truncate(font, label, row.width - 24),
                font,
                color,
                (row.x + 8, row.centery),
                anchor="midleft",
            )
            if key == self.value:
                draw_icon(
                    surface,
                    "check",
                    pygame.Rect(row.right - 18, row.centery - 7, 14, 14),
                    palette.accent,
                )

    def handle_popup_motion(self, position: tuple[int, int]) -> None:
        self._hover_index = -1
        if not self._popup_rect.collidepoint(position):
            return
        index = (position[1] - self._popup_rect.y - 4) // self.row_height
        if 0 <= index < len(self.options):
            self._hover_index = int(index)

    def handle_popup_click(self, position: tuple[int, int]) -> bool:
        self.handle_popup_motion(position)
        if self._hover_index >= 0:
            self.set_value(self.options[self._hover_index][0])
            self.open = False
            return True
        return False


class Slider(Widget):
    """Labelled slider with a numeric readout."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        label: str,
        minimum: float,
        maximum: float,
        value: float,
        on_change: Callable[[float], None] | None = None,
        *,
        step: float = 0.01,
        formatter: Callable[[float], str] | None = None,
        tooltip: str = "",
    ) -> None:
        super().__init__(rect)
        self.label = label
        self.minimum = minimum
        self.maximum = maximum
        self.value = value
        self.on_change = on_change
        self.step = step
        self.formatter = formatter or (lambda number: f"{number:g}")
        self.tooltip = tooltip
        self._dragging = False

    @property
    def track_rect(self) -> pygame.Rect:
        return pygame.Rect(
            self.rect.x,
            self.rect.y + self.rect.height - 12,
            self.rect.width,
            12,
        )

    def _quantize(self, value: float) -> float:
        if self.step <= 0:
            return max(self.minimum, min(self.maximum, value))
        steps = round((value - self.minimum) / self.step)
        value = self.minimum + steps * self.step
        return max(self.minimum, min(self.maximum, value))

    def _set_from_position(self, x: int) -> None:
        fraction = (x - self.rect.x) / max(1, self.rect.width)
        value = self.minimum + fraction * (self.maximum - self.minimum)
        value = self._quantize(value)
        if value != self.value:
            self.value = value
            if self.on_change:
                self.on_change(value)

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.track_rect.collidepoint(event.pos):
                self._dragging = True
                self._set_from_position(event.pos[0])
                return True
        elif event.type == pygame.MOUSEMOTION and self._dragging:
            self._set_from_position(event.pos[0])
            return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self._dragging:
            self._dragging = False
            return True
        return False

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        palette = theme.palette
        label_font = fonts().get(theme.type.caption, "medium")
        value_font = fonts().get(theme.type.caption, "medium")
        draw_text(
            surface,
            self.label,
            label_font,
            palette.text_muted,
            (self.rect.x, self.rect.y),
        )
        draw_text(
            surface,
            self.formatter(self.value),
            value_font,
            palette.text,
            (self.rect.right, self.rect.y),
            anchor="topright",
        )
        track = pygame.Rect(
            self.rect.x,
            self.rect.y + self.rect.height - 8,
            self.rect.width,
            4,
        )
        pygame.draw.rect(surface, palette.border, track, border_radius=2)
        fraction = (self.value - self.minimum) / max(1e-9, self.maximum - self.minimum)
        fill = pygame.Rect(track.x, track.y, int(track.width * fraction), 4)
        pygame.draw.rect(surface, palette.accent, fill, border_radius=2)
        knob_x = track.x + int(track.width * fraction)
        pygame.draw.circle(surface, palette.surface, (knob_x, track.centery), 7)
        pygame.draw.circle(surface, palette.accent, (knob_x, track.centery), 5)


class Toggle(Widget):
    """A labelled on/off switch."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        label: str,
        value: bool,
        on_change: Callable[[bool], None] | None = None,
        *,
        tooltip: str = "",
    ) -> None:
        super().__init__(rect)
        self.label = label
        self.value = value
        self.on_change = on_change
        self.tooltip = tooltip

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.value = not self.value
                if self.on_change:
                    self.on_change(self.value)
                return True
        return False

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        palette = theme.palette
        font = fonts().get(theme.type.small)
        draw_text(
            surface,
            self.label,
            font,
            palette.text_muted,
            (self.rect.x, self.rect.centery),
            anchor="midleft",
        )
        switch = pygame.Rect(self.rect.right - 36, self.rect.centery - 9, 36, 18)
        pygame.draw.rect(
            surface,
            palette.accent if self.value else palette.surface_alt,
            switch,
            border_radius=9,
        )
        if not self.value:
            pygame.draw.rect(
                surface, palette.border, switch, width=1, border_radius=9
            )
        knob_x = switch.right - 9 if self.value else switch.x + 9
        pygame.draw.circle(surface, palette.surface, (knob_x, switch.centery), 6)
        if self.value:
            pygame.draw.circle(surface, palette.accent, (knob_x, switch.centery), 6)
            pygame.draw.circle(surface, palette.surface, (knob_x, switch.centery), 4)


class Checkbox(Widget):
    """A labelled checkbox."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        label: str,
        value: bool,
        on_change: Callable[[bool], None] | None = None,
        *,
        tooltip: str = "",
    ) -> None:
        super().__init__(rect)
        self.label = label
        self.value = value
        self.on_change = on_change
        self.tooltip = tooltip

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.value = not self.value
                if self.on_change:
                    self.on_change(self.value)
                return True
        return False

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        palette = theme.palette
        box = pygame.Rect(self.rect.x, self.rect.centery - 8, 16, 16)
        pygame.draw.rect(
            surface,
            palette.accent if self.value else palette.surface_alt,
            box,
            border_radius=theme.radii.sm,
        )
        if not self.value:
            pygame.draw.rect(
                surface,
                palette.border,
                box,
                width=1,
                border_radius=theme.radii.sm,
            )
        else:
            draw_icon(surface, "check", box, palette.accent_text, stroke=2)
        font = fonts().get(theme.type.small)
        draw_text(
            surface,
            self.label,
            font,
            palette.text_muted,
            (box.right + 8, self.rect.centery),
            anchor="midleft",
        )


class Stepper(Widget):
    """Labelled integer stepper with minus/plus buttons."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        label: str,
        value: int,
        minimum: int,
        maximum: int,
        on_change: Callable[[int], None] | None = None,
        *,
        step: int = 1,
        suffix: str = "",
        tooltip: str = "",
    ) -> None:
        super().__init__(rect)
        self.label = label
        self.value = value
        self.minimum = minimum
        self.maximum = maximum
        self.on_change = on_change
        self.step = step
        self.suffix = suffix
        self.tooltip = tooltip
        self.control_width = 96

    def _set(self, value: int) -> None:
        value = max(self.minimum, min(self.maximum, value))
        if value != self.value:
            self.value = value
            if self.on_change:
                self.on_change(value)

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            control_x = self.rect.right - self.control_width
            if not (self.rect.y <= event.pos[1] <= self.rect.bottom):
                return False
            if control_x <= event.pos[0] <= control_x + 24:
                self._set(self.value - self.step)
                return True
            if self.rect.right - 24 <= event.pos[0] <= self.rect.right:
                self._set(self.value + self.step)
                return True
        return False

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        palette = theme.palette
        font = fonts().get(theme.type.small)
        draw_text(
            surface,
            self.label,
            font,
            palette.text_muted,
            (self.rect.x, self.rect.centery),
            anchor="midleft",
        )
        control_x = self.rect.right - self.control_width
        control = pygame.Rect(control_x, self.rect.y + 3, self.control_width, 24)
        pygame.draw.rect(
            surface, palette.surface_alt, control, border_radius=theme.radii.sm
        )
        pygame.draw.rect(
            surface, palette.border, control, width=1, border_radius=theme.radii.sm
        )
        for icon, x in (("minus", control.x + 3), ("plus", control.right - 21)):
            button = pygame.Rect(x, control.y + 2, 20, 20)
            pygame.draw.rect(
                surface, palette.surface_hover, button, border_radius=3
            )
            draw_icon(surface, icon, button.inflate(-6, -6), palette.text_muted)
        value_font = fonts().get(theme.type.small, "medium")
        text = f"{self.value}{self.suffix}"
        draw_text(
            surface,
            text,
            value_font,
            palette.text,
            (control.centerx, control.centery),
            anchor="center",
        )


class TextInput(Widget):
    """Single-line text field used for seeds and file names."""

    active: "TextInput | None" = None

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        label: str,
        value: str = "",
        on_change: Callable[[str], None] | None = None,
        *,
        placeholder: str = "",
        max_length: int = 18,
        tooltip: str = "",
    ) -> None:
        super().__init__(rect)
        self.label = label
        self.value = value
        self.on_change = on_change
        self.placeholder = placeholder
        self.max_length = max_length
        self.tooltip = tooltip
        self._focused = False

    def focus(self) -> None:
        if TextInput.active is not None and TextInput.active is not self:
            TextInput.active.blur()
        TextInput.active = self
        self._focused = True
        pygame.key.start_text_input()

    def blur(self) -> None:
        self._focused = False
        if TextInput.active is self:
            TextInput.active = None

    def _notify(self) -> None:
        if self.on_change:
            self.on_change(self.value)

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.focus()
                return True
            if self._focused:
                self.blur()
        if not self._focused:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                self.blur()
                return True
            if event.key == pygame.K_BACKSPACE:
                self.value = self.value[:-1]
                self._notify()
                return True
            return True
        if event.type == pygame.TEXTINPUT:
            text = "".join(
                char for char in event.text if char.isprintable() and not char.isspace()
            )
            if text:
                self.value = (self.value + text)[: self.max_length]
                self._notify()
            return True
        return False

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        palette = theme.palette
        label_font = fonts().get(theme.type.caption, "medium")
        draw_text(
            surface,
            self.label,
            label_font,
            palette.text_muted,
            (self.rect.x, self.rect.y),
        )
        box = pygame.Rect(self.rect.x, self.rect.y + 18, self.rect.width, 30)
        pygame.draw.rect(
            surface,
            palette.surface_hover if self.hovered or self._focused else palette.surface_alt,
            box,
            border_radius=theme.radii.md,
        )
        pygame.draw.rect(
            surface,
            palette.accent if self._focused else palette.border,
            box,
            width=1,
            border_radius=theme.radii.md,
        )
        font = fonts().get(theme.type.small, "medium")
        text = self.value or self.placeholder
        color = palette.text if self.value else palette.text_faint
        draw_text(
            surface,
            truncate(font, text, box.width - 20),
            font,
            color,
            (box.x + 10, box.centery),
            anchor="midleft",
        )
        if self._focused and (pygame.time.get_ticks() // 500) % 2 == 0:
            caret_x = box.x + 10 + font.size(self.value)[0] + 1
            pygame.draw.line(
                surface,
                palette.accent,
                (caret_x, box.y + 7),
                (caret_x, box.bottom - 7),
                1,
            )


@dataclass(frozen=True)
class Column:
    key: str
    label: str
    width: int | None = None
    align: str = "left"


class DataTable(Widget):
    """Scrollable table with a fixed header."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        columns: list[Column],
        rows: list[dict[str, str]] | None = None,
        *,
        row_height: int = 28,
        empty_message: str = "No data yet",
    ) -> None:
        super().__init__(rect)
        self.columns = columns
        self.rows = rows or []
        self.row_height = row_height
        self.empty_message = empty_message
        self.scroll = 0
        self.header_height = 30

    def set_rows(self, rows: list[dict[str, str]]) -> None:
        self.rows = rows
        self.scroll = 0

    def _column_widths(self) -> list[int]:
        fixed = sum(column.width or 0 for column in self.columns)
        flexible = [column for column in self.columns if column.width is None]
        if not flexible:
            return [column.width or 0 for column in self.columns]
        remaining = max(0, self.rect.width - fixed)
        each = remaining // len(flexible)
        widths = []
        for column in self.columns:
            widths.append(column.width if column.width is not None else each)
        return widths

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEWHEEL and self.rect.collidepoint(
            pygame.mouse.get_pos()
        ):
            max_scroll = max(
                0,
                len(self.rows) * self.row_height
                - (self.rect.height - self.header_height),
            )
            self.scroll = max(0, min(max_scroll, self.scroll - event.y * self.row_height * 2))
            return True
        return False

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        palette = theme.palette
        widths = self._column_widths()
        header_font = fonts().get(theme.type.micro, "semibold")
        body_font = fonts().get(theme.type.caption)
        x_positions: list[int] = []
        x = self.rect.x
        for width in widths:
            x_positions.append(x)
            x += width

        for index, column in enumerate(self.columns):
            label = column.label.upper()
            if column.align == "right":
                draw_text(
                    surface,
                    label,
                    header_font,
                    palette.text_faint,
                    (x_positions[index] + widths[index] - 8, self.rect.y + 9),
                    anchor="topright",
                )
            else:
                draw_text(
                    surface,
                    label,
                    header_font,
                    palette.text_faint,
                    (x_positions[index] + 8, self.rect.y + 9),
                )
        pygame.draw.line(
            surface,
            palette.border,
            (self.rect.x, self.rect.y + self.header_height - 1),
            (self.rect.right, self.rect.y + self.header_height - 1),
        )

        body = pygame.Rect(
            self.rect.x,
            self.rect.y + self.header_height,
            self.rect.width,
            self.rect.height - self.header_height,
        )
        if not self.rows:
            draw_text(
                surface,
                self.empty_message,
                body_font,
                palette.text_faint,
                body.center,
                anchor="center",
            )
            return

        previous_clip = surface.get_clip()
        surface.set_clip(body)
        max_scroll = max(0, len(self.rows) * self.row_height - body.height)
        self.scroll = max(0, min(max_scroll, self.scroll))
        start_index = self.scroll // self.row_height
        y_offset = body.y - (self.scroll % self.row_height)
        visible = body.height // self.row_height + 2
        for row_index in range(start_index, min(len(self.rows), start_index + visible)):
            row = self.rows[row_index]
            y = y_offset + (row_index - start_index) * self.row_height
            row_rect = pygame.Rect(body.x, y, body.width, self.row_height)
            if (row_index - start_index) % 2 == 1:
                pygame.draw.rect(surface, palette.surface_alt, row_rect)
            for column_index, column in enumerate(self.columns):
                value = row.get(column.key, "")
                color = palette.text
                if column.key in {"found", "success"}:
                    if value.endswith("%"):
                        try:
                            share = float(value[:-1])
                        except ValueError:
                            share = 0.0
                        if share >= 99.95:
                            color = palette.success
                        elif share > 0:
                            color = palette.warning
                        else:
                            color = palette.danger
                    else:
                        color = palette.success if value == "Yes" else palette.danger
                if column.align == "right":
                    draw_text(
                        surface,
                        truncate(body_font, value, widths[column_index] - 16),
                        body_font,
                        color,
                        (x_positions[column_index] + widths[column_index] - 8, y + self.row_height // 2),
                        anchor="midright",
                    )
                else:
                    draw_text(
                        surface,
                        truncate(body_font, value, widths[column_index] - 16),
                        body_font,
                        color,
                        (x_positions[column_index] + 8, y + self.row_height // 2),
                        anchor="midleft",
                    )
        surface.set_clip(previous_clip)
        if max_scroll > 0:
            bar = pygame.Rect(self.rect.right - 3, body.y, 3, body.height)
            pygame.draw.rect(surface, palette.border, bar, border_radius=2)
            thumb_height = max(20, int(body.height * body.height / (len(self.rows) * self.row_height)))
            thumb_y = body.y + int((body.height - thumb_height) * self.scroll / max_scroll)
            pygame.draw.rect(
                surface,
                palette.border_strong,
                (bar.x, thumb_y, 3, thumb_height),
                border_radius=2,
            )


class ProgressBar(Widget):
    """Determinate progress bar with an optional label."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        value: float = 0.0,
        label: str = "",
    ) -> None:
        super().__init__(rect)
        self.value = value
        self.label = label

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        palette = theme.palette
        track = pygame.Rect(self.rect.x, self.rect.centery - 3, self.rect.width, 6)
        pygame.draw.rect(surface, palette.surface_alt, track, border_radius=3)
        pygame.draw.rect(surface, palette.border, track, width=1, border_radius=3)
        fill = pygame.Rect(
            track.x, track.y, int(track.width * max(0.0, min(1.0, self.value))), 6
        )
        if fill.width:
            pygame.draw.rect(surface, palette.accent, fill, border_radius=3)
        if self.label:
            font = fonts().get(theme.type.caption)
            draw_text(
                surface,
                self.label,
                font,
                palette.text_muted,
                (self.rect.x, self.rect.y - 2),
            )


class ScrollArea(Widget):
    """Scroll offset tracker with a visible scrollbar."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        content_height: int = 0,
    ) -> None:
        super().__init__(rect)
        self.content_height = content_height
        self.offset = 0
        self._dragging = False

    def set_content_height(self, height: int) -> None:
        self.content_height = height
        self.offset = max(0, min(self.max_offset, self.offset))

    @property
    def max_offset(self) -> int:
        return max(0, self.content_height - self.rect.height)

    def scroll_by(self, amount: int) -> None:
        self.offset = max(0, min(self.max_offset, self.offset + amount))

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEWHEEL and self.rect.collidepoint(
            pygame.mouse.get_pos()
        ):
            self.scroll_by(-event.y * 52)
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            bar = pygame.Rect(self.rect.right - 8, self.rect.y, 8, self.rect.height)
            if bar.collidepoint(event.pos):
                self._dragging = True
                self._jump_to(event.pos[1])
                return True
        if event.type == pygame.MOUSEMOTION and self._dragging:
            self._jump_to(event.pos[1])
            return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._dragging = False
        return False

    def _jump_to(self, y: int) -> None:
        fraction = (y - self.rect.y) / max(1, self.rect.height)
        self.offset = int(fraction * self.max_offset)

    def draw(self, surface: pygame.Surface, theme: Theme) -> None:
        if self.max_offset <= 0:
            return
        palette = theme.palette
        track = pygame.Rect(self.rect.right - 6, self.rect.y, 4, self.rect.height)
        pygame.draw.rect(surface, palette.border, track, border_radius=2)
        thumb_height = max(
            24, int(self.rect.height * self.rect.height / self.content_height)
        )
        thumb_y = self.rect.y + int(
            (self.rect.height - thumb_height) * self.offset / self.max_offset
        )
        pygame.draw.rect(
            surface,
            palette.border_strong,
            (track.x, thumb_y, 4, thumb_height),
            border_radius=2,
        )
