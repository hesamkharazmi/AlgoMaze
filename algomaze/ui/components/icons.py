"""Minimal vector icons drawn with Pygame primitives."""

from __future__ import annotations

import math

import pygame

from algomaze.ui.theme import Color


def _points(rect: pygame.Rect, values: list[tuple[float, float]]) -> list[tuple[int, int]]:
    return [
        (int(rect.x + x * rect.width), int(rect.y + y * rect.height))
        for x, y in values
    ]


def draw_icon(
    surface: pygame.Surface,
    name: str,
    rect: pygame.Rect,
    color: Color,
    *,
    stroke: int = 1,
) -> None:
    """Draw a 16px-style line icon inside ``rect``."""
    cx, cy = rect.center
    w, h = rect.width, rect.height
    if name == "play":
        pygame.draw.polygon(
            surface, color, _points(rect, [(0.28, 0.18), (0.28, 0.82), (0.82, 0.5)])
        )
    elif name == "pause":
        bar_w = max(2, w // 5)
        pygame.draw.rect(surface, color, (int(cx - bar_w - 2), rect.y + 3, bar_w, h - 6))
        pygame.draw.rect(surface, color, (int(cx + 2), rect.y + 3, bar_w, h - 6))
    elif name == "next":
        pygame.draw.polygon(
            surface, color, _points(rect, [(0.2, 0.2), (0.2, 0.8), (0.65, 0.5)])
        )
        pygame.draw.rect(surface, color, (int(rect.x + 0.7 * w), rect.y + 3, max(2, w // 9), h - 6))
    elif name == "prev":
        pygame.draw.polygon(
            surface, color, _points(rect, [(0.8, 0.2), (0.8, 0.8), (0.35, 0.5)])
        )
        pygame.draw.rect(surface, color, (int(rect.x + 0.2 * w), rect.y + 3, max(2, w // 9), h - 6))
    elif name == "skip":
        pygame.draw.polygon(
            surface, color, _points(rect, [(0.1, 0.2), (0.1, 0.8), (0.45, 0.5)])
        )
        pygame.draw.polygon(
            surface, color, _points(rect, [(0.42, 0.2), (0.42, 0.8), (0.77, 0.5)])
        )
        pygame.draw.rect(surface, color, (int(rect.x + 0.8 * w), rect.y + 3, max(2, w // 9), h - 6))
    elif name in {"restart", "reset"}:
        radius = min(w, h) // 2 - 2
        arc_rect = pygame.Rect(cx - radius, cy - radius, radius * 2, radius * 2)
        pygame.draw.arc(surface, color, arc_rect, math.radians(35), math.radians(320), stroke)
        tip = (cx + int(radius * 0.72), cy - int(radius * 0.72))
        pygame.draw.polygon(
            surface,
            color,
            [(tip[0] - 4, tip[1] - 1), (tip[0] + 3, tip[1] - 4), (tip[0] + 1, tip[1] + 4)],
        )
    elif name == "generate":
        cell = max(2, w // 5)
        for row in range(3):
            for col in range(3):
                if (row + col) % 2 == 0:
                    pygame.draw.rect(
                        surface,
                        color,
                        (
                            rect.x + 2 + col * (cell + 1),
                            rect.y + 2 + row * (cell + 1),
                            cell,
                            cell,
                        ),
                        border_radius=1,
                    )
    elif name == "save":
        body = pygame.Rect(rect.x + 2, rect.y + 2, w - 4, h - 4)
        pygame.draw.rect(surface, color, body, width=stroke, border_radius=1)
        pygame.draw.rect(
            surface, color, (body.x + 3, body.y, body.width - 6, body.height // 3), border_radius=1
        )
        pygame.draw.rect(
            surface, color, (body.x + 4, body.centery, body.width - 8, body.height // 2 - 2), width=1
        )
    elif name == "sun":
        pygame.draw.circle(surface, color, (cx, cy), max(3, w // 5), stroke)
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            start = (cx + int(math.cos(rad) * w * 0.3), cy + int(math.sin(rad) * h * 0.3))
            end = (cx + int(math.cos(rad) * w * 0.42), cy + int(math.sin(rad) * h * 0.42))
            pygame.draw.line(surface, color, start, end, stroke)
    elif name == "moon":
        # Crescent built as a polygon so the cut-out stays transparent.
        radius = max(4.0, w * 0.36)
        inner = radius * 0.92
        offset = (w * 0.28, -h * 0.16)
        points: list[tuple[int, int]] = []
        for step in range(0, 241, 12):
            angle = math.radians(40 + step)
            points.append(
                (
                    int(cx + math.cos(angle) * radius),
                    int(cy + math.sin(angle) * radius),
                )
            )
        for step in range(240, -1, -12):
            angle = math.radians(40 + step)
            points.append(
                (
                    int(cx + offset[0] + math.cos(angle) * inner),
                    int(cy + offset[1] + math.sin(angle) * inner),
                )
            )
        pygame.draw.polygon(surface, color, points)
    elif name == "chevron_down":
        pygame.draw.lines(
            surface,
            color,
            False,
            [(rect.x + w * 0.25, cy - 2), (cx, cy + 3), (rect.x + w * 0.75, cy - 2)],
            stroke,
        )
    elif name == "chevron_right":
        pygame.draw.lines(
            surface,
            color,
            False,
            [(cx - 2, rect.y + h * 0.25), (cx + 3, cy), (cx - 2, rect.y + h * 0.75)],
            stroke,
        )
    elif name == "check":
        pygame.draw.lines(
            surface,
            color,
            False,
            [(rect.x + w * 0.2, cy), (rect.x + w * 0.42, rect.y + h * 0.72), (rect.x + w * 0.8, rect.y + h * 0.3)],
            stroke + 1,
        )
    elif name == "close":
        pygame.draw.line(surface, color, (rect.x + 4, rect.y + 4), (rect.right - 4, rect.bottom - 4), stroke)
        pygame.draw.line(surface, color, (rect.right - 4, rect.y + 4), (rect.x + 4, rect.bottom - 4), stroke)
    elif name == "plus":
        pygame.draw.line(surface, color, (cx - w // 4, cy), (cx + w // 4, cy), stroke)
        pygame.draw.line(surface, color, (cx, cy - h // 4), (cx, cy + h // 4), stroke)
    elif name == "minus":
        pygame.draw.line(surface, color, (cx - w // 4, cy), (cx + w // 4, cy), stroke)
    elif name == "maze":
        pygame.draw.rect(surface, color, (rect.x + 2, rect.y + 2, w - 4, h - 4), width=stroke, border_radius=1)
        pygame.draw.line(surface, color, (rect.x + 2, rect.y + h // 2), (rect.x + w // 2, rect.y + h // 2), stroke)
        pygame.draw.line(surface, color, (rect.x + w // 2, rect.y + 2), (rect.x + w // 2, rect.y + h // 3), stroke)
        pygame.draw.line(surface, color, (rect.x + w // 2, rect.y + h // 2), (rect.right - 2, rect.y + h // 2), stroke)
    elif name == "sort":
        heights = [0.35, 0.65, 0.45, 0.8]
        bar_w = max(2, (w - 8) // 5)
        for index, value in enumerate(heights):
            pygame.draw.rect(
                surface,
                color,
                (rect.x + 3 + index * (bar_w + 1), rect.bottom - 3 - int(value * (h - 6)), bar_w, int(value * (h - 6))),
                border_radius=1,
            )
    elif name == "lab":
        pygame.draw.polygon(
            surface,
            color,
            _points(rect, [(0.38, 0.12), (0.62, 0.12), (0.62, 0.42), (0.82, 0.84), (0.18, 0.84), (0.38, 0.42)]),
            stroke,
        )
        pygame.draw.line(surface, color, (rect.x + w * 0.3, rect.y + h * 0.66), (rect.x + w * 0.7, rect.y + h * 0.66), stroke)
    elif name == "learn":
        pygame.draw.rect(surface, color, (rect.x + 3, rect.y + 3, w - 6, h - 6), width=stroke, border_radius=1)
        pygame.draw.line(surface, color, (cx, rect.y + 3), (cx, rect.bottom - 3), stroke)
        pygame.draw.line(surface, color, (rect.x + 6, rect.y + 8), (cx - 3, rect.y + 8), stroke)
        pygame.draw.line(surface, color, (cx + 3, rect.y + 8), (rect.right - 6, rect.y + 8), stroke)
    elif name == "compare":
        pygame.draw.rect(surface, color, (rect.x + 2, rect.y + 3, w // 2 - 3, h - 6), width=stroke, border_radius=1)
        pygame.draw.rect(surface, color, (cx + 1, rect.y + 3, w // 2 - 3, h - 6), width=stroke, border_radius=1)
    elif name == "manual":
        pygame.draw.circle(surface, color, (cx, cy), max(4, w // 3), stroke)
        pygame.draw.line(surface, color, (cx, rect.y + 2), (cx, rect.y + 5), stroke)
        pygame.draw.line(surface, color, (cx, rect.bottom - 5), (cx, rect.bottom - 2), stroke)
        pygame.draw.line(surface, color, (rect.x + 2, cy), (rect.x + 5, cy), stroke)
        pygame.draw.line(surface, color, (rect.right - 5, cy), (rect.right - 2, cy), stroke)
    elif name == "search":
        pygame.draw.circle(surface, color, (cx - 2, cy - 2), max(4, w // 4), stroke)
        pygame.draw.line(surface, color, (cx + 2, cy + 2), (rect.right - 3, rect.bottom - 3), stroke)
    elif name == "chart":
        pygame.draw.line(surface, color, (rect.x + 3, rect.y + 3), (rect.x + 3, rect.bottom - 3), stroke)
        pygame.draw.line(surface, color, (rect.x + 3, rect.bottom - 3), (rect.right - 3, rect.bottom - 3), stroke)
        pygame.draw.lines(
            surface,
            color,
            False,
            [(rect.x + 6, rect.bottom - 7), (rect.x + 10, rect.bottom - 12), (rect.x + 14, rect.bottom - 9), (rect.right - 5, rect.y + 5)],
            stroke,
        )
    elif name == "download":
        pygame.draw.line(surface, color, (cx, rect.y + 2), (cx, rect.bottom - 6), stroke)
        pygame.draw.lines(
            surface,
            color,
            False,
            [(cx - 4, rect.bottom - 10), (cx, rect.bottom - 6), (cx + 4, rect.bottom - 10)],
            stroke,
        )
        pygame.draw.line(surface, color, (rect.x + 3, rect.bottom - 2), (rect.right - 3, rect.bottom - 2), stroke)
    elif name == "dot":
        pygame.draw.circle(surface, color, (cx, cy), max(2, w // 5))
