# Python fundamentals

This guide explains the Python concepts used in AlgoMaze. It assumes you can
write a loop and a function. Every example is a pattern that appears in the
project, simplified for clarity.

## 1. Modules and packages

A module is a `.py` file. A package is a directory with an `__init__.py`. The
package `__init__.py` usually re-exports the public API:

```python
# algomaze/algorithms/sorting/__init__.py
from algomaze.algorithms.sorting.bubble import bubble_sort
from algomaze.algorithms.sorting.merge import merge_sort

__all__ = ["bubble_sort", "merge_sort"]
```

`__all__` is documentation and a hint for `from package import *`. It does not
enforce privacy.

Absolute imports (`from algomaze.core.maze import Maze`) are used everywhere.
Relative imports are avoided so files remain easy to move and read.

## 2. Type hints

Type hints document intent and let editors and type checkers catch mistakes:

```python
Position = tuple[int, int]

def reconstruct_path(
    predecessors: dict[Position, Position | None],
    start: Position,
    goal: Position,
) -> list[Position]:
    ...
```

`from __future__ import annotations` makes annotations lazy strings, so modern
syntax works on older interpreters and avoids some circular imports. The project
requires Python 3.11+, so `X | None` is valid at runtime as well.

Hints are not enforced by Python. The tests are what actually check behavior.

## 3. Dataclasses

Dataclasses remove boilerplate for classes that mostly hold data:

```python
from dataclasses import dataclass, field

@dataclass(slots=True)
class SearchResult:
    algorithm: str
    found: bool
    path: list[Position] = field(default_factory=list)
    path_length: int = 0
    elapsed_ns: int = 0
```

- `@dataclass` generates `__init__`, `__repr__`, and `__eq__`.
- `slots=True` reduces per-object memory and prevents accidental new attributes.
- `field(default_factory=list)` creates a new list per instance. Never write
  `path: list = []` in a dataclass; that would share one list across instances.
- `frozen=True` makes an instance immutable. Events use it so replay cannot
  modify history.

```python
@dataclass(frozen=True, slots=True)
class SearchEvent:
    kind: EventKind
    position: Position | None = None
    distance: float | None = None
```

Immutable events are safe to share between threads and easy to compare in tests.

## 4. Enums

Enums replace magic strings:

```python
from enum import Enum

class EventKind(str, Enum):
    DISCOVER = "discover"
    VISIT = "visit"
    PATH = "path"
    DONE = "done"
```

Subclassing `str` makes values serialise naturally and compare equal to their
string value when needed. Use `is` for enum identity, `==` for strings.

## 5. Containers

| Container | Ordering | Lookup | Typical use in AlgoMaze |
|---|---|---|---|
| `list` | insertion order | `O(n)` membership | paths, event logs, arrays |
| `dict` | insertion order | `O(1)` average | parents, distances, indexes |
| `set` | unordered | `O(1)` average | visited, discovered |
| `deque` | both ends | `O(1)` ends | BFS queue |
| `heapq` | min-heap | `O(log n)` push/pop | Dijkstra and A* frontier |

```python
from collections import deque
queue = deque([start])
current = queue.popleft()   # O(1)
queue.append(neighbour)     # O(1)
```

Never use `list.pop(0)` as a queue; it shifts every element and makes BFS
`O(V²)`.

## 6. Comprehensions and generators

Comprehensions build containers compactly:

```python
passable = [
    (row, col)
    for row in range(height)
    for col in range(width)
    if not maze.cells[row][col].blocked
]
```

Generators produce values lazily:

```python
def iter_adjacent_edges(width, height):
    for row in range(height):
        for col in range(width):
            if col + 1 < width:
                yield (row, col), (row, col + 1)
            if row + 1 < height:
                yield (row, col), (row + 1, col)
```

`yield` suspends the function and resumes on the next iteration. This avoids
materialising a huge list when the caller only needs a stream.

A generator can only be consumed once. If you need to iterate twice, store it in
a list.

## 7. Functions as values

Callbacks make the UI configurable without subclasses:

```python
def add_button(label, callback):
    button = Button(rect, label, callback)
    ...

add_button("Generate", lambda: self._generate(animate=False))
```

