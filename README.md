<div align="center">

<img src="docs/assets/logo.svg" alt="AlgoMaze" width="232">

**Maze generation, pathfinding, sorting, and benchmarking in one desktop application.**

[![CI](https://github.com/hesamkharazmi/AlgoMaze/actions/workflows/tests.yml/badge.svg)](https://github.com/hesamkharazmi/AlgoMaze/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-2f855a)](LICENSE)

</div>

## Overview

AlgoMaze is a desktop application for exploring maze generation, graph search,
and sorting. Each algorithm is an ordinary Python function. With event recording
enabled, the function emits a sequence of steps that the Pygame interface can
replay forwards or backwards. With recording disabled, the same function runs
headlessly in the benchmark harness.

That shared implementation is the main design constraint. The algorithms depend
only on the grid model and the standard library; they do not import Pygame. The
interface, the comparison table, the tests, and the published measurements all
use the same code.

The application has four sections: a Maze Explorer, a Sorting Visualizer, a
Benchmark Laboratory, and a Learning Center with 24 short articles.

Project documentation: [Getting started](docs/GETTING_STARTED.md) ·
[Architecture](docs/ARCHITECTURE.md) · [Algorithms](docs/ALGORITHMS.md) ·
[Benchmark methodology](docs/BENCHMARK_METHODOLOGY.md) ·
[Benchmark results](docs/BENCHMARK_RESULTS.md).

## Screenshots and demos

| Maze Explorer: A* replay | Comparison mode |
|---|---|
| ![Maze search](docs/assets/screenshots/maze-search-dark.png) | ![Maze comparison](docs/assets/screenshots/maze-compare-dark.png) |

| Sorting Visualizer | Benchmark Laboratory |
|---|---|
| ![Sorting](docs/assets/screenshots/sorting-quick-dark.png) | ![Benchmark](docs/assets/screenshots/benchmark-search-dark.png) |

| Learning Center | Light theme |
|---|---|
| ![Learning center](docs/assets/screenshots/learning-astar-dark.png) | ![Light theme](docs/assets/screenshots/maze-search-light.png) |

| Search replay | Bubble sort |
|---|---|
| ![Maze search replay](docs/assets/gifs/maze-search.gif) | ![Bubble sort](docs/assets/gifs/bubble-sort.gif) |

The screenshots and GIFs are captured from the running application by
`tools/capture_assets.py`.

## Motivation and goals

Visualizers and benchmarks are usually separate programs. A visualizer animates
a run but rarely reports stable measurements; a benchmark reports timings but
hides the steps behind them. Maintaining two implementations makes it easy for
the animation and the measured code to drift apart.

AlgoMaze connects them through the event layer. The goals are:

- keep the algorithms independent of the interface
- make every step of a run inspectable, including backward stepping
- measure the same code that is visualized, with recording disabled
- separate timing from memory measurement so neither distorts the other
- publish raw trials, environment details, and analysis instead of only
  headline numbers
- explain the concepts behind the algorithms in the application

The project does not introduce new algorithms. The interesting part is the
connection between implementation, visualization, and measurement, and the
constraints that keep the three from drifting apart.

## Features

**Maze Explorer.** Four generators (DFS backtracking, Prim, Kruskal, random
obstacles), size presets from 15 to 101 plus custom sizes, reproducible seeds,
weighted cells, and guaranteed or unrestricted obstacles. BFS, DFS, Dijkstra,
and A* with four heuristics. Playback steps forwards and backwards; comparison
mode runs all four searches on one maze; manual mode compares a player's route
with an optimal search. Metrics cover runtime, peak traced memory, expansions,
frontier size, path length, cost, and success. Mazes save as versioned JSON.

**Sorting Visualizer.** Five sorts on five distributions, with shared
comparison, swap, and write counters, elapsed time, peak traced memory, and
backward stepping through checkpointed replay.

**Benchmark Laboratory.** Quick and comprehensive configurations, paired
instances, deterministic seeds, multiple trials, and headless worker-thread
execution. Timing and `tracemalloc` memory run separately. Exports include
JSON, CSV summaries, and PNG/SVG charts. Reports record the hardware, Python
version, and git commit.

**Learning Center.** 24 plain-data articles across Pathfinding, Maze Generation,
Sorting, and Foundations, with search and category navigation. Each article
covers the idea, a worked example, pseudocode, data structures, complexity, and
common mistakes.

**Interface.** Dark and light themes, bundled Inter with fallbacks, a custom
Pygame widget layer, keyboard shortcuts, and an in-app help dialog.

## Installation and usage

Requirements: Python 3.11+, a desktop session, Pygame 2.6+, and Matplotlib 3.8+.
No GPU and no network connection are needed after installation.

```bash
git clone https://github.com/hesamkharazmi/AlgoMaze.git
cd AlgoMaze

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

python main.py
```

With `make`:

```bash
make install-dev
make run
```

Start in the light theme with `python main.py --light`. The other common
workflows are `make test`, `make coverage`, `make benchmark`, and
`make benchmark-comprehensive`.

The first launch opens the Maze Explorer. `Ctrl+1` to `Ctrl+4` switch sections,
`Space` plays or pauses, `N` and `P` step forward and backward, `R` restarts,
`T` changes the theme, and `?` opens the shortcut dialog. The full tour,
troubleshooting notes, and exact key bindings are in
[Getting started](docs/GETTING_STARTED.md).

## Architecture

<img src="docs/assets/architecture.svg" alt="Architecture" width="100%">

| Layer | Responsibility |
|---|---|
| `algomaze.core` | Grid model, cells, events, result containers |
| `algomaze.algorithms` | Generation, pathfinding, sorting |
| `algomaze.visualization` | Event replay, maze and bar renderers |
| `algomaze.ui` | Theme, widgets, four screens |
| `algomaze.benchmarking` | Experiments, statistics, exports, charts |
| `algomaze.learning` | Structured article content |

The dependency rule is simple: algorithms never import Pygame. They emit
immutable events through shared recorders when recording is enabled. The
recorders also own the counters, so `expanded`, `comparisons`, and `swaps` mean
the same thing in the interface, the tests, and the benchmark. The UI builds a
replay index over the event list; the benchmark calls the same functions with
`record_events=False` and never creates a window.

Timing and memory are measured in separate runs. `tracemalloc` changes execution
speed, so mixing it into the timed run would produce numbers that cannot be
reproduced. The event layer and the rendering caches are described in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Algorithms and implementation

### Pathfinding

| Algorithm | Frontier | Optimal in moves | Optimal in cost | Time |
|---|---|---|---|---|
| BFS | FIFO queue | Yes | No (ignores weights) | `O(V + E)` |
| DFS | LIFO stack | No | No | `O(V + E)` |
| Dijkstra | Min-heap by cost | Not in general | Yes | `O((V + E) log V)` |
| A* | Min-heap by cost + heuristic | Not in general | Yes, with a consistent heuristic | `O((V + E) log V)` worst case |

Movement is four-directional. Entering a cell costs its weight; the start cell
is free. `path_length` counts moves and `path_cost` sums entered weights, so the
two metrics agree only on unweighted mazes. BFS minimises moves. Dijkstra and A*
minimise cost, and either can return a path with more moves if it is cheaper.

The four heuristics are Manhattan, Euclidean, Chebyshev, and Zero. With weights
of at least 1, all of them are admissible and consistent on this grid, so A*
returns an optimal path. A* is not automatically faster than Dijkstra or BFS:
the heap and heuristic calls add overhead, and an open grid can force it to
expand most cells.

### Maze generation

| Algorithm | Result | Time |
|---|---|---|
| DFS backtracking | Perfect maze with long corridors | `O(V)` |
| Randomised Prim | Perfect maze with many short branches | `O(V + E)` with a list frontier; `O(V)` on a grid |
| Randomised Kruskal | Perfect maze, edge-driven | `O(E α(V))` |
| Random obstacles | Open grid with cycles; optionally guaranteed solvable | `O(V)` per candidate; `O(V²)` worst case with the guarantee |

Perfect generators produce spanning trees: every passable cell is connected and
there is exactly one route between any two cells. Random obstacle fields are a
different model. In guaranteed mode, a candidate obstacle is reverted if it
would disconnect the goal; the achieved density can therefore be slightly lower
than requested. In unrestricted mode, the goal may become unreachable.

### Sorting

| Algorithm | Best | Average | Worst | Space | Stable |
|---|---|---|---|---|---|
| Bubble | `O(n)` | `O(n²)` | `O(n²)` | `O(1)` | Yes |
| Insertion | `O(n)` | `O(n²)` | `O(n²)` | `O(1)` | Yes |
| Selection | `O(n²)` | `O(n²)` | `O(n²)` | `O(1)` | No |
| Merge | `O(n log n)` | `O(n log n)` | `O(n log n)` | `O(n)` | Yes |
| Quick | `O(n log n)` | `O(n log n)` | `O(n²)` | `O(log n)` | No |

Every comparison and mutation goes through `SortTracer`, which gives the
counters one definition across all five algorithms. A swap counts as one
exchange and two writes. Merge and insertion move data with writes rather than
swaps, so their swap count is zero; comparisons and writes are the useful
numbers there.

Quick sort uses the last element as the pivot. With a strictly sorted array of
distinct keys it reaches its `O(n²)` worst case. The benchmark's arrays are drawn
from values 1 to 100, so its larger sorted inputs contain duplicates and land
below that bound; the measured difference is discussed under Experiments. The
implementation recurses into the smaller partition first and loops on the larger
one, keeping stack depth at `O(log n)` even when the running time is quadratic.

The full pseudocode, counting rules, and implementation notes are in
[docs/ALGORITHMS.md](docs/ALGORITHMS.md).

## Experimental method and results

The benchmark uses a paired design. Within a trial, every algorithm solves the
same maze or sorts the same array. Seeds are derived from a base seed, size,
trial index, and generator index. Event recording is disabled, timing uses
`time.perf_counter_ns()`, and memory uses `tracemalloc` in a separate run.

The published run used 3 trials per cell and seed 2026: 2,016 search trials and
300 sorting trials, taking 31.8 minutes on an Intel Core i7-10750H (12 logical
cores, 15.4 GiB) with CPython 3.12.3 on Linux. The report records the full
environment and the git commit.

| Measurement | Result |
|---|---|
| Search on 51×51 DFS mazes | BFS 4.04 ms · DFS 4.73 ms · A* 11.55 ms · Dijkstra 12.90 ms (median) |
| Weighted 51×51 obstacle maze | BFS 100.7 moves at cost 496.0; Dijkstra 102.0 moves at cost 377.7 (means) |
| Sorting 1,024 random values | Quick 22.22 ms · Merge 30.75 ms · Selection 500.70 ms · Insertion 509.92 ms · Bubble 761.58 ms (median) |
| A* heuristics at 51×51 | Mean expansions: Manhattan 1,189 · Euclidean 1,201 · Chebyshev 1,205 · Zero 1,281 |

A few results are worth explaining rather than just listing:

- **BFS was fastest on these unweighted mazes.** At 51×51 it took 4.04 ms,
  while A* took 11.55 ms even though it expanded fewer nodes (1,189 versus
  1,281). The heap and heuristic calls cost more than the saved expansions. At
  101×101 the gap widened: BFS 18.25 ms, A* 182.36 ms, Dijkstra 207.09 ms.
  Neither heap-based search beat BFS on these unweighted mazes.
- **Moves and cost diverged on weighted mazes.** BFS found a 100.7-move route at
  cost 496.0; Dijkstra found a 102.0-move route at cost 377.7. The extra moves
  bought a 24% lower weighted cost, which is the distinction the two metrics
  are meant to show.
- **Sorting growth followed the expected shapes.** From n = 64 to n = 1,024,
  quick and merge grew by roughly 30–43×, while the quadratic sorts grew by
  roughly 240–290×. Quick was fastest on random arrays at n = 1,024 (22.22 ms),
  with merge close behind (30.75 ms).
- **Distribution changed the ranking, but the worst case did not appear.** On
  sorted arrays at n = 512, bubble took 0.85 ms and insertion 1.85 ms, while
  quick sort took 28.76 ms. The sorted input still contains duplicates, so quick
  sort used 26,429 comparisons on average rather than the 130,816 a strictly
  increasing distinct array would require. On reverse input, quick took
  56.99 ms. Selection sort stayed near 110–127 ms regardless of order because
  its comparison count does not depend on the input.
- **The geometric heuristics were close.** Manhattan expanded the fewest nodes
  at both 51×51 (1,189) and 101×101 (3,857), but the zero heuristic expanded
  only about 6–8% more. In these runs, the choice of geometric heuristic
  mattered less than the heap overhead.

These are descriptive results from one machine. Small differences are not
stable, and the benchmark does not report confidence intervals. The tables,
charts, and raw trials are in
[docs/BENCHMARK_RESULTS.md](docs/BENCHMARK_RESULTS.md); the design and its
limitations are in
[docs/BENCHMARK_METHODOLOGY.md](docs/BENCHMARK_METHODOLOGY.md).

<div align="center">
<img src="docs/assets/charts/runtime_vs_size.png" alt="Search runtime versus maze size" width="48%">
<img src="docs/assets/charts/sorting_runtime_vs_size.png" alt="Sorting runtime versus array size" width="48%">
</div>

## Testing

```bash
make test
# or
.venv/bin/python -m pytest
```

The suite currently reports `170 passed` in about 10–15 seconds on the
development machine. Coverage is measured in a separate, slower run:

```bash
.venv/bin/python -m pytest --cov=algomaze --cov-report=term
# 170 passed in 39.86s · TOTAL 80%
```

The tests cover wall symmetry, spanning-tree properties, deterministic
generation, solvability guarantees, path validity and optimality, unreachable
goals, heuristic behavior, sorting correctness on five distributions, counting
invariants, replay in both directions, statistics, export round trips, chart
generation, and headless rendering of all four screens.

UI tests use SDL's dummy video driver, so they run without a display. CI runs the
suite on Python 3.11 and 3.12 and builds the package.

## Limitations and future work

Known limitations:

- The UI saves mazes but does not load them; `Maze.load()` and the JSON schema
  are implemented and tested.
- Memory is peak traced Python memory, not resident set size.
- The benchmark is descriptive: one machine, three trials per cell, no
  confidence intervals or significance tests.
- Movement is four-directional, and weighted mazes use uniform random weights
  from 1 to 9.
- A* is not guaranteed to expand fewer nodes than Dijkstra on every instance,
  and it is not guaranteed to be faster than BFS on unweighted mazes.
- Quick sort uses the last element as the pivot, so strictly sorted distinct
  input triggers its quadratic worst case. The benchmark's sorted distribution
  contains duplicates and does not reach that bound.
- Event replay stores the full trace. Very large mazes trade memory for cheap
  backward stepping.

Possible next steps:

- Load and edit saved mazes in the interface
- Bidirectional BFS and jump point search
- Confidence intervals and process-isolated trials
- Eight-direction movement with octile distance
- Property-based tests for path invariants
- Renderer profiling at larger maze sizes

## License

MIT. See [LICENSE](LICENSE).

The bundled Inter font files are licensed under the SIL Open Font License; see
`assets/fonts/OFL.txt`. The code of conduct is adapted from Contributor
Covenant 2.1.
