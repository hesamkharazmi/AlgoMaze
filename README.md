<div align="center">

<img src="docs/assets/logo.svg" alt="AlgoMaze" width="248">

**A desktop laboratory for maze generation, pathfinding, sorting, and reproducible benchmarking.**

[![Tests](https://img.shields.io/badge/tests-170%20passing-2f855a)](#testing)
[![Coverage](https://img.shields.io/badge/coverage-80%25-2f855a)](#testing)
[![Python](https://img.shields.io/badge/python-3.11%2B-2563eb)](https://www.python.org/)
[![Pygame](https://img.shields.io/badge/pygame-2.6-2f855a)](https://www.pygame.org/)
[![License](https://img.shields.io/badge/license-MIT-6b7280)](LICENSE)

</div>

<img src="docs/assets/banner.svg" alt="AlgoMaze banner" width="100%">

AlgoMaze is a portfolio-quality desktop application built with Python, Pygame,
and Matplotlib. It generates mazes, traces four pathfinding algorithms event by
event, visualizes five sorting algorithms, runs headless benchmark experiments,
and explains the underlying concepts in an in-app learning center.

The project is deliberately honest about measurement: algorithms never import
Pygame, event recording is disabled during benchmarks, timing and memory are
measured in separate runs, and every published result comes from a real JSON
report produced on the machine described in that report.

## Screenshots

| Maze Explorer — A* trace | Comparison mode |
|---|---|
| ![Maze search](docs/assets/screenshots/maze-search-dark.png) | ![Maze comparison](docs/assets/screenshots/maze-compare-dark.png) |

| Sorting Visualizer | Benchmark Laboratory |
|---|---|
| ![Sorting](docs/assets/screenshots/sorting-quick-dark.png) | ![Benchmark](docs/assets/screenshots/benchmark-search-dark.png) |

| Learning Center | Light theme |
|---|---|
| ![Learning center](docs/assets/screenshots/learning-astar-dark.png) | ![Light theme](docs/assets/screenshots/maze-search-light.png) |

### Animated demos

| Search replay | Bubble sort |
|---|---|
| ![Maze search replay](docs/assets/gifs/maze-search.gif) | ![Bubble sort](docs/assets/gifs/bubble-sort.gif) |

All images are captured from the real application by
`tools/capture_assets.py`. None are mock-ups.

## Why this project exists

Most algorithm visualizers are animations. Most benchmark suites are scripts.
AlgoMaze connects them through a shared event layer:

- the **same implementation** drives the animation, the comparison table, the
  tests, and the benchmark
- a search can be stepped **forward and backward**
- timing excludes tracing overhead because recording is optional
- memory is measured with `tracemalloc` in a **separate run**
- published charts are generated from raw trials, not typed into a document

The result is a tool for learning, teaching, and discussing what measurements
actually mean.

## Features

### Maze Explorer

- Four generators: randomised DFS backtracking, randomised Prim, randomised
  Kruskal, and random obstacle fields
- Size presets 15, 31, 51, and 101, plus custom width and height
- Reproducible seeds, weighted cells, and configurable obstacle density
- Guaranteed-solvable obstacle mode and an unrestricted mode for studying
  unreachable goals
- Manual navigation with arrow keys or WASD, move count, elapsed time, weighted
  cost, and optimal comparison
- BFS, DFS, Dijkstra, and A* with Manhattan, Euclidean, Chebyshev, and Zero
  heuristics
- Play, pause, step forward, step backward, skip, restart, and reset
- Comparison mode running four algorithms on the same maze
- Metrics for runtime, peak traced memory, expanded nodes, discovered nodes,
  maximum frontier, path length, path cost, and success
- Save mazes as versioned JSON

### Sorting Visualizer

- Bubble, Insertion, Selection, Merge, and Quick sort
- Random, sorted, reverse, nearly sorted, and duplicate-heavy inputs
- Comparisons, swaps, writes, elapsed time, and peak traced memory
- Consistent counting rules across every algorithm
- Step forward and backward with checkpointed replay
- Adjustable array size and playback speed

### Benchmark Laboratory

- Quick and comprehensive configurations
- Deterministic seeds and paired instances
- Multiple trials per cell
- Headless execution in a worker thread
- `time.perf_counter_ns()` timing
- `tracemalloc` peak memory in separate runs
- Mean, median, standard deviation, minimum, maximum, p95, and success rate
- CSV, JSON, and grouped summary exports
- Matplotlib PNG and SVG charts
- Hardware and Python metadata in every report
- Cancellation and progress reporting

### Learning Center

- 24 articles in four categories: Pathfinding, Maze Generation, Sorting, and
  Foundations
- Plain-English explanations, worked examples, pseudocode, data structures,
  complexity, trade-offs, use cases, and common mistakes
- Search and category navigation
- Content stored as plain data, reusable by docs tooling

### Interface

- Light and dark themes with centralized design tokens
- Bundled Inter typeface with graceful fallbacks
- Custom widget system built directly on Pygame
- Responsive layout with a restrained, neutral visual language
- Keyboard shortcuts and an in-app help dialog

## Quick start

```bash
git clone https://github.com/hesamkharazmi/AlgoMaze.git
cd AlgoMaze

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

python main.py
```

Or with `make`:

```bash
make install-dev
make run
```

Start in the light theme:

```bash
python main.py --light
```

Requirements: Python 3.11+, Pygame 2.6+, Matplotlib 3.8+. No GPU, no network,
and no external algorithm library.

## Keyboard shortcuts

| Keys | Action |
|---|---|
| `Ctrl+1` … `Ctrl+4` | Switch between the four sections |
| `T` | Toggle light/dark theme |
| `?` or `F1` | Open help |
| `Esc` | Close help |
| `Space` | Play or pause on the maze and sorting screens |
| `N` / `P` | Step forward / backward |
| `R` | Restart the current run |
| `G` | Generate a new sorting array |
| Arrow keys / WASD | Move in manual maze mode |

The in-app help dialog is generated from each screen's `shortcuts()` method.

## Architecture

<img src="docs/assets/architecture.svg" alt="Architecture" width="100%">

```text
core model  →  algorithms  →  optional event recording  →  UI replay
                                    │
                                    └──────────────→  headless benchmark
                                                      → JSON / CSV / charts
```

Algorithms depend only on the core model and the standard library. The UI
depends on the visualization layer and Pygame. The benchmark imports algorithms
directly and never creates a window. See
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for module maps, event flows,
rendering caches, and trade-offs.

## Algorithms

### Pathfinding

| Algorithm | Frontier | Optimal in moves | Optimal in cost | Time |
|---|---|---|---|---|
| BFS | FIFO queue | Yes (unweighted) | No | `O(V + E)` |
| DFS | LIFO stack | No | No | `O(V + E)` |
| Dijkstra | Min-heap by cost | Yes | Yes | `O((V + E) log V)` |
| A* | Min-heap by cost + heuristic | Yes | Yes, with an admissible heuristic | `O((V + E) log V)` worst case |

### Maze generation

| Algorithm | Result | Time |
|---|---|---|
| DFS backtracking | Perfect maze, long corridors | `O(V)` |
| Randomised Prim | Perfect maze, uniform texture | `O(V + E)` |
| Randomised Kruskal | Perfect maze, edge-driven | `O(E α(V))` |
| Random obstacles | Open grid with blocks, optionally guaranteed solvable | `O(V)` to `O(V²)` |

### Sorting

| Algorithm | Best | Average | Worst | Space | Stable |
|---|---|---|---|---|---|
| Bubble | `O(n)` | `O(n²)` | `O(n²)` | `O(1)` | Yes |
| Insertion | `O(n)` | `O(n²)` | `O(n²)` | `O(1)` | Yes |
| Selection | `O(n²)` | `O(n²)` | `O(n²)` | `O(1)` | No |
| Merge | `O(n log n)` | `O(n log n)` | `O(n log n)` | `O(n)` | Yes |
| Quick | `O(n log n)` | `O(n log n)` | `O(n²)` | `O(log n)` | No |

## Metrics that are easy to confuse

| Metric | Definition |
|---|---|
| **Expanded** | Nodes removed from the frontier and processed |
| **Discovered** | Unique nodes ever inserted into the frontier |
| **Max frontier** | Largest number of nodes held at once |
| **Path length** | Number of moves (edges) in the returned path |
| **Path cost** | Sum of entered cell weights, excluding the start |
| **Comparison** | One comparison of two array elements |
| **Swap** | One exchange of two positions, also two writes |
| **Write** | One assignment into the array |
| **Peak traced memory** | Maximum Python allocation recorded by `tracemalloc` |

`path_length` and `path_cost` are equal only on unweighted mazes. BFS minimises
the former; Dijkstra and A* minimise the latter.

## Testing

```bash
make test
# or
.venv/bin/python -m pytest
```

Current result on the development machine:

```text
170 passed in 10.75s
```

Coverage is measured in a separate, slower run:

```bash
.venv/bin/python -m pytest --cov=algomaze --cov-report=term
# 170 passed in 37.10s · TOTAL 80%
```

The suite covers wall symmetry, spanning-tree properties, deterministic
generation, solvability guarantees, path validity and optimality, unreachable
goals, heuristic behavior, sorting correctness on five distributions, counting
invariants, replay in both directions, statistics, export round trips, chart
generation, and headless rendering of all four screens.

UI tests use SDL's dummy video driver, so they run without a display. CI runs
the suite on Python 3.11 and 3.12 and builds the package.

## Benchmarks

```bash
make benchmark                  # quick, suitable for a laptop
make benchmark-comprehensive    # full published experiment
```

Or directly:

```bash
.venv/bin/python experiments/run_benchmark.py \
  --mode comprehensive --trials 3 --seed 2026
```

The comprehensive run executes thousands of search and sorting trials, then
writes raw JSON, per-trial CSV, grouped summary CSV, and charts. Every report
includes the Python version, platform, CPU model, core count, memory, and git
commit.

Published results:

- [Benchmark results](docs/BENCHMARK_RESULTS.md) — measured tables and charts
- [Benchmark methodology](docs/BENCHMARK_METHODOLOGY.md) — design, threats to
  validity, and reproduction steps

The published comprehensive run used 2,016 search trials and 300 sorting
trials on the machine listed in the report. Selected measurements:

| Measurement | Result |
|---|---|
| Search on 51×51 DFS mazes | BFS 4.04 ms · DFS 4.73 ms · A* 11.55 ms · Dijkstra 12.90 ms (median) |
| Weighted 51×51 obstacle maze | BFS 100.7 moves at cost 496.0; Dijkstra 102.0 moves at cost 377.7 |
| Sorting 1,024 random values | Quick 22.22 ms · Merge 30.75 ms · Insertion 509.92 ms · Selection 500.70 ms · Bubble 761.58 ms (median) |
| A* heuristics at 51×51 | Manhattan 1,189 expansions · Euclidean 1,201 · Chebyshev 1,205 · Zero 1,281 |

These are descriptive results from one machine, not universal rankings. Read
the methodology before drawing conclusions from small differences.

<div align="center">
<img src="docs/assets/charts/runtime_vs_size.png" alt="Search runtime versus maze size" width="48%">
<img src="docs/assets/charts/sorting_runtime_vs_size.png" alt="Sorting runtime versus array size" width="48%">
</div>

## Project structure

```text
AlgoMaze/
├── algomaze/
│   ├── app.py                 application shell and routing
│   ├── core/                  maze model, events, metrics
│   ├── algorithms/            generation, pathfinding, sorting
│   ├── visualization/         replay, maze renderer, bar renderer
│   ├── ui/                    theme, widgets, four screens
│   ├── benchmarking/          runner, statistics, exports, charts
│   └── learning/              structured article content
├── tests/                     170 pytest cases
├── experiments/               command-line benchmark runner
├── tools/                     asset capture and results publishing
├── docs/                      guides, diagrams, screenshots, charts
├── results/                   published benchmark report and grouped tables
├── assets/fonts/              bundled Inter font files
├── main.py                    launcher
├── Makefile
└── pyproject.toml
```

## Documentation

| Document | Contents |
|---|---|
| [Getting started](docs/GETTING_STARTED.md) | Installation, tour, shortcuts, troubleshooting |
| [Architecture](docs/ARCHITECTURE.md) | Layers, events, replay, rendering, trade-offs |
| [Algorithms](docs/ALGORITHMS.md) | Pseudocode, complexity, implementation notes |
| [Benchmark methodology](docs/BENCHMARK_METHODOLOGY.md) | Experimental design and validity |
| [Benchmark results](docs/BENCHMARK_RESULTS.md) | Measured tables and charts |
| [Learning guide](docs/LEARNING_GUIDE.md) | How to use the learning center |
| [Learning roadmap](docs/LEARNING_ROADMAP.md) | Eight-week study plan |
| [Python fundamentals](docs/PYTHON_FUNDAMENTALS.md) | Language patterns used in the code |
| [Data structures](docs/DATA_STRUCTURES.md) | Lists, sets, deques, heaps, union-find |
| [Graph theory](docs/GRAPH_THEORY.md) | Trees, connectivity, shortest paths |
| [Pathfinding](docs/PATHFINDING.md) | Search algorithms and heuristics |
| [Sorting](docs/SORTING.md) | Five sorts, stability, adaptivity |
| [Time complexity](docs/TIME_COMPLEXITY.md) | Big-O, Θ, Ω, and empirical growth |
| [Research report](docs/RESEARCH_REPORT.md) | Questions, method, results, limitations |
| [Development log](docs/DEVELOPMENT_LOG.md) | Build history, bugs, known issues |
| [Changelog](CHANGELOG.md) | Release notes |
| [Contributing](CONTRIBUTING.md) | Setup, guidelines, extension checklists |

## Design principles

- **Restrained visual language.** Neutral surfaces, subtle borders, Inter
  typography, no gradients, glassmorphism, neon, heavy shadows, or emoji.
- **The visualization dominates.** Controls sit at the edges; the maze, bars, or
  chart is the main surface.
- **One source of truth per metric.** Counters live in the recorder and tracer,
  and the docs repeat the same definitions.
- **No fabricated evidence.** Screenshots come from the app, charts come from
  reports, and benchmark numbers are generated.
- **Small, focused modules.** Algorithms, rendering, benchmarking, and learning
  content have separate homes.
- **Tests exercise real surfaces.** UI tests render actual Pygame frames rather
  than mocking the drawing layer.

## Limitations and non-goals

- Desktop only; there is no web or mobile build.
- The UI can save mazes but does not yet load them; the model supports loading.
- Memory is peak traced Python memory, not resident set size.
- Benchmarks are descriptive, not inferential; no confidence intervals or
  significance tests.
- Weighted mazes use uniform random weights from 1 to 9.
- Movement is four-directional.
- A* is not automatically faster than Dijkstra on every instance; open grids can
  force it to expand almost everything.
- Quick sort uses a last-element pivot and deliberately exposes its worst case.

These are stated as limitations, not hidden. The methodology document explains
how they affect the conclusions.

## Roadmap

- Load and edit saved mazes in the interface
- Bidirectional BFS and jump point search
- Confidence intervals and process-isolated trials
- Eight-direction movement with octile distance
- Property-based tests for path invariants
- Renderer profiling at larger maze sizes

## Contributing

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first. The
short version:

1. Algorithms must not import Pygame.
2. Every comparison and mutation goes through the shared tracer.
3. New behavior needs tests.
4. Do not invent benchmark numbers, screenshots, coverage, or citations.
5. Keep the visual language consistent with the theme tokens.

Bug reports and feature requests use the templates in `.github/ISSUE_TEMPLATE/`.

## License

MIT. See [LICENSE](LICENSE).

The bundled Inter font files are licensed under the SIL Open Font License; see
`assets/fonts/OFL.txt`. The code of conduct is adapted from Contributor
Covenant 2.1.

## Acknowledgments

- The Python, Pygame, Matplotlib, and pytest communities for excellent
  documentation and tooling.
- The Inter typeface project by Rasmus Andersson.
- Cormen, Leiserson, Rivest, and Stein; Sedgewick and Wayne; and the wider
  algorithms teaching community for the ideas this project visualizes.

---

Built as a portfolio project about algorithms, measurement, and interface
craft. If you find an error, please open an issue with a reproduction.
