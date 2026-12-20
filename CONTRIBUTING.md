# Contributing to AlgoMaze

Thanks for considering a contribution. Changes should preserve the separation
between algorithms and the interface, use the shared counters, and include
tests.

## Development setup

```bash
git clone https://github.com/hesamkharazmi/AlgoMaze.git
cd AlgoMaze
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest
python main.py
```

On Windows, activate with `.venv\Scripts\activate`.

## Ground rules

1. **Algorithms stay Pygame-free.** They may import `algomaze.core` and the
   standard library. Rendering belongs in `algomaze.visualization` or
   `algomaze.ui`.
2. **One definition of a metric.** Comparisons, swaps, writes, expanded nodes,
   and discovered nodes are defined in `core/metrics.py` and counted by the
   shared recorder/tracer. Do not add a second counting scheme.
3. **Tests come with behavior.** A bug fix needs a regression test. A new
   algorithm needs correctness and edge-case tests.
4. **Report only measurements you actually ran.** Do not add benchmark numbers,
   screenshots, coverage percentages, star counts, or citations that were not
   produced or verified.
5. **Keep files focused.** Prefer a new module over growing a screen past its
   responsibility.
6. **Respect the design language.** Use theme tokens. No gradients,
   glassmorphism, neon colors, heavy shadows, or emoji in the interface.

## Adding a pathfinding algorithm

1. Create `algomaze/algorithms/pathfinding/your_algorithm.py`.
2. Accept `(maze, start=None, goal=None, *, record_events=True)`.
3. Use `SearchRecorder` for discover/update/visit events and counters.
4. Use `reconstruct_path`, `compute_path_cost`, and `empty_result`.
5. Handle invalid, blocked, unreachable, and start-equals-goal cases.
6. Register it in `registry.py` and add a label.
7. Add tests for:
   - a valid path (consecutive cells are adjacent and open)
   - optimality, if the algorithm claims it
   - an unreachable goal
   - a blocked endpoint
   - `record_events=False`
8. Update `docs/ALGORITHMS.md` and the Learning Center if appropriate.

## Adding a sorting algorithm

1. Create `algomaze/algorithms/sorting/your_algorithm.py`.
2. Use `SortTracer` for every comparison, swap, and write.
3. Return a `SortResult` through `timed_sort`.
4. Register it in `registry.py` and add a label.
5. Add tests for all five distributions, empty and single-element arrays,
   duplicates, and replay consistency.
6. Document stability, in-place behavior, and worst case.

## Adding a generator

1. Create a module under `algomaze/algorithms/generation/`.
2. Build on `new_closed_maze`, `finish_weights`, and the event helpers.
3. Guarantee valid dimensions and deterministic output for a given seed.
4. Record carve or block events when `record_events=True`.
5. Register it and add tests for connectivity, perfectness (if applicable),
   reproducibility, and weights.

## Benchmark contributions

- Use `time.perf_counter_ns()` for timing.
- Measure memory in a separate run with `tracemalloc`.
- Disable event recording during measurement.
- Use the paired design: identical mazes/arrays within a trial.
- Keep raw trials, not just summaries.
- Record the command, seed, commit, and environment with published results.
- State the limitations. A single run is not enough to establish a general
  ranking.

## Documentation style

- Prefer short paragraphs and concrete examples.
- Define a term before using it.
- Distinguish `path_length` from `path_cost`.
- Distinguish wall time from CPU time, and traced memory from RSS.
- Use tables for comparisons and Mermaid for flows when it aids understanding.
- Do not claim performance improvements without measurements.

## Tests and linting

```bash
python -m pytest
python -m pytest --cov=algomaze --cov-report=term-missing
python -m compileall -q algomaze main.py experiments tools
```

The CI workflow runs the tests on Python 3.11 and 3.12 with SDL's dummy driver.
It also builds the package.

## Commit messages

Use the imperative mood and a short scope:

```text
core: validate maze dimensions on load
pathfinding: add bidirectional BFS
sorting: fix merge sort stability test
docs: record comprehensive benchmark method
ui: clamp chart card height
```

Explain *why* in the body when the change is not obvious.

## Pull requests

- Keep the change focused.
- Fill in the pull request template.
- Include before/after screenshots for visual changes.
- Mention any trade-off or known limitation.
- Do not include generated caches, virtual environments, or partial experiment
  output.

## Reporting bugs

Use the bug report template. Include:

- exact steps
- expected and actual behavior
- Python, Pygame, and OS versions
- the seed and generator, for maze bugs
- the algorithm and distribution, for sorting bugs
- terminal output or traceback

## Code of conduct

Be respectful and constructive. Critique ideas and code, not people. Assume good
faith. Harassment and discrimination are not welcome.

## License

By contributing, you agree that your contribution is licensed under the MIT
license used by the project.
