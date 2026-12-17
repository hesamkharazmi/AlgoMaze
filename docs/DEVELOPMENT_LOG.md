# Development log

A factual record of how AlgoMaze was built, what broke, and what remains. Dates
refer to the local development session in December 2026.

## 2026-12-16 — Environment and scaffold

- Inspected the host: Python 3.12.3, Linux, no existing project.
- Created `/home/lenovo/Desktop/AlgoMaze` and a `.venv`.
- Installed pygame 2.6.1, matplotlib 3.11.2, pytest 9.2.0, pytest-cov 7.1.0,
  Pillow, and NumPy.
- Bundled Inter Regular, Medium, SemiBold, and Bold with the OFL license under
  `assets/fonts/`.
- Created the package layout: `core`, `algorithms`, `visualization`, `ui`,
  `benchmarking`, `learning`, `utils`, plus `tests`, `experiments`, `tools`,
  `docs`, `results`, and `saved_mazes`.

## Core model

- Implemented `Cell` with four wall bits, direction deltas, blocked state, and
  weight.
- Implemented `Maze` with carving, wall restoration, blocking, connectivity,
  solvability, perfect-maze detection, weighted assignment, cloning, and JSON
  save/load with schema validation.
- Defined result containers in `core/metrics.py` with explicit documentation for
  every metric. This became the single source of truth for the UI, benchmark,
  tests, and docs.
- Defined immutable event records in `core/events.py`.

### Decisions

- Entering a cell costs its weight; the start is free.
- Perfect mazes are spanning trees; random obstacle mazes are open grids with
  blocked cells.
- Events are optional. Algorithms always work without them.

## Generators

- DFS backtracker with an explicit stack.
- Randomised Prim with a frontier list (degree is at most four).
- Randomised Kruskal with union-find, path compression, and union by rank.
- Random obstacles with an optional reachability check after every placement.
- Registry and labels.

### Verification

An ad-hoc smoke script generated every size and confirmed connectivity and
solvability. A weighted obstacle maze produced a case where BFS found 42 moves
at cost 215 while Dijkstra found 44 moves at cost 196 — the exact distinction the
project is meant to teach.

## Pathfinding

- BFS with `deque`, discovery-time visited marking, parent reconstruction.
- DFS with a stack.
- Dijkstra with `heapq` and lazy deletion.
- A* with Manhattan, Euclidean, Chebyshev, and Zero heuristics.
- Shared recorder for expanded, discovered, max frontier, and events.
- Explicit unreachable handling: `found=False`, empty path, `path_cost=None`,
  `NO_PATH` then `DONE` events.

### Verification

All algorithms found valid paths on generated mazes. Dijkstra and A* agreed on
weighted cost. A* with Manhattan expanded fewer nodes than Zero on perfect
mazes. On open grids both expanded the whole grid, which led to a documentation
correction: A* is not universally faster.

## Sorting

- Bubble with early exit.
- Insertion with shifting writes.
- Selection with one swap per pass.
- Top-down merge sort with an auxiliary buffer.
- Quick sort with Lomuto partition, last-element pivot, and smaller-side-first
  recursion.

### Counting definitions

- comparison: one element comparison
- swap: one exchange, also two writes
- write: one assignment

The tracer enforces these definitions for every algorithm.

### Verification

Every algorithm matched Python's `sorted()` on random, sorted, reverse, nearly
sorted, and duplicate-heavy inputs. Counting invariants were checked:
selection uses `n(n-1)/2` comparisons, bubble uses `n-1` on sorted input,
quicksort uses `n(n-1)/2` on sorted input, and merge sort reports zero swaps.

## Visualization and replay

- `SearchTraceView` indexes discovery, visit, and path events for random access.
- `SortReplay` stores checkpoints every 250 events and supports `frame_at(-1)`
  for the untouched initial array.
- Generation events can rebuild a maze from a closed base or an open base.
- `MazeRenderer` caches static walls by maze identity, revision, theme, and size.
- `SortingRenderer` draws bars with active, pivot, sorted, and range states.

## Interface

- Centralised theme tokens in `ui/theme.py` (dark and light palettes, spacing,
  radii, typography, dimensions, Inter loading with fallbacks).
- Custom widget system: host, button, icon button, checkbox, segmented control,
  select, slider, toggle, stepper, text input, data table, scroll area, progress
  bar.
- App shell with sidebar, header, theme toggle, help dialog, toast, and routing.
- Maze Explorer: configuration, generation, manual navigation, search replay,
  comparison mode, metrics, save.
- Sorting Visualizer: configuration, bars, playback, counters, step backward.
- Benchmark Laboratory: configuration, worker thread, progress, table, chart
  preview, export.
- Learning Center: searchable library, categories, article renderer, tables,
  code blocks, callouts, scrolling.

### Bugs found and fixed during headless rendering

1. `Slider` calls passed the value twice in the maze and sorting screens. The
   constructor signature is `(rect, label, minimum, maximum, value, callback)`;
   the screens passed `(rect, label, value, minimum, maximum, value, callback)`.
   Fixed both call sites.
