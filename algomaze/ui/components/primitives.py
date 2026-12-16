"""Low-level drawing primitives shared by all widgets."""

from __future__ import annotations

import pygame

from algomaze.ui.theme import Color, Theme, fonts


def draw_text(
    surface: pygame.Surface,
    text: str,
    font: pygame.font.Font,
    color: Color,
    position: tuple[int, int],
    *,
    anchor: str = "topleft",
) -> pygame.Rect:
    """Render text and return its bounding rectangle."""
    rendered = font.render(text, True, color)
    rect = rendered.get_rect()
    setattr(rect, anchor, position)
    surface.blit(rendered, rect)
    return rect


def text_width(font: pygame.font.Font, text: str) -> int:
    return font.size(text)[0]


def truncate(font: pygame.font.Font, text: str, max_width: int) -> str:
    """Shorten text with an ellipsis until it fits."""
    if font.size(text)[0] <= max_width:
        return text
    ellipsis = "…"
    while text and font.size(text + ellipsis)[0] > max_width:
        text = text[:-1]
    return text + ellipsis


def wrap_text(
    font: pygame.font.Font, text: str, max_width: int
) -> list[str]:
    """Greedy word wrapping that respects explicit newlines."""
    lines: list[str] = []
    for paragraph in text.split("\n"):
        if not paragraph:
            lines.append("")
            continue
        words = paragraph.split(" ")
        current = ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            if font.size(candidate)[0] <= max_width or not current:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    theme: Theme,
    *,
    fill: Color | None = None,
    border: Color | None = None,
    radius: int | None = None,
) -> None:
    """Draw a neutral card with an optional one-pixel border."""
    radius = theme.radii.md if radius is None else radius
    pygame.draw.rect(
        surface,
        fill or theme.palette.surface,
        rect,
        border_radius=radius,
    )
    if border is not None:
        pygame.draw.rect(
            surface,
            border,
            rect,
            width=1,
            border_radius=radius,
        )


def draw_divider(
    surface: pygame.Surface, x1: int, y: int, x2: int, color: Color
) -> None:
    pygame.draw.line(surface, color, (x1, y), (x2, y), 1)


def draw_keycap(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    theme: Theme,
) -> None:
    """Draw a small keyboard hint."""
    pygame.draw.rect(
        surface, theme.palette.surface_alt, rect, border_radius=theme.radii.sm
    )
    pygame.draw.rect(
        surface,
        theme.palette.border,
        rect,
        width=1,
        border_radius=theme.radii.sm,
    )
    font = fonts().get(theme.type.micro, "medium")
    draw_text(
        surface,
        label,
        font,
        theme.palette.text_muted,
        rect.center,
        anchor="center",
    )


def draw_badge(
    surface: pygame.Surface,
    position: tuple[int, int],
    label: str,
    theme: Theme,
    *,
    color: Color | None = None,
    filled: bool = False,
) -> pygame.Rect:
    """Draw a compact status pill and return its rectangle."""
    font = fonts().get(theme.type.micro, "medium")
    width = font.size(label)[0] + 14
    height = 18
    rect = pygame.Rect(position[0], position[1], width, height)
    accent = color or theme.palette.accent
    if filled:
        pygame.draw.rect(surface, accent, rect, border_radius=9)
        text_color = theme.palette.accent_text
    else:
        pygame.draw.rect(
            surface, theme.palette.surface_alt, rect, border_radius=9
        )
        pygame.draw.rect(surface, accent, rect, width=1, border_radius=9)
        text_color = accent
    draw_text(
        surface, label, font, text_color, rect.center, anchor="center"
    )
    return rect


def alpha_rect(
    surface: pygame.Surface,
    rect: pygame.Rect,
    color: Color,
    alpha: int,
    radius: int = 0,
) -> None:
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(
        layer, (*color, alpha), layer.get_rect(), border_radius=radius
    )
    surface.blit(layer, rect.topleft)
