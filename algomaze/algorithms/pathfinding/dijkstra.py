"""Dijkstra's algorithm: minimum-cost paths with a priority queue."""

from __future__ import annotations

import heapq
import itertools
import time

from algomaze.algorithms.pathfinding.common import (
    SearchRecorder,
    empty_result,
    reconstruct_path,
)
from algomaze.core.maze import Maze
from algomaze.core.metrics import SearchResult

Position = tuple[int, int]


def dijkstra(
    maze: Maze,
    start: Position | None = None,
    goal: Position | None = None,
    *,
    record_events: bool = True,
) -> SearchResult:
    """Find the minimum-cost path on a graph with strictly positive weights.

    A binary heap is used as the priority queue.  Each cell is finalised once;
    stale heap entries are skipped.  The returned cost is the sum of entry
    weights after the start cell.
    """
    started = time.perf_counter_ns()
    start = start if start is not None else maze.start
    goal = goal if goal is not None else maze.goal
    recorder = SearchRecorder("dijkstra", record_events=record_events)

    if (
        goal is None
        or not maze.in_bounds(start)
        or not maze.in_bounds(goal)
        or maze.is_blocked(start)
        or maze.is_blocked(goal)
    ):
        return empty_result(
            "dijkstra", elapsed_ns=time.perf_counter_ns() - started
        )

    counter = itertools.count()
    g_scores: dict[Position, int] = {start: 0}
    predecessors: dict[Position, Position | None] = {start: None}
    finalized: set[Position] = set()
    discovered: set[Position] = {start}
    heap: list[tuple[int, int, Position]] = [(0, next(counter), start)]
    recorder.discover(start, 0, 0, 1)
    found = False

    while heap:
        current_cost, _, current = heapq.heappop(heap)
        if current in finalized:
            continue
        if current_cost > g_scores.get(current, float("inf")):
            continue
        finalized.add(current)
        frontier_size = len(discovered - finalized)
        recorder.visit(current, current_cost, current_cost, frontier_size)
        if current == goal:
            found = True
            break
        for nxt in maze.neighbors(current):
            new_cost = current_cost + maze.enter_cost(nxt)
            if new_cost < g_scores.get(nxt, float("inf")):
                g_scores[nxt] = new_cost
                predecessors[nxt] = current
                heapq.heappush(heap, (new_cost, next(counter), nxt))
                if nxt in discovered:
                    frontier_size = len(discovered - finalized)
                    recorder.update(nxt, new_cost, new_cost, frontier_size)
                else:
                    discovered.add(nxt)
                    frontier_size = len(discovered - finalized)
                    recorder.discover(nxt, new_cost, new_cost, frontier_size)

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
