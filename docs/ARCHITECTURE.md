# Architecture

AlgoMaze is a desktop application with one hard rule: **algorithms never import
Pygame**. Search, generation, and sorting code operate on plain Python objects
and record optional events. The interface replays those events. The benchmark
runner consumes the same algorithms without a window. This separation is what
makes the project testable, benchmarkable, and honest about what it measures.

![Architecture diagram](assets/architecture.svg)

## Layers

| Layer | Package | Responsibility | May import |
|---|---|---|---|
| Core | `algomaze.core` | Grid model, cells, event records, result containers | Standard library |
| Algorithms | `algomaze.algorithms` | Generation, pathfinding, sorting | Core, standard library |
| Visualisation | `algomaze.visualization` | Event replay, maze and bar renderers | Core, Pygame |
| Interface | `algomaze.ui` | Theme, widgets, screens | Visualisation, algorithms (for labels only), Pygame |
| Application | `algomaze.app` | Window, navigation, global shortcuts | UI |
| Benchmarking | `algomaze.benchmarking` | Headless experiments, statistics, exports, charts | Algorithms, core, Matplotlib |
| Learning | `algomaze.learning` | Structured articles rendered by the UI and docs | Standard library |
| Utilities | `algomaze.utils` | Formatting, seeds, timing, memory, environment | Standard library |

Dependencies point downwards. `benchmarking` and `visualization` are siblings:
neither imports the other. The benchmark never constructs a screen, and the UI
never re-implements a measurement.

## Module map

```text
algomaze/
├── app.py                     window shell, sidebar, header, dialog, routing
├── core/
│   ├── cell.py                wall bit flags, directions, positions
│   ├── maze.py                grid model, carving, weights, JSON persistence
│   ├── events.py              immutable SearchEvent / SortEvent / GenerationEvent
│   └── metrics.py             SearchResult / SortResult / GenerationResult
├── algorithms/
│   ├── generation/            DFS backtracker, Prim, Kruskal, obstacles
│   ├── pathfinding/           BFS, DFS, Dijkstra, A*, heuristics
│   └── sorting/               Bubble, Insertion, Selection, Merge, Quick
├── visualization/
│   ├── trace.py               frame reconstruction and checkpoints
│   ├── maze_renderer.py       cached static walls plus dynamic overlays
│   └── sorting_renderer.py    bar rendering and highlight states
├── ui/
│   ├── theme.py               colours, spacing, radii, typography, fonts
│   ├── components/            widget host, controls, primitives, icons
│   └── screens/               maze, sorting, benchmark, learning
├── benchmarking/
│   ├── runner.py              configs, trials, grouping, report object
│   ├── statistics.py          mean, median, SD, percentiles
│   ├── export.py              JSON, per-trial CSV, summary CSV
│   └── charts.py              Matplotlib PNG and SVG figures
├── learning/content.py        24 plain-data articles
└── utils/                     formatting, seeds, timing, environment
```

## The model

A maze is a rectangular grid of `Cell` objects. Each cell stores four wall bits
(`N`, `E`, `S`, `W`), a `blocked` flag, and a positive traversal `weight`.
Opening a passage removes the wall from **both** cells, so adjacency is
consistent in both directions.

```mermaid
classDiagram
    class Maze {
        int width
        int height
        Position start
        Position goal
        bool weighted
        list~list~Cell~~ cells
        cell(position) Cell
        carve(a, b)
        is_open_between(a, b) bool
        reachable_from(origin) set
        is_solvable() bool
        clone() Maze
        save(path)
        load(path)$ Maze
    }
    class Cell {
        int row
        int col
        int walls
        bool blocked
        int weight
        has_wall(direction) bool
    }
    class SearchResult {
        bool found
        list path
        int path_length
        int path_cost
        int expanded
        int discovered
        int max_frontier
        int elapsed_ns
        list events
    }
    Maze "1" *-- "many" Cell
```

Perfect generators produce spanning trees: every passable cell is connected and
there is exactly one route between any two cells. Random obstacle fields are
open grids with blocked cells; when *Guarantee a path* is enabled, a candidate
obstacle is reverted if it disconnects the destination. The unrestricted mode
deliberately allows unreachable states so the interface can demonstrate them.