A lambda is a small anonymous function. The default-argument trick captures a
loop variable correctly:

```python
for mode in ("start", "goal", "corners"):
    Button(..., lambda m=mode: self._on_placement(m))
```

Without `m=mode`, every lambda would see the final value of `mode`.

## 8. Exceptions and validation

Fail loudly at the boundary, then trust internal invariants:

```python
def generate_maze(method, width, height, ...):
    try:
        generator = GENERATORS[method]
    except KeyError as exc:
        raise ValueError(f"Unknown maze generator: {method!r}") from exc
```

- `raise ... from exc` preserves the original cause.
- `ValueError` means a caller supplied a bad value.
- `KeyError` is an implementation detail that is translated into a domain error.
- Tests assert both the happy path and the failure path.

## 9. Paths and files

`pathlib` is clearer than string concatenation:

```python
from pathlib import Path

root = Path(__file__).resolve().parents[2]
path = root / "results" / "runs" / "report.json"
path.parent.mkdir(parents=True, exist_ok=True)
text = path.read_text(encoding="utf-8")
```

Always pass `encoding="utf-8"` when reading or writing text. The default depends
on the operating system.

## 10. Timing and profiling

```python
import time

started = time.perf_counter_ns()
result = algorithm()
elapsed = time.perf_counter_ns() - started
```

- `time.perf_counter_ns()` is monotonic and high resolution; use it for elapsed
  time.
- `time.time()` can jump when the system clock is adjusted; do not benchmark
  with it.
- `time.process_time_ns()` measures CPU time, not wall time.

`tracemalloc` measures Python allocations:

```python
import tracemalloc

tracemalloc.start()
tracemalloc.reset_peak()
result = algorithm()
current, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
```

It slows execution, which is why AlgoMaze never combines timing and memory in
the same run.

## 11. Testing with pytest

```python
import pytest

@pytest.mark.parametrize("algorithm", ["bfs", "dfs", "dijkstra", "astar"])
def test_all_algorithms_find_a_path(algorithm):
    result = run_search(algorithm, maze)
    assert result.found
    assert result.path[0] == maze.start
    assert result.path[-1] == maze.goal
```

- A test function starts with `test_`.
- `assert` is the assertion mechanism; pytest rewrites it to show values.
- `@pytest.mark.parametrize` runs the same test for several inputs.
- Fixtures provide setup. `tmp_path` is a temporary directory.
- `pytest.raises(ValueError)` checks that bad input fails.

Tests should check behavior, not implementation. For example, a pathfinding test
verifies that every consecutive pair of cells is adjacent and open, not that a
particular data structure was used.

## 12. Headless rendering

Pygame can render without a window:

```python
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame
pygame.init()
surface = pygame.display.set_mode((1280, 800))
```

This is how the UI tests and asset capture work. It exercises real drawing code
without requiring a display server.

## 13. Common mistakes in this project's domain

- **Mutating a shared list.** `run_sort` copies the input before sorting; tests
  assert the caller's list is unchanged.
- **Confusing `path_length` and `path_cost`.** On weighted mazes they differ.
- **Counting swaps as writes or vice versa.** The tracer defines both and every
  algorithm uses the same methods.
- **Using recursion for deep mazes.** DFS generation and search use explicit
  stacks to avoid `RecursionError`.
- **Benchmarking with event recording on.** Recording allocates objects and
  changes the measurement.
- **Assuming A* is always faster.** Heuristics can fail to prune on open grids.
- **Forgetting to clear text input focus.** A hidden screen could otherwise
  consume keystrokes.
- **Hard-coding colors in screens.** All visual constants live in the theme.

## 14. Suggested exercises

1. Add a new heuristic and prove it is admissible or find a maze where it
   overestimates.
2. Implement BFS with a list and measure the slowdown on a 101×101 maze.
3. Replace the explicit DFS stack with recursion and observe the recursion
   limit on a large maze.
4. Write a test that fails if a sort reports a swap without two writes.
5. Add a CLI flag that changes the benchmark seed and verify reproducibility.
