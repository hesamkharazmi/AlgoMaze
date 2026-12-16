"""Pygame renderer for sorting bars and state overlays."""

from __future__ import annotations

import pygame

from algomaze.ui.components.primitives import alpha_rect, draw_text
from algomaze.ui.theme import Theme, fonts, mix
from algomaze.visualization.trace import SortFrame


class SortingRenderer:
    """Draws an array as vertical bars with algorithm state colours."""

    def draw(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        frame: SortFrame,
        theme: Theme,
    ) -> None:
        palette = theme.palette
        values = frame.values
        if not values:
            font = fonts().get(theme.type.small)
            draw_text(
                surface,
                "Generate an array to begin",
                font,
                palette.text_faint,
                rect.center,
                anchor="center",
            )
            return

        if frame.range_bounds is not None:
            low, high = frame.range_bounds
            band = pygame.Rect(
                rect.x + int(rect.width * low / len(values)),
                rect.y,
                max(2, int(rect.width * (high - low + 1) / len(values))),
                rect.height,
            )
            alpha_rect(surface, band, palette.accent, 18, radius=theme.radii.sm)

        data_min = min(0, min(values))
        data_max = max(1, max(values))
        span = max(1, data_max - data_min)
        top_padding = 18
        bottom_padding = 10
        plot_top = rect.y + top_padding
        plot_height = max(1, rect.height - top_padding - bottom_padding)
        zero_y = plot_top + int((data_max / span) * plot_height)

        count = len(values)
        slot = rect.width / count
        gap = 1 if slot < 6 else 2
        bar_width = max(1, int(slot) - gap)
        active = set(frame.active_indices)
        font = fonts().get(theme.type.micro, "medium")

        for index, value in enumerate(values):
            x = rect.x + int(index * slot) + gap // 2
            value_y = plot_top + int(((data_max - value) / span) * plot_height)
            bar_top = min(value_y, zero_y)
            bar_height = max(1, abs(zero_y - value_y))
            if index in active:
                color = palette.accent
            elif frame.pivot == index:
                color = palette.warning
            elif index in frame.sorted_indices:
                color = palette.success
            elif frame.range_bounds and frame.range_bounds[0] <= index <= frame.range_bounds[1]:
                color = mix(palette.surface, palette.accent, 0.48)
            else:
                color = mix(palette.surface, palette.text_muted, 0.42)
            bar = pygame.Rect(x, bar_top, bar_width, bar_height)
            pygame.draw.rect(
                surface,
                color,
                bar,
                border_radius=2 if bar_width > 4 else 0,
            )
            if bar_width >= 22 and count <= 60:
                draw_text(
                    surface,
                    str(value),
                    font,
                    palette.text_muted,
                    (bar.centerx, bar_top - 4),
                    anchor="midbottom",
                )

        if frame.merge_bounds is not None:
            _, mid, _ = frame.merge_bounds
            split_x = rect.x + int((mid + 0.5) * slot)
            pygame.draw.line(
                surface,
                palette.warning,
                (split_x, rect.y + 4),
                (split_x, rect.bottom - 4),
                1,
            )

        pygame.draw.line(
            surface,
            palette.border_strong,
            (rect.x, zero_y),
            (rect.right, zero_y),
            1,
        )
