"""Randomised Kruskal's algorithm for perfect maze generation."""

from __future__ import annotations

import random
import time

from algomaze.algorithms.generation.common import (
    finish_weights,
    new_closed_maze,
    record_event,
)
from algomaze.core.events import GenerationEvent, GenerationEventKind
from algomaze.core.maze import iter_adjacent_edges
from algomaze.core.metrics import GenerationResult


class DisjointSet:
    """Union-find with path compression and union by rank."""

    def __init__(self, size: int) -> None:
        self.parent = list(range(size))
        self.rank = [0] * size

    def find(self, item: int) -> int:
        root = item
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[item] != item:
            self.parent[item], item = root, self.parent[item]
        return root

    def union(self, a: int, b: int) -> bool:
        """Join two sets.  Return ``False`` when already connected."""
        root_a, root_b = self.find(a), self.find(b)
        if root_a == root_b:
            return False
        if self.rank[root_a] < self.rank[root_b]:
            root_a, root_b = root_b, root_a
        self.parent[root_b] = root_a
        if self.rank[root_a] == self.rank[root_b]:
            self.rank[root_a] += 1
        return True


def generate_kruskal(
    width: int,
    height: int,
    *,
    seed: int | None = None,
    weighted: bool = False,
    record_events: bool = True,
) -> GenerationResult:
    """Generate a perfect maze by joining components with shuffled edges."""
    started = time.perf_counter_ns()
    rng = random.Random(seed)
    maze = new_closed_maze(
        width, height, seed=seed, generator="kruskal", weighted=weighted
    )
    events: list[GenerationEvent] | None = [] if record_events else None

    edges = list(iter_adjacent_edges(width, height))
    rng.shuffle(edges)
    sets = DisjointSet(width * height)

    for a, b in edges:
        index_a = a[0] * width + a[1]
        index_b = b[0] * width + b[1]
        if sets.union(index_a, index_b):
            maze.carve(a, b)
            record_event(events, GenerationEventKind.CARVE, a, b)
            record_event(events, GenerationEventKind.VISIT, b)

    finish_weights(maze, rng, weighted)
    return GenerationResult(
        maze=maze,
        events=events or [],
        elapsed_ns=time.perf_counter_ns() - started,
    )
