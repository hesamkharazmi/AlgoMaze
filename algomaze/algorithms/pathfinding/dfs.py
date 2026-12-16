"""Depth-first search: a complete but non-optimal graph traversal."""

from __future__ import annotations

import time

from algomaze.algorithms.pathfinding.common import (
    SearchRecorder,
    compute_path_cost,
    empty_result,
    reconstruct_path,
)
from algomaze.core.maze import Maze
from algomaze.core.metrics import SearchResult

Position = tuple[int, int]


def depth_first_search(
    maze: Maze,
    start: Position | None = None,
    goal: Position | None = None,
    *,
    record_events: bool = True,
) -> SearchResult:
    """Find *a* path using a LIFO stack.

    DFS is complete on finite graphs because it eventually explores every
    reachable node.  It does **not** guarantee a shortest path, neither in
    moves nor in weighted cost.
    """
    started = time.perf_counter_ns()
    start = start if start is not None else maze.start
    goal = goal if goal is not None else maze.goal
    recorder = SearchRecorder("dfs", record_events=record_events)

    if (
        goal is None
        or not maze.in_bounds(start)
        or not maze.in_bounds(goal)
        or maze.is_blocked(start)
        or maze.is_blocked(goal)
    ):
        return empty_result("dfs", elapsed_ns=time.perf_counter_ns() - started)

    predecessors: dict[Position, Position | None] = {start: None}
    stack: list[Position] = [start]
    recorder.discover(start, 0, None, len(stack))
    found = False

    while stack:
        current = stack.pop()
        recorder.visit(current, 0, None, len(stack))
        if current == goal:
            found = True
            break
        # Reverse so that the first neighbour in N, E, S, W order is popped
        # first.  This only affects which valid path DFS returns.
        for nxt in reversed(maze.neighbor_list(current)):
            if nxt not in predecessors:
                predecessors[nxt] = current
                stack.append(nxt)
                recorder.discover(nxt, 0, None, len(stack))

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