Weighted mode assigns each cell a value from 1 to 9. Entering a cell costs its
weight; the start cell is free. Consequently `path_length` (moves) and
`path_cost` (weighted sum) are different metrics. BFS minimises the former;
Dijkstra and A* minimise the latter.

## The event model

Algorithms are written as ordinary loops. When event recording is enabled they
emit immutable dataclasses:

```python
SearchEvent(kind=EventKind.VISIT, position=(4, 7), distance=12, priority=19)
SortEvent(SortEventKind.COMPARE, indices=(3, 8))
SortEvent(SortEventKind.WRITE, indices=(3,), value=17)
GenerationEvent(GenerationEventKind.CARVE, position=(2, 2), other=(2, 3))
```

`SearchRecorder` and `SortTracer` own the counters, so every algorithm uses the
same definition of a comparison, swap, or expansion. The benchmark disables
recording with `record_events=False`; this removes list growth and object
allocation from the timed section.

```mermaid
sequenceDiagram
    participant Screen
    participant Algorithm
    participant Recorder
    participant Replay
    Screen->>Algorithm: run(maze, record_events=True)
    Algorithm->>Recorder: discover / update / visit
    Algorithm->>Recorder: path / done
    Recorder-->>Screen: event list
    Screen->>Replay: frame_at(index)
    Replay-->>Screen: frontier, visited, path, counters
    Screen-->>Screen: draw one frame
```

### Forward and backward stepping

`SearchTraceView` builds three indexes once: first discovery, final visit, and
path membership for each cell. Reconstructing a frame is then a scan of those
indexes, not a re-run of the algorithm. Any event index can be requested, so
backward stepping is as cheap as forward stepping.

`SortReplay` is stateful because every swap and write mutates the array. It
stores a full frame every 250 events. Seeking to index `n` restores the nearest
checkpoint and applies at most 249 events. `frame_at(-1)` returns the untouched
input array, which lets the interface step back to the starting state.

### Why events instead of callbacks into the UI

- **Testability:** traces are plain lists that tests can inspect.
- **Determinism:** replay does not depend on wall-clock timing.
- **Fair benchmarks:** the same algorithm runs with recording off.
- **Multiple views:** one recording feeds the single view, comparison view, and
  metrics panel without running the search again.

The cost is memory. A 101×101 maze can produce tens of thousands of events.
Recording is therefore optional everywhere and is disabled in experiments.

## Rendering

`MazeRenderer` separates static and dynamic work. Walls, weights, start, and
goal are cached in a surface keyed by maze identity, revision, theme, and pixel
size. Search overlays (visited, frontier, current, path, player) are drawn each
frame on top. This keeps a 101×101 maze interactive while replaying events.

`SortingRenderer` computes bar geometry from the current array length and maps
each bar to a small set of states: default, active, pivot, sorted, range. It
never mutates the array; it only reads a `SortFrame`.

The interface uses a custom widget system rather than a GUI toolkit:

- `WidgetHost` dispatches mouse, keyboard, wheel, and hover events.
- Controls (`Button`, `Select`, `Slider`, `Toggle`, `Stepper`, `TextInput`,
  `SegmentedControl`, `DataTable`, `ScrollArea`, `ProgressBar`) share one theme.
- Screens own layout rectangles and rebuild widgets on resize or state change.
- Tooltips and focus rings are drawn by the host, above the screen.

This keeps the visual language consistent and avoids a dependency that would
not match the intended Linear/Raycast-inspired design.

## Application shell

`AlgoMazeApp` owns the window, the four screens, global shortcuts, the help
dialog, and theme switching. Screens implement a small protocol:

```python
class Screen:
    key: str
    title: str
    subtitle: str
    def resize(self, rect): ...
    def build(self): ...
    def handle_event(self, event): ...
    def update(self, dt): ...
    def draw(self, surface): ...
    def shortcuts(self): ...
```

Only one screen receives input at a time. Switching screens calls `on_leave()`,
clears active text input, resizes and builds the target, then calls `on_enter()`.
This prevents a text field on a hidden screen from swallowing keystrokes.

