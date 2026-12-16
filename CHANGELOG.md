# Changelog

All notable changes to AlgoMaze are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-12-16

### Added

- Desktop application shell with four sections: Maze Explorer, Sorting
  Visualizer, Benchmark Laboratory, and Learning Center.
- Maze generation with randomised DFS backtracking, randomised Prim, randomised
  Kruskal, and random obstacle fields.
- Configurable width, height, size presets, seed, obstacle density, weighted
  mode, and guaranteed-solvable or unrestricted obstacles.
- Manual navigation with arrow keys and WASD, move count, elapsed time, weighted
  cost, completion state, and optimal comparison.
- Pathfinding with BFS, DFS, Dijkstra, and A*, including Manhattan, Euclidean,
  Chebyshev, and Zero heuristics.
- Event-based search replay with play, pause, step forward, step backward, skip,
  restart, and reset.
- Comparison mode running four algorithms on an identical maze with runtime,
  peak traced memory, expanded nodes, discovered nodes, maximum frontier, path
  length, path cost, and success.
- Sorting visualizations for Bubble, Insertion, Selection, Merge, and Quick
  sort, with random, sorted, reverse, nearly sorted, and duplicate-heavy inputs.
- Sorting metrics for comparisons, swaps, writes, elapsed time, and peak traced
  memory, with backward stepping and checkpointed replay.
- Benchmark Laboratory with quick and comprehensive configurations, multiple
  trials, deterministic seeds, paired instances, progress reporting, worker
  thread execution, and cancellation.
- Timing with `time.perf_counter_ns()` and memory with `tracemalloc` in separate
  runs.
- Summary statistics: count, mean, median, standard deviation, minimum, maximum,
  and p95, plus success rates.
- JSON, per-trial CSV, and grouped summary CSV export.
- Matplotlib PNG and SVG charts for runtime, expansions, memory, density,
  success, path length, path cost, sorting, theoretical growth, and A*
  heuristics.
- Learning Center with 24 articles across Pathfinding, Maze Generation, Sorting,
  and Foundations, with search and category navigation.
- Light and dark themes with centralized design tokens and bundled Inter fonts.
- Custom widget system: buttons, icon buttons, checkboxes, segmented controls,
  selects, sliders, toggles, steppers, text inputs, data tables, scroll areas,
  and progress bars.
- Maze save and load with a versioned JSON schema.
- Headless test suite covering model, generation, pathfinding, sorting, replay,
  statistics, exports, charts, and all four screens.
- Documentation: architecture, algorithms, benchmark methodology, learning
  guide, development log, Python fundamentals, data structures, graph theory,
  pathfinding, sorting, time complexity, learning roadmap, and research report.
- Real screenshots, GIFs, SVG logo/banner/architecture diagram, and measured
  benchmark charts.
- Packaging metadata, requirements files, Makefile, CI workflow, issue
  templates, pull request template, MIT license, and contribution guide.

### Known limitations

- The UI does not yet load saved mazes; the model and file format support it.
- Memory is peak traced Python memory, not resident set size.
- Benchmarks are descriptive and run on a single machine per report.
- No confidence intervals or significance tests are reported.
- Desktop only; no web or mobile build.

[1.0.0]: https://github.com/hesamkharazmi/AlgoMaze/releases/tag/v1.0.0
