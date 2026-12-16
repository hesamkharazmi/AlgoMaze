"""Headless integration tests for the Pygame interface.

These tests render every screen for real using SDL's dummy video driver.  They
are slower than the pure-Python tests but they catch layout exceptions,
widget wiring errors, and state-machine bugs that unit tests cannot see.
"""

from __future__ import annotations

import pygame
import pytest

from algomaze.app import AlgoMazeApp
from algomaze.learning.content import ARTICLES, CATEGORIES


@pytest.fixture(scope="module")
def app():
    application = AlgoMazeApp(size=(1280, 800), headless=True, theme_mode="dark")
    yield application
    pygame.quit()


def test_app_starts_on_the_maze_screen(app: AlgoMazeApp) -> None:
    assert app.current_key == "maze"
    assert set(app.screens) == {"maze", "sorting", "benchmark", "learning"}


def test_every_screen_renders(app: AlgoMazeApp) -> None:
    for key in ("maze", "sorting", "benchmark", "learning"):
        app.switch_screen(key)
        surface = app.render_once()
        assert surface.get_size() == (1280, 800)
        assert app.current_key == key


def test_sidebar_navigation_clicks(app: AlgoMazeApp) -> None:
    app.switch_screen("maze")
    app.render_once()  # populates nav rectangles
    target = app._nav_rects["sorting"]
    app.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, button=1, pos=target.center
        )
    )
    assert app.current_key == "sorting"


def test_theme_toggle_switches_palette(app: AlgoMazeApp) -> None:
    start = app.theme_mode
    start_background = app.theme.palette.bg
    app.toggle_theme()
    assert app.theme_mode != start
    assert app.theme.palette.bg != start_background
    app.render_once()
    app.toggle_theme()
    assert app.theme_mode == start


def test_help_dialog_opens_and_closes(app: AlgoMazeApp) -> None:
    app.toggle_help()
    assert app.help_open
    app.render_once()
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert not app.help_open


def test_maze_screen_mode_switching(app: AlgoMazeApp) -> None:
    app.switch_screen("maze")
    screen = app.screens["maze"]
    for mode in ("manual", "search", "compare", "manual"):
        screen._on_mode(mode)
        app.render_once()
        assert screen.mode == mode


def test_maze_generators_and_algorithms_render(app: AlgoMazeApp) -> None:
    app.switch_screen("maze")
    screen = app.screens["maze"]
    for generator in ("dfs_backtracker", "prims", "kruskal", "random_obstacles"):
        screen._on_generator(generator)
        app.render_once()
        assert screen.generator == generator
    screen._on_guaranteed(False)
    app.render_once()
    screen._on_guaranteed(True)
    app.render_once()

    screen._on_mode("search")
    for algorithm in ("bfs", "dfs", "dijkstra", "astar"):
        screen._on_algorithm(algorithm)
        app.render_once()
        assert screen.algorithm == algorithm
    for heuristic in ("manhattan", "euclidean", "chebyshev", "zero"):
        screen._on_heuristic(heuristic)
        app.render_once()
        assert screen.heuristic == heuristic


def test_maze_comparison_and_manual_navigation(app: AlgoMazeApp) -> None:
    app.switch_screen("maze")
    screen = app.screens["maze"]
    screen._on_mode("compare")
    app.render_once()
    for algorithm in ("bfs", "dfs", "dijkstra", "astar"):
        screen._on_compare_toggle(algorithm, algorithm != "dfs")
    app.render_once()

    screen._on_mode("manual")
    screen.maze.open_all()
    screen._reset_manual()
    start = screen.player
    screen.handle_event(
        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0)
    )
    app.render_once()
    assert screen.player == (start[0], start[1] + 1)
    assert screen.moves == 1


def test_sorting_screen_algorithms_and_playback(app: AlgoMazeApp) -> None:
    app.switch_screen("sorting")
    screen = app.screens["sorting"]
    for algorithm in ("bubble", "insertion", "selection", "merge", "quick"):
        screen._on_algorithm(algorithm)
        app.render_once()
        assert screen.algorithm == algorithm
    for distribution in (
        "random",
        "sorted",
        "reverse",
        "nearly_sorted",
        "duplicates",
    ):
        screen._on_distribution(distribution)
        app.render_once()
        assert screen.distribution == distribution

    screen._step(5)
    screen._step(-2)
    app.render_once()
    screen._skip()
    app.render_once()
    screen._reset_only()
    app.render_once()


def test_learning_screen_categories_and_search(app: AlgoMazeApp) -> None:
    app.switch_screen("learning")
    screen = app.screens["learning"]
    assert screen.article.key in ARTICLES
    for category, _keys in CATEGORIES:
        screen._select_category(category)
        app.render_once()
        assert screen.category == category

    screen._on_query("heap")
    app.render_once()
    results = screen._filtered_articles()
    assert results
    assert all(
        "heap" in (
            article.title + article.category + article.summary
        ).lower()
        for article in results
    )


def test_benchmark_screen_renders_without_running(app: AlgoMazeApp) -> None:
    app.switch_screen("benchmark")
    screen = app.screens["benchmark"]
    screen._on_mode("comprehensive")
    assert screen.mode == "comprehensive"
    app.render_once()
    screen._on_mode("quick")
    assert screen.mode == "quick"
    app.render_once()
    assert screen.shortcuts() == []


def test_keyboard_shortcuts_are_documented(app: AlgoMazeApp) -> None:
    app.switch_screen("maze")
    for key in ("maze", "sorting", "learning"):
        entries = app.screens[key].shortcuts()
        assert all(isinstance(item, tuple) and len(item) == 2 for item in entries)
    app.render_once()
