"""A* search with configurable admissible heuristics."""

from __future__ import annotations

import heapq
import itertools
import time

from algomaze.algorithms.pathfinding.common import (
    SearchRecorder,
    empty_result,
    reconstruct_path,
)
from algomaze.algorithms.pathfinding.heuristics import get_heuristic
from algomaze.core.maze import Maze
from algomaze.core.metrics import SearchResult

Position = tuple[int, int]


def astar(
    maze: Maze,
    start: Position | None = None,
    goal: Position | None = None,
    *,
    heuristic: str = "manhattan",
    record_events: bool = True,
) -> SearchResult:
    """Find a minimum-cost path using ``f(n) = g(n) + h(n)``.

    With four-directional movement and strictly positive cell weights, all
    bundled heuristics are admissible and consistent: each returns a lower
    bound that never overestimates the remaining cost.  The zero heuristic
    makes A* behave exactly like Dijkstra's algorithm.
    """
    started = time.perf_counter_ns()
    start = start if start is not None else maze.start
    goal = goal if goal is not None else maze.goal
    recorder = SearchRecorder(
        "astar", heuristic=heuristic, record_events=record_events
    )

    if (
        goal is None
        or not maze.in_bounds(start)
        or not maze.in_bounds(goal)
        or maze.is_blocked(start)
        or maze.is_blocked(goal)
    ):
        return empty_result(
            "astar",
            heuristic=heuristic,
            elapsed_ns=time.perf_counter_ns() - started,
        )

    heuristic_fn = get_heuristic(heuristic)
    counter = itertools.count()
    g_scores: dict[Position, int] = {start: 0}
    predecessors: dict[Position, Position | None] = {start: None}
    finalized: set[Position] = set()
    discovered: set[Position] = {start}
    start_priority = heuristic_fn(start, goal)
    heap: list[tuple[float, int, Position]] = [
        (start_priority, next(counter), start)
    ]
    recorder.discover(start, 0, start_priority, 1)
    found = False

    while heap:
        _, _, current = heapq.heappop(heap)
        if current in finalized:
            continue
        current_cost = g_scores[current]
        finalized.add(current)
        frontier_size = len(discovered - finalized)
        priority = current_cost + heuristic_fn(current, goal)
        recorder.visit(current, current_cost, priority, frontier_size)
        if current == goal:
            found = True
            break
        for nxt in maze.neighbors(current):
            new_cost = current_cost + maze.enter_cost(nxt)
            if new_cost < g_scores.get(nxt, float("inf")):
                g_scores[nxt] = new_cost
                predecessors[nxt] = current
                priority = new_cost + heuristic_fn(nxt, goal)
                heapq.heappush(heap, (priority, next(counter), nxt))
                if nxt in discovered:
                    frontier_size = len(discovered - finalized)
                    recorder.update(nxt, new_cost, priority, frontier_size)
                else:
                    discovered.add(nxt)
                    frontier_size = len(discovered - finalized)
                    recorder.discover(nxt, new_cost, priority, frontier_size)

    elapsed = time.perf_counter_ns() - started
    if not found:
        return recorder.finish(found=False, path=[], path_cost=None, elapsed_ns=elapsed)

    path = reconstruct_path(predecessors, start, goal)
    return recorder.finish(
        found=True,
        path=path,
        path_cost=g_scores[goal],
        elapsed_ns=elapsed,
    )
