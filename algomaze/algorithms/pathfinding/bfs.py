"""Breadth-first search: shortest path in number of moves (unweighted)."""

from __future__ import annotations

import time
from collections import deque

from algomaze.algorithms.pathfinding.common import (
    SearchRecorder,
    compute_path_cost,
    empty_result,
    reconstruct_path,
)
from algomaze.core.maze import Maze
from algomaze.core.metrics import SearchResult

Position = tuple[int, int]


def breadth_first_search(
    maze: Maze,
    start: Position | None = None,
    goal: Position | None = None,
    *,
    record_events: bool = True,
) -> SearchResult:
    """Find the fewest-move path using a FIFO queue.

    BFS is complete on finite graphs and optimal when every edge costs the
    same.  It ignores cell weights, so on a weighted maze it minimises moves,
    not total cost.
    """
    started = time.perf_counter_ns()
    start = start if start is not None else maze.start
    goal = goal if goal is not None else maze.goal
    recorder = SearchRecorder("bfs", record_events=record_events)

    if (
        goal is None
        or not maze.in_bounds(start)
        or not maze.in_bounds(goal)
        or maze.is_blocked(start)
        or maze.is_blocked(goal)
    ):
        return empty_result("bfs", elapsed_ns=time.perf_counter_ns() - started)

    predecessors: dict[Position, Position | None] = {start: None}
    queue: deque[Position] = deque([start])
    recorder.discover(start, 0, None, len(queue))
    found = False

    while queue:
        current = queue.popleft()
        recorder.visit(current, 0, None, len(queue))
        if current == goal:
            found = True
            break
        for nxt in maze.neighbors(current):
            if nxt not in predecessors:
                predecessors[nxt] = current
                queue.append(nxt)
                recorder.discover(nxt, 0, None, len(queue))

    elapsed = time.perf_counter_ns() - started
    if not found:
        return recorder.finish(found=False, path=[], path_cost=None, elapsed_ns=elapsed)

    path = reconstruct_path(predecessors, start, goal)
    return recorder.finish(
        found=True,
        path=path,
        path_cost=compute_path_cost(maze, path),
        elapsed_ns=elapsed,
    )
