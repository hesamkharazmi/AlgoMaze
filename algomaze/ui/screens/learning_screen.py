"""Algorithm Learning Center screen.

Content lives in :mod:`algomaze.learning.content` as plain data.  This module
only handles navigation and typography, so the same articles can be reused by
documentation tooling.
"""

from __future__ import annotations

from dataclasses import dataclass

import pygame

from algomaze.learning.content import ARTICLES, CATEGORIES, Article, Block
from algomaze.ui.components.base import WidgetHost
from algomaze.ui.components.controls import TextInput
from algomaze.ui.components.primitives import (
    draw_badge,
    draw_text,
    truncate,
    wrap_text,
)
from algomaze.ui.screens.base import Screen
from algomaze.ui.theme import Theme, fonts, mix

CATEGORY_KEYS = [name for name, _ in CATEGORIES]
ARTICLES_BY_CATEGORY: dict[str, list[Article]] = {
    name: [ARTICLES[key] for key in keys if key in ARTICLES]
    for name, keys in CATEGORIES
}


@dataclass(slots=True)
class LaidOutBlock:
    kind: str
    block: Block
    y: int
    height: int
    lines: tuple[str, ...] = ()
    row_heights: tuple[int, ...] = ()


class LearningScreen(Screen):
    key = "learning"
    title = "Learning Center"
    subtitle = "Plain-English explanations, pseudocode, complexity, and the mistakes worth avoiding."

    def __init__(self, app) -> None:
        super().__init__(app)
        self.host = WidgetHost()
        self.category = CATEGORY_KEYS[0]
        self.article_key = ARTICLES_BY_CATEGORY[self.category][0].key
        self.query = ""
        self.scroll = 0
        self._layout: list[LaidOutBlock] = []
        self._layout_key: tuple[str, int] | None = None
        self._content_height = 0
        self._library_panel = pygame.Rect(0, 0, 0, 0)
        self._article_panel = pygame.Rect(0, 0, 0, 0)
        self._list_rect = pygame.Rect(0, 0, 0, 0)
        self._article_area = pygame.Rect(0, 0, 0, 0)
        self._category_rects: list[tuple[str, pygame.Rect]] = []
        self._article_rects: list[tuple[str, pygame.Rect]] = []
        self._search_input: TextInput | None = None

    # ------------------------------------------------------------------
    @property
    def article(self) -> Article:
        return ARTICLES[self.article_key]

    def build(self) -> None:
        self.host.clear()
        self._library_panel = pygame.Rect(self.rect.x, self.rect.y, 288, self.rect.height)
        gap = 14
        self._article_panel = pygame.Rect(
            self._library_panel.right + gap,
            self.rect.y,
            self.rect.right - self._library_panel.right - gap,
            self.rect.height,
        )
        self._list_rect = pygame.Rect(
            self._library_panel.x + 14,
            self._library_panel.y + 112,
            self._library_panel.width - 28,
            self._library_panel.height - 128,
        )
        self._article_area = pygame.Rect(
            self._article_panel.x + 24,
            self._article_panel.y + 108,
            self._article_panel.width - 48,
            self._article_panel.height - 124,
        )
        self._search_input = TextInput(
            (self._library_panel.x + 14, self._library_panel.y + 46, self._library_panel.width - 28, 48),
            "Find an article",
            self.query,
            self._on_query,
            placeholder="Search topics…",
            max_length=40,
            tooltip="Filter articles by title, category, or summary.",
        )
        self.host.add(self._search_input)
        self._layout = []
        self._layout_key = None
        self.scroll = min(self.scroll, self._max_scroll())

    # ------------------------------------------------------------------
    def _on_query(self, value: str) -> None:
        self.query = value
        self.scroll = 0

    def _filtered_articles(self) -> list[Article]:
        if not self.query.strip():
            return ARTICLES_BY_CATEGORY.get(self.category, [])
        needle = self.query.strip().lower()
        return [
            article
            for article in ARTICLES.values()
            if needle in article.title.lower()
            or needle in article.category.lower()
            or needle in article.summary.lower()
        ]

    def _select_category(self, category: str) -> None:
        self.category = category
        self.query = ""
        if self._search_input is not None:
            self._search_input.value = ""
        articles = ARTICLES_BY_CATEGORY.get(category, [])
        if articles:
            self.article_key = articles[0].key
        self.scroll = 0
        self._layout_key = None

    def _select_article(self, key: str) -> None:
        self.article_key = key
        self.scroll = 0
        self._layout_key = None

    def _max_scroll(self) -> int:
        return max(0, self._content_height - self._article_area.height)

    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> bool:
        if self.host.handle_event(event):
            return True
        if event.type == pygame.MOUSEWHEEL:
            if self._article_panel.collidepoint(pygame.mouse.get_pos()):
                self.scroll = max(0, min(self._max_scroll(), self.scroll - event.y * 56))
                return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for category, rect in self._category_rects:
                if rect.collidepoint(event.pos):
                    self._select_category(category)
                    return True
            for key, rect in self._article_rects:
                if rect.collidepoint(event.pos):
                    self._select_article(key)
                    return True
        if TextInput.active is None and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_PAGEUP:
                self.scroll = max(0, self.scroll - self._article_area.height)
                return True
            if event.key == pygame.K_PAGEDOWN:
                self.scroll = min(self._max_scroll(), self.scroll + self._article_area.height)
                return True
        return False

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _article_layout(self, article: Article, width: int) -> list[LaidOutBlock]:
        theme = self.theme
        title_font = fonts().get(theme.type.title, "semibold")
        heading_font = fonts().get(theme.type.subtitle, "semibold")
        subheading_font = fonts().get(theme.type.body_large, "semibold")
        body_font = fonts().get(theme.type.body)
        small_font = fonts().get(theme.type.small)
        micro_font = fonts().get(theme.type.micro)
        mono_font = pygame.font.SysFont(
            "DejaVu Sans Mono, Liberation Mono, monospace", 12
        )

        blocks: list[LaidOutBlock] = []
        y = 0
        for block in article.blocks:
            if block.kind == "h2":
                lines = wrap_text(heading_font, block.text, width)
                height = 18 + len(lines) * 24 + 8
                blocks.append(LaidOutBlock("h2", block, y, height, tuple(lines)))
            elif block.kind == "h3":
                lines = wrap_text(subheading_font, block.text, width)
                height = 12 + len(lines) * 20 + 4
                blocks.append(LaidOutBlock("h3", block, y, height, tuple(lines)))
            elif block.kind == "p":
                lines = wrap_text(body_font, block.text, width)
                height = len(lines) * 20 + 10
                blocks.append(LaidOutBlock("p", block, y, height, tuple(lines)))
            elif block.kind == "bullets":
                lines: list[str] = []
                for item in block.items:
                    wrapped = wrap_text(body_font, item, width - 20)
                    lines.append("• " + wrapped[0] if wrapped else "•")
                    lines.extend("  " + line for line in wrapped[1:])
                height = len(lines) * 20 + 10
                blocks.append(LaidOutBlock("bullets", block, y, height, tuple(lines)))
            elif block.kind == "code":
                code_lines: list[str] = []
                for raw in block.text.split("\n"):
                    code_lines.extend(
                        wrap_text(mono_font, raw, width - 24) if raw else [""]
                    )
                height = len(code_lines) * 18 + 24
                blocks.append(LaidOutBlock("code", block, y, height, tuple(code_lines)))
            elif block.kind == "callout":
                lines = wrap_text(small_font, block.text, width - 28)
                height = len(lines) * 18 + 38
                blocks.append(LaidOutBlock("callout", block, y, height, tuple(lines)))
            elif block.kind == "table":
                columns = max(1, len(block.headers))
                row_height = 30
                height = 28 + row_height * max(1, len(block.rows)) + 12
                blocks.append(
                    LaidOutBlock(
                        "table",
                        block,
                        y,
                        height,
                        (),
                        tuple(row_height for _ in range(max(1, len(block.rows)))),
                    )
                )
            y += blocks[-1].height if blocks else 0
        self._content_height = y
        return blocks

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        self._draw_library(surface)
        self._draw_article(surface)
        self.host.draw_widgets(surface, theme)
        self.host.draw_overlays(surface, theme)

    def _draw_library(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        panel = self._library_panel
        self.panel(surface, panel)
        draw_text(
            surface,
            "Library",
            fonts().get(theme.type.body_large, "semibold"),
            palette.text,
            (panel.x + 14, panel.y + 14),
        )
        draw_text(
            surface,
            f"{len(ARTICLES)} articles",
            fonts().get(theme.type.micro),
            palette.text_faint,
            (panel.right - 14, panel.y + 18),
            anchor="topright",
        )

        y = panel.y + 116
        self._category_rects = []
        draw_text(
            surface,
            "CATEGORIES",
            fonts().get(theme.type.micro, "semibold"),
            palette.text_faint,
            (panel.x + 14, y),
        )
        y += 18
        for category in CATEGORY_KEYS:
            rect = pygame.Rect(panel.x + 10, y, panel.width - 20, 28)
            self._category_rects.append((category, rect))
            selected = category == self.category and not self.query
            if selected:
                pygame.draw.rect(
                    surface,
                    mix(palette.surface, palette.accent, 0.16),
                    rect,
                    border_radius=theme.radii.sm,
                )
                pygame.draw.rect(
                    surface,
                    palette.accent,
                    (rect.x, rect.y + 6, 2, rect.height - 12),
                    border_radius=1,
                )
            color = palette.accent if selected else palette.text_muted
            draw_text(
                surface,
                category,
                fonts().get(theme.type.small, "medium" if selected else "regular"),
                color,
                (rect.x + 12, rect.centery),
                anchor="midleft",
            )
            count = len(ARTICLES_BY_CATEGORY.get(category, []))
            draw_text(
                surface,
                str(count),
                fonts().get(theme.type.micro),
                palette.text_faint,
                (rect.right - 10, rect.centery),
                anchor="midright",
            )
            y += 30

        y += 10
        pygame.draw.line(surface, palette.border, (panel.x + 14, y), (panel.right - 14, y))
        y += 12
        draw_text(
            surface,
            "ARTICLES" if not self.query else "SEARCH RESULTS",
            fonts().get(theme.type.micro, "semibold"),
            palette.text_faint,
            (panel.x + 14, y),
        )
        y += 18

        articles = self._filtered_articles()
        self._article_rects = []
        available = panel.bottom - 16 - y
        row_height = 30
        max_rows = max(1, available // row_height)
        for article in articles[:max_rows]:
            rect = pygame.Rect(panel.x + 10, y, panel.width - 20, row_height)
            self._article_rects.append((article.key, rect))
            selected = article.key == self.article_key
            if selected:
                pygame.draw.rect(
                    surface,
                    palette.surface_alt,
                    rect,
                    border_radius=theme.radii.sm,
                )
            color = palette.accent if selected else palette.text_muted
            draw_text(
                surface,
                truncate(fonts().get(theme.type.small), article.title, rect.width - 18),
                fonts().get(theme.type.small, "medium" if selected else "regular"),
                color,
                (rect.x + 10, rect.centery),
                anchor="midleft",
            )
            y += row_height
        if len(articles) > max_rows:
            draw_text(
                surface,
                f"+{len(articles) - max_rows} more — use search",
                fonts().get(theme.type.micro),
                palette.text_faint,
                (panel.x + 20, y + 4),
            )

    def _draw_article(self, surface: pygame.Surface) -> None:
        theme = self.theme
        palette = theme.palette
        panel = self._article_panel
        self.panel(surface, panel)
        article = self.article
        width = panel.width - 48
        if self._layout_key != (article.key, width):
            self._layout = self._article_layout(article, width)
            self._layout_key = (article.key, width)
            self.scroll = min(self.scroll, self._max_scroll())

        draw_text(
            surface,
            article.title,
            fonts().get(theme.type.display, "semibold"),
            palette.text,
            (panel.x + 24, panel.y + 18),
        )
        draw_badge(
            surface,
            (panel.right - 24 - 110, panel.y + 24),
            article.category,
            theme,
            color=palette.accent,
        )
        summary_font = fonts().get(theme.type.body)
        summary_lines = wrap_text(summary_font, article.summary, width - 120)
        y = panel.y + 52
        for line in summary_lines:
            draw_text(surface, line, summary_font, palette.text_muted, (panel.x + 24, y))
            y += 20
        y += 6
        pygame.draw.line(
            surface, palette.border, (panel.x + 24, y), (panel.right - 24, y)
        )

        area = self._article_area
        previous = surface.get_clip()
        surface.set_clip(area)
        y = area.y - self.scroll
        for item in self._layout:
            self._draw_block(surface, item, panel.x + 24, y, width)
            y += item.height
        surface.set_clip(previous)

        if self._max_scroll() > 0:
            track = pygame.Rect(panel.right - 14, area.y, 4, area.height)
            pygame.draw.rect(surface, palette.border, track, border_radius=2)
            thumb_height = max(
                28,
                int(area.height * area.height / max(1, self._content_height)),
            )
            thumb_y = area.y + int(
                (area.height - thumb_height) * self.scroll / max(1, self._max_scroll())
            )
            pygame.draw.rect(
                surface,
                palette.border_strong,
                (track.x, thumb_y, 4, thumb_height),
                border_radius=2,
            )
            draw_text(
                surface,
                "Scroll to read",
                fonts().get(theme.type.micro),
                palette.text_faint,
                (panel.right - 24, panel.bottom - 18),
                anchor="bottomright",
            )

    def _draw_block(
        self,
        surface: pygame.Surface,
        item: LaidOutBlock,
        x: int,
        y: int,
        width: int,
    ) -> None:
        theme = self.theme
        palette = theme.palette
        block = item.block
        if item.kind == "h2":
            font = fonts().get(theme.type.subtitle, "semibold")
            for index, line in enumerate(item.lines):
                draw_text(surface, line, font, palette.text, (x, y + 10 + index * 24))
        elif item.kind == "h3":
            font = fonts().get(theme.type.body_large, "semibold")
            for index, line in enumerate(item.lines):
                draw_text(
                    surface,
                    line,
                    font,
                    palette.text,
                    (x, y + 10 + index * 20),
                )
        elif item.kind == "p":
            font = fonts().get(theme.type.body)
            for index, line in enumerate(item.lines):
                draw_text(
                    surface,
                    line,
                    font,
                    palette.text_muted,
                    (x, y + index * 20),
                )
        elif item.kind == "bullets":
            font = fonts().get(theme.type.body)
            for index, line in enumerate(item.lines):
                draw_text(
                    surface,
                    line,
                    font,
                    palette.text_muted,
                    (x, y + index * 20),
                )
        elif item.kind == "code":
            rect = pygame.Rect(x, y, width, item.height)
            pygame.draw.rect(surface, palette.surface_alt, rect, border_radius=theme.radii.md)
            pygame.draw.rect(
                surface, palette.border, rect, width=1, border_radius=theme.radii.md
            )
            font = pygame.font.SysFont(
                "DejaVu Sans Mono, Liberation Mono, monospace", 12
            )
            for index, line in enumerate(item.lines):
                draw_text(
                    surface,
                    line,
                    font,
                    palette.text,
                    (x + 12, y + 12 + index * 18),
                )
        elif item.kind == "callout":
            rect = pygame.Rect(x, y, width, item.height)
            pygame.draw.rect(
                surface,
                mix(palette.surface, palette.accent, 0.10),
                rect,
                border_radius=theme.radii.md,
            )
            pygame.draw.rect(
                surface,
                mix(palette.border, palette.accent, 0.35),
                rect,
                width=1,
                border_radius=theme.radii.md,
            )
            pygame.draw.rect(
                surface,
                palette.accent,
                (rect.x, rect.y + 8, 2, rect.height - 16),
                border_radius=1,
            )
            draw_text(
                surface,
                block.label.upper(),
                fonts().get(theme.type.micro, "semibold"),
                palette.accent,
                (x + 14, y + 10),
            )
            font = fonts().get(theme.type.small)
            for index, line in enumerate(item.lines):
                draw_text(
                    surface,
                    line,
                    font,
                    palette.text_muted,
                    (x + 14, y + 28 + index * 18),
                )
        elif item.kind == "table":
            self._draw_table(surface, item, x, y, width)

    def _draw_table(
        self,
        surface: pygame.Surface,
        item: LaidOutBlock,
        x: int,
        y: int,
        width: int,
    ) -> None:
        theme = self.theme
        palette = theme.palette
        block = item.block
        columns = max(1, len(block.headers))
        first = int((width - 16) * 0.26) if columns >= 3 else (width - 16) // columns
        rest = max(1, (width - 16 - first) // max(1, columns - 1))
        widths = [first] + [rest] * (columns - 1)
        widths[-1] = width - 16 - sum(widths[:-1])
        header_font = fonts().get(theme.type.micro, "semibold")
        cell_font = fonts().get(theme.type.caption)
        row_height = 30
        for index, header in enumerate(block.headers):
            draw_text(
                surface,
                header.upper(),
                header_font,
                palette.text_faint,
                (x + sum(widths[:index]) + 8, y + 8),
            )
        pygame.draw.line(
            surface,
            palette.border,
            (x, y + 26),
            (x + width - 16, y + 26),
        )
        for row_index, row in enumerate(block.rows):
            row_y = y + 28 + row_index * row_height
            if row_index % 2 == 1:
                pygame.draw.rect(
                    surface,
                    palette.surface_alt,
                    (x, row_y, width - 16, row_height),
                )
            for column_index, value in enumerate(row[:columns]):
                draw_text(
                    surface,
                    truncate(cell_font, value, widths[column_index] - 16),
                    cell_font,
                    palette.text if column_index == 0 else palette.text_muted,
                    (x + sum(widths[:column_index]) + 8, row_y + 8),
                )
        pygame.draw.line(
            surface,
            palette.border,
            (x, y + 28 + len(block.rows) * row_height),
            (x + width - 16, y + 28 + len(block.rows) * row_height),
        )

    def shortcuts(self) -> list[tuple[str, str]]:
        return [("PageUp / PageDown", "Scroll the article")]
