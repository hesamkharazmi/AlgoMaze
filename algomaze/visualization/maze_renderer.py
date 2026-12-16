"""Pygame renderer for the maze and search overlays."""

from __future__ import annotations

from dataclasses import dataclass

import pygame

from algomaze.core.cell import DELTAS, Direction
from algomaze.core.maze import Maze
from algomaze.ui.theme import Theme, fonts, mix
from algomaze.visualization.trace import SearchFrame

Position = tuple[int, int]


@dataclass(frozen=True)
class MazeGeometry:
    cell: float
    origin_x: float
    origin_y: float
    width: int
    height: int

    def cell_rect(self, position: Position, inset: int = 0) -> pygame.Rect:
        row, col = position
        x = int(round(self.origin_x + col * self.cell)) + inset
        y = int(round(self.origin_y + row * self.cell)) + inset
        size = max(1, int(round(self.cell)) - inset * 2)
        return pygame.Rect(x, y, size, size)

    def cell_center(self, position: Position) -> tuple[int, int]:
        rect = self.cell_rect(position)
        return rect.center

    def position_at(self, point: tuple[int, int]) -> Position | None:
        x, y = point
        col = int((x - self.origin_x) // self.cell)
        row = int((y - self.origin_y) // self.cell)
        if 0 <= row < self.height and 0 <= col < self.width:
            return (row, col)
        return None


def maze_geometry(maze: Maze, rect: pygame.Rect, padding: int = 8) -> MazeGeometry:
    """Fit the grid into ``rect`` while preserving square cells."""
    available_w = max(1, rect.width - padding * 2)
    available_h = max(1, rect.height - padding * 2)
    cell = min(available_w / maze.width, available_h / maze.height)
    width = cell * maze.width
    height = cell * maze.height
    origin_x = rect.x + (rect.width - width) / 2
    origin_y = rect.y + (rect.height - height) / 2
    return MazeGeometry(cell, origin_x, origin_y, maze.width, maze.height)


class MazeRenderer:
    """Draws a maze, optional search frame, and entity markers.

    The static wall layer is cached until the maze revision, size, or theme
    changes.  Overlays are cheap enough to redraw every frame.
    """

    def __init__(self) -> None:
        self._cache_surface: pygame.Surface | None = None
        self._cache_key: tuple[object, ...] | None = None

    def draw(
        self,
        surface: pygame.Surface,
        maze: Maze,
        rect: pygame.Rect,
        theme: Theme,
        *,
        frame: SearchFrame | None = None,
        player: Position | None = None,
        show_values: bool = False,
        revision: int = 0,
        highlight_path: bool = True,
    ) -> MazeGeometry:
        geometry = maze_geometry(maze, rect)
        key = (
            id(maze),
            revision,
            rect.size,
            theme.palette.name,
            maze.width,
            maze.height,
        )
        if key != self._cache_key:
            self._cache_surface = self._render_base(maze, rect, geometry, theme)
            self._cache_key = key
        if self._cache_surface is not None:
            surface.blit(self._cache_surface, rect.topleft)

        if frame is not None:
            self._draw_frame(surface, maze, geometry, frame, theme, highlight_path)
            if show_values:
                self._draw_values(surface, geometry, frame, theme)
        self._draw_markers(surface, maze, geometry, theme, frame, player)
        pygame.draw.rect(
            surface,
            theme.palette.border,
            rect,
            width=1,
            border_radius=theme.radii.md,
        )
        return geometry

    # ------------------------------------------------------------------
    def _render_base(
        self,
        maze: Maze,
        rect: pygame.Rect,
        geometry: MazeGeometry,
        theme: Theme,
    ) -> pygame.Surface:
        palette = theme.palette
        layer = pygame.Surface(rect.size, pygame.SRCALPHA)
        layer.fill(palette.surface_alt)
        offset = rect.topleft
        cell = geometry.cell
        wall_width = 1 if cell < 9 else (2 if cell < 20 else 3)

        for row in range(maze.height):
            for col in range(maze.width):
                cell_data = maze.cells[row][col]
                cell_rect = geometry.cell_rect((row, col))
                cell_rect.move_ip(-offset[0], -offset[1])
                if cell_data.blocked:
                    pygame.draw.rect(layer, palette.wall, cell_rect)
                else:
                    pygame.draw.rect(layer, palette.surface, cell_rect)

        for row in range(maze.height):
            for col in range(maze.width):
                cell_data = maze.cells[row][col]
                rect_cell = geometry.cell_rect((row, col))
                x, y = rect_cell.x - offset[0], rect_cell.y - offset[1]
                size = cell
                if cell_data.has_wall(Direction.NORTH):
                    pygame.draw.line(
                        layer, palette.wall, (x, y), (x + size, y), wall_width
                    )
                if cell_data.has_wall(Direction.WEST):
                    pygame.draw.line(
                        layer, palette.wall, (x, y), (x, y + size), wall_width
                    )
                if col == maze.width - 1 and cell_data.has_wall(Direction.EAST):
                    pygame.draw.line(
                        layer,
                        palette.wall,
                        (x + size, y),
                        (x + size, y + size),
                        wall_width,
                    )
                if row == maze.height - 1 and cell_data.has_wall(Direction.SOUTH):
                    pygame.draw.line(
                        layer,
                        palette.wall,
                        (x, y + size),
                        (x + size, y + size),
                        wall_width,
                    )
        return layer

    # ------------------------------------------------------------------
    def _draw_frame(
        self,
        surface: pygame.Surface,
        maze: Maze,
        geometry: MazeGeometry,
        frame: SearchFrame,
        theme: Theme,
        highlight_path: bool,
    ) -> None:
        palette = theme.palette
        for position in frame.visited:
            pygame.draw.rect(
                surface, palette.cell_visited, geometry.cell_rect(position)
            )
        for position in frame.frontier:
            pygame.draw.rect(
                surface, palette.cell_frontier, geometry.cell_rect(position)
            )
        if highlight_path and frame.path:
            width = max(2, int(geometry.cell * 0.22))
            points = [geometry.cell_center(position) for position in frame.path]
            for position in frame.path:
                pygame.draw.rect(
                    surface, palette.cell_path, geometry.cell_rect(position)
                )
            if len(points) > 1:
                pygame.draw.lines(
                    surface, mix(palette.cell_path, palette.text, 0.3), False, points, max(1, width // 2)
                )
        if frame.current is not None:
            current = geometry.cell_rect(frame.current)
            pygame.draw.rect(
                surface,
                palette.cell_current,
                current,
                width=max(2, int(geometry.cell * 0.16)),
                border_radius=2,
            )

    def _draw_values(
        self,
        surface: pygame.Surface,
        geometry: MazeGeometry,
        frame: SearchFrame,
        theme: Theme,
    ) -> None:
        if geometry.cell < 22:
            return
        font = fonts().get(max(8, int(geometry.cell * 0.3)), "medium")
        for position, value in frame.values.items():
            text = f"{value:g}" if isinstance(value, float) else str(value)
            draw_pos = geometry.cell_center(position)
            pygame.draw.circle(
                surface, theme.palette.surface_alt, draw_pos, max(6, int(geometry.cell * 0.28))
            )
            rendered = font.render(text, True, theme.palette.text)
            surface.blit(rendered, rendered.get_rect(center=draw_pos))

    def _draw_markers(
        self,
        surface: pygame.Surface,
        maze: Maze,
        geometry: MazeGeometry,
        theme: Theme,
        frame: SearchFrame | None,
        player: Position | None,
    ) -> None:
        palette = theme.palette
        cell = geometry.cell
        radius = max(4, int(cell * 0.28))
        label_font = fonts().get(max(8, int(cell * 0.32)), "semibold")

        for position, color, label in (
            (maze.start, palette.cell_start, "S"),
            (maze.goal, palette.cell_goal, "G"),
        ):
            if position is None:
                continue
            center = geometry.cell_center(position)
            pygame.draw.circle(surface, color, center, radius)
            if cell >= 18:
                text = label_font.render(label, True, (255, 255, 255))
                surface.blit(text, text.get_rect(center=center))

        if player is not None:
            center = geometry.cell_center(player)
            pygame.draw.circle(surface, palette.surface, center, radius + 2)
            pygame.draw.circle(surface, palette.player, center, radius)
            if cell >= 18:
                text = label_font.render("P", True, palette.accent_text)
                surface.blit(text, text.get_rect(center=center))