2. The moon icon drew a black circle cutout, which looked wrong on light theme.
   Replaced it with a polygon crescent that stays transparent.
3. The sidebar theme button did not update its hover state. Added it to the
   app's `update` method.
4. A `label` variable shadowed the local `label()` helper in the maze config.
   Renamed the loop variable.
5. The benchmark chart card could have a negative height on short windows.
   Clamped it to a minimum of 140 pixels.
6. The benchmark screen imported labels it no longer used and displayed
   abbreviated heuristic names. Replaced them with explicit display names.
7. The benchmark runner's progress callback restarted from zero for sorting.
   Scaled search to 55% and sorting to the remaining 45%.
8. Chart titles were clipped because Matplotlib's default padding was too
   small. Added `pad=18`.
9. Chart filters assumed `guaranteed is True` for perfect generators, but those
   groups store `None`. Adjusted the filter.
10. Maze screens hard-coded a relative save directory. Made it project-relative.
11. The unrestricted obstacle toggle was missing. Added it and made custom
    endpoints trigger a local path-clearing repair when the guarantee is on.

### Test-driven corrections

Writing the tests exposed incorrect expectations, not just bugs:

- A 4×3 open grid has 17 passages, not the 11 edges of a spanning tree.
- `maze_from_seed` creates an open grid, so a 5×4 maze has 31 passages.
- `iter_adjacent_edges` yields `((0,2),(1,2))`, not the reverse ordering.
- Unreachable searches end with `DONE`; `NO_PATH` is the penultimate event.
- On an open 31×31 grid, Manhattan A* expands all 961 cells. The pruning test
  was moved to a Prim maze, where the heuristic has something to discriminate.
- `Theme` has no `mode` attribute; the theme test compares palette backgrounds.
- The manual player state is `screen.player`, not `manual_position`.

These corrections improved both the tests and the documentation.

## Tests

- Added a session fixture that sets `SDL_VIDEODRIVER=dummy` and initialises
  Pygame.
- Wrote model, generation, pathfinding, sorting, trace, benchmarking, utility,
  and UI tests.
- Final result: **170 passed in 10.75s** (development machine), with **80%**
  statement coverage (`170 passed in 37.10s` under `--cov=algomaze`).
- UI tests render all four screens and exercise mode switching, navigation,
  theme toggling, manual movement, sorting playback, and learning search.

## Benchmarks

- First smoke run used one size, one trial, one heuristic, and small arrays to
  validate the pipeline. It produced JSON, per-trial CSV, summary CSV, and ten
  charts.
- A second run validated chart generation from a saved report.
- The first comprehensive attempt was launched in the background with a
  120-second command timeout and was terminated at 36%. No partial output was
  written because the script saves at the end. Relaunched with a longer timeout.
- The final comprehensive run completed in 31.8 minutes: 2,016 search trials
  and 300 sorting trials across four maze sizes and four generators.
- Publication exposed two chart problems: the path-cost chart averaged over
  every obstacle density, and the path-length chart picked whichever generator
  sorted first. Both now filter to one density/generator explicitly, and the
  chart titles state the selection.
- `tools/publish_results.py` now redraws every chart from the stored JSON before
  copying it, so a chart-code fix cannot silently leave stale images in the
  documentation.
- The final comprehensive run and its results are recorded in
  [Benchmark results](BENCHMARK_RESULTS.md).

## Documentation and assets

- Created SVG logo, banner, and architecture diagram.
- Created Mermaid diagrams for architecture and event flow.
- Wrote README, architecture, algorithms, methodology, learning guide, research
  report, and the educational guides.
- Wrote `tools/capture_assets.py` to render real screenshots and GIFs headlessly
  and to populate the benchmark screen from a real report.
- Added packaging metadata, requirements files, Makefile, license, gitignore,
  changelog, CI workflow, and contribution templates.

## Known issues and limitations

- The UI does not yet load saved mazes; the model and file format support it.
- The comparison mode runs algorithms sequentially, not in parallel. Parallel
  runs would add scheduling noise to the measurements.
- `tracemalloc` reports Python allocations only. It is not a process memory
  measurement.
- Matplotlib may substitute bold for semibold if the system font manager does
  not expose the bundled face. Charts remain correct.
- The benchmark is a descriptive study, not an inferential one. No confidence
  intervals or significance tests are reported.
- Quick mode uses two trials; comprehensive mode uses three. More trials would
  reduce noise at the cost of runtime.
- The application is desktop-only. There is no web build or mobile layout.
- The help dialog documents shortcuts, but there is no full in-app manual; the
  documentation lives in `docs/`.

## Next steps

- Add maze loading and an editor for start, goal, and walls.
- Add bidirectional BFS and jump point search.
- Add confidence intervals and process-isolated trials.
- Add an eight-direction mode with octile distance.
- Add property-based tests for path invariants.
- Profile and optimize the renderer for very large mazes.
- Publish a second benchmark run on different hardware for comparison.
