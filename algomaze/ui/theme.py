"""Central design system for AlgoMaze.

Every colour, spacing value, radius, font size, and component dimension lives
here.  Screens and widgets never hard-code visual constants.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pygame

Color = tuple[int, int, int]
ASSET_DIR = Path(__file__).resolve().parents[2] / "assets"
FONT_DIR = ASSET_DIR / "fonts"

FONT_FILES = {
    "regular": FONT_DIR / "Inter-Regular.ttf",
    "medium": FONT_DIR / "Inter-Medium.ttf",
    "semibold": FONT_DIR / "Inter-SemiBold.ttf",
    "bold": FONT_DIR / "Inter-Bold.ttf",
}

# Consistent algorithm colours, reused by the UI and every chart.
ALGORITHM_COLORS: dict[str, str] = {
    "bfs": "#4C8DFF",
    "dfs": "#A879F5",
    "dijkstra": "#2FA37A",
    "astar": "#E08A3C",
    "bubble": "#D96C75",
    "insertion": "#5B9BD5",
    "selection": "#D4B25A",
    "merge": "#63A86B",
    "quick": "#A879F5",
}


@dataclass(frozen=True, slots=True)
class Palette:
    name: str
    bg: Color
    surface: Color
    surface_alt: Color
    surface_hover: Color
    border: Color
    border_strong: Color
    text: Color
    text_muted: Color
    text_faint: Color
    accent: Color
    accent_hover: Color
    accent_text: Color
    success: Color
    warning: Color
    danger: Color
    wall: Color
    cell_visited: Color
    cell_frontier: Color
    cell_current: Color
    cell_path: Color
    cell_start: Color
    cell_goal: Color
    player: Color
    shadow: Color
    chart_bg: str
    chart_grid: str


DARK = Palette(
    name="dark",
    bg=(14, 16, 20),
    surface=(20, 23, 29),
    surface_alt=(25, 29, 36),
    surface_hover=(31, 36, 45),
    border=(39, 45, 56),
    border_strong=(58, 66, 81),
    text=(233, 236, 242),
    text_muted=(156, 165, 180),
    text_faint=(110, 119, 134),
    accent=(112, 168, 255),
    accent_hover=(143, 189, 255),
    accent_text=(12, 17, 26),
    success=(79, 180, 133),
    warning=(231, 171, 81),
    danger=(232, 113, 113),
    wall=(174, 184, 200),
    cell_visited=(35, 48, 69),
    cell_frontier=(96, 76, 36),
    cell_current=(224, 166, 76),
    cell_path=(38, 96, 76),
    cell_start=(46, 154, 108),
    cell_goal=(190, 91, 91),
    player=(112, 168, 255),
    shadow=(0, 0, 0),
    chart_bg="#15181e",
    chart_grid="#2a303b",
)

LIGHT = Palette(
    name="light",
    bg=(246, 247, 249),
    surface=(255, 255, 255),
    surface_alt=(249, 250, 252),
    surface_hover=(242, 244, 247),
    border=(226, 229, 234),
    border_strong=(200, 205, 213),
    text=(23, 26, 32),
    text_muted=(96, 104, 116),
    text_faint=(138, 146, 158),
    accent=(37, 99, 235),
    accent_hover=(29, 78, 216),
    accent_text=(255, 255, 255),
    success=(30, 138, 91),
    warning=(176, 118, 20),
    danger=(196, 63, 63),
    wall=(48, 56, 70),
    cell_visited=(218, 231, 250),
    cell_frontier=(251, 230, 186),
    cell_current=(238, 177, 72),
    cell_path=(174, 229, 205),
    cell_start=(33, 148, 99),
    cell_goal=(200, 84, 84),
    player=(37, 99, 235),
    shadow=(24, 30, 42),
    chart_bg="#ffffff",
    chart_grid="#e4e7ec",
)


@dataclass(frozen=True, slots=True)
class Spacing:
    xxs: int = 2
    xs: int = 4
    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 24
    xxl: int = 32


@dataclass(frozen=True, slots=True)
class Radii:
    sm: int = 4
    md: int = 6
    lg: int = 8


@dataclass(frozen=True, slots=True)
class Typography:
    micro: int = 10
    caption: int = 11
    small: int = 12
    body: int = 13
    body_large: int = 14
    subtitle: int = 16
    title: int = 20
    display: int = 26


@dataclass(frozen=True, slots=True)
class Dimensions:
    sidebar_width: int = 216
    header_height: int = 58
    control_height: int = 30
    button_height: int = 30
    row_height: int = 30
    config_width: int = 276
    metrics_width: int = 272
    panel_padding: int = 16
    content_padding: int = 18
    border_width: int = 1


@dataclass(frozen=True, slots=True)
class Theme:
    palette: Palette
    spacing: Spacing = Spacing()
    radii: Radii = Radii()
    type: Typography = Typography()
    dims: Dimensions = Dimensions()

    @property
    def is_dark(self) -> bool:
        return self.palette.name == "dark"


@lru_cache(maxsize=4)
def get_theme(mode: str = "dark") -> Theme:
    return Theme(palette=DARK if mode == "dark" else LIGHT)


class FontBook:
    """Cached Inter fonts with a graceful system fallback."""

    def __init__(self) -> None:
        self._cache: dict[tuple[int, str], pygame.font.Font] = {}
        self._fallback = pygame.font.match_font(
            "inter,noto sans,dejavu sans,liberation sans"
        )

    def get(self, size: int, weight: str = "regular") -> pygame.font.Font:
        key = (int(size), weight)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        path = FONT_FILES.get(weight, FONT_FILES["regular"])
        if path.exists():
            font = pygame.font.Font(str(path), int(size))
        else:
            font = pygame.font.SysFont(
                "Inter, Noto Sans, DejaVu Sans",
                int(size),
                bold=weight in {"semibold", "bold"},
            )
        self._cache[key] = font
        return font


_font_book: FontBook | None = None


def fonts() -> FontBook:
    global _font_book
    if _font_book is None:
        _font_book = FontBook()
    return _font_book


def mix(a: Color, b: Color, amount: float) -> Color:
    """Linear blend between two colours (0 -> a, 1 -> b)."""
    amount = max(0.0, min(1.0, amount))
    return tuple(
        int(round(a[index] + (b[index] - a[index]) * amount))
        for index in range(3)
    )  # type: ignore[return-value]