## Benchmark architecture

```mermaid
flowchart LR
    cfg["BenchmarkConfig"] --> runner["run_benchmark"]
    runner --> search["run_search_benchmark"]
    runner --> sort["run_sorting_benchmark"]
    search --> timing["timing run"]
    search --> memory["separate memory run"]
    sort --> timing
    sort --> memory
    timing --> trials["SearchTrial / SortTrial"]
    memory --> trials
    trials --> groups["summaries and success rates"]
    groups --> report["BenchmarkReport"]
    report --> json["JSON"]
    report --> csv["CSV"]
    report --> charts["Matplotlib PNG / SVG"]
```

Trials are grouped by every independent variable: maze size, generator, density,
weighted mode, guarantee flag, algorithm, heuristic, array size, and input
distribution. A group stores count, mean, median, standard deviation, minimum,
maximum, and p95 for each numeric metric.

The GUI runs `run_benchmark` in a worker thread and drains a queue in
`update()`. The render loop never executes an experiment. Cancellation is
checked between trials; partial data is discarded rather than presented as a
complete run.

## Persistence

Mazes are saved as JSON with a schema version:

```json
{
  "schema": 1,
  "width": 31,
  "height": 31,
  "start": [0, 0],
  "goal": [30, 30],
  "weighted": false,
  "generator": "dfs_backtracker",
  "seed": 42,
  "obstacle_density": 0.0,
  "perfect": true,
  "cells": [{"walls": 5, "blocked": false, "weight": 1}]
}
```

Loading validates dimensions, cell count, endpoints, and value ranges. Unknown
or malformed payloads raise `ValueError` instead of producing a corrupt grid.

## Testing strategy

| Level | What is checked |
|---|---|
| Model | Wall symmetry, connectivity, spanning trees, weights, save/load errors |
| Generation | Reproducibility, solvability guarantees, density, event traces |
| Pathfinding | Path validity, optimality, unreachable goals, heuristic behavior |
| Sorting | Correct output for every distribution, counting invariants, replay |
| Statistics | Mean/median/SD/percentile on known samples |
| Benchmark | Trial counts, real positive measurements, export round trips, charts |
| UI | Headless rendering of all screens, navigation, theme, mode switching |

The UI tests use SDL's dummy driver, so they run on CI without a display. They
exercise real Pygame surfaces rather than mock objects.

## Design trade-offs

- **Pygame instead of a web stack.** Pygame gives direct control over every
  pixel and keeps the project to Python. The trade-off is a custom widget layer
  and no accessibility tree.
- **Event recording instead of live stepping.** A live coroutine would avoid
  storing events but would make backward stepping and fair benchmarking much
  harder. Recording was chosen for correctness and comparability.
- **Traced memory instead of RSS.** `tracemalloc` isolates Python allocations
  and is portable, but it excludes C extensions and interpreter overhead. It is
  reported as *peak traced memory*, never as total process memory.
- **Separate timing and memory runs.** `tracemalloc` changes execution speed.
  Combining them would produce timings that no one can reproduce.
- **Small files over clever abstractions.** Each algorithm lives in its own
  module. Registries keep the UI and benchmark independent of concrete names.

## Extension points

To add a pathfinding algorithm:

1. Create `algomaze/algorithms/pathfinding/your_algorithm.py`.
2. Use `SearchRecorder`, `reconstruct_path`, and `compute_path_cost`.
3. Register it in `registry.py` and add a label.
4. Add a test asserting path validity and, where applicable, optimality.

To add a sorting algorithm:

1. Create a module under `algomaze/algorithms/sorting/`.
2. Use `SortTracer` for every comparison and mutation.
3. Register it and add it to `SortReplay` tests.
4. Add a distribution case if the algorithm has a notable weakness.

No screen code needs to change for a new registered algorithm; lists and labels
are generated from the registries.

## Further reading

- [Algorithms](ALGORITHMS.md) for pseudocode and complexity.
- [Benchmark methodology](BENCHMARK_METHODOLOGY.md) for measurement details.
- [Development log](DEVELOPMENT_LOG.md) for the build history and known issues.
