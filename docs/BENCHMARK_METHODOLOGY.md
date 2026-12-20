# Benchmark methodology

This document defines what the benchmark runs, what it times, and how to read
the numbers.

## Questions

1. How does search runtime grow with maze size for each algorithm?
2. How does obstacle density affect runtime and success rate?
3. How many nodes does each algorithm expand before finding a goal?
4. How much faster is A* with an informed heuristic than with a zero heuristic?
5. How do sorting algorithms compare across sizes and input distributions?
6. Do measured growth curves resemble textbook complexity classes?

## Experimental design

### Fixed factors

Every scenario is generated from a deterministic seed derived from:

```text
seed = seed_base + size * 1009 + trial * 7919 + generator_index * 104729
```

The same seed is used for all algorithms within a trial, so BFS, DFS, Dijkstra,
and A* solve **identical mazes**. Sorting trials derive their seed separately:

```text
seed = seed_base + size * 17 + trial * 101
```
Within a trial, every algorithm sorts the **same array**. This paired design
removes instance-to-instance variation from algorithm comparisons.

### Independent variables

| Variable | Quick mode | Comprehensive mode |
|---|---|---|
| Maze sizes | 21, 41 | 15, 31, 51, 101 |
| Generators | DFS, Prim, obstacles | DFS, Prim, Kruskal, obstacles |
| Obstacle densities | 0.20, 0.35 | 0.10, 0.20, 0.30, 0.40, plus 0.45 unrestricted |
| Pathfinding algorithms | BFS, DFS, Dijkstra, A* | same |
| A* heuristics | Manhattan, zero | Manhattan, Euclidean, Chebyshev, zero |
| Weighted modes | unweighted | unweighted and weighted |
| Obstacle guarantee | guaranteed | guaranteed and unrestricted |
| Trials per cell | 2 | 3 |
| Sorting sizes | 64, 128, 256 | 64, 128, 256, 512, 1024 |
| Sorting distributions | random, sorted, reverse, duplicates | same |
| Sorting algorithms | all five | all five |

Quick mode is the default because it finishes on an ordinary laptop.
Comprehensive mode is the published experiment.

### Repetition

Each cell is executed `trials` times. The report stores every raw trial and
computes group summaries:

- count
- mean
- median
- sample standard deviation (`n - 1` denominator)
- minimum and maximum
- 95th percentile using linear interpolation

Medians and minima matter because operating-system scheduling occasionally adds
a long outlier. A mean alone can hide that.

## What is timed

Only the algorithm loop is timed:

```python
started = time.perf_counter_ns()
result = algorithm(...)
elapsed = time.perf_counter_ns() - started
```

`time.perf_counter_ns()` is monotonic and has the highest resolution available
on the platform. It measures elapsed real time, not CPU time. The following are
outside the timed section:

- maze generation
- input-array generation
- event recording (disabled)
- result serialisation
- Matplotlib rendering

The search functions still build their return objects inside the timed region;
this is part of the algorithm's real cost. For sorting, the result object and
event list are created after the sort loop, except for the final `DONE` event
which is appended by the tracer.

### Event recording is disabled

Recording every visited node would allocate thousands of objects and dominate
the measurement. Benchmarks call algorithms with `record_events=False`. The
interactive visualiser uses `record_events=True`. The two modes run the same
algorithmic code; only the observer differs.

## What is measured for memory

Memory uses `tracemalloc`, which tracks Python allocations:

```python
tracemalloc.start()
tracemalloc.reset_peak()
result = algorithm(...)
current, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
```

The reported value is **peak traced bytes**, not resident set size (RSS). It
includes Python objects created by the algorithm (queues, dictionaries, lists)
and excludes:

- the interpreter itself
- Pygame and SDL buffers
- NumPy and Matplotlib internals
- memory held by C libraries

`tracemalloc` slows execution and adds its own bookkeeping. Therefore memory is
measured in a **separate run**, never in the timing run. The timing result and
the memory result are two independent executions of the same input.

A fresh maze is generated once per trial and reused across algorithms, but the
memory run allocates new search structures. Because `tracemalloc` starts after
the maze exists, the reported memory is attributable to the search, not to the
grid.

## Success rate

A search trial is successful when the goal is reached. In guaranteed-solvable
mazes the expected success rate is 100%. In unrestricted obstacle mode, higher
densities can disconnect the goal. The report records the actual success rate,
including zeroes, instead of dropping failed trials. Failed trials still have a
runtime and an expansion count; those are included in the time and node
summaries. Path length and path cost summaries include only successful trials.

## Grouping

Search groups are keyed by:

```text
(size, generator, density, weighted, guaranteed, algorithm, heuristic)
```

Sorting groups are keyed by:

```text
(algorithm, size, distribution)
```

A group's `runs` equals the number of trials, and `successes` counts found
paths. This makes every table row traceable back to raw CSV rows.

## Hardware and software metadata

Every report includes:

- UTC timestamp
- Python version and implementation
- platform string
- machine architecture
- CPU model (best effort from `/proc/cpuinfo`)
- logical CPU count
- total physical memory (best effort)
- git commit, when run inside a repository

These fields make it possible to tell whether two reports are comparable.

## Commands

```bash
# Quick run, suitable for a laptop
make benchmark

# Equivalent direct command
.venv/bin/python experiments/run_benchmark.py --mode quick

# Full published run
make benchmark-comprehensive

# Control repetitions and seed
.venv/bin/python experiments/run_benchmark.py \
    --mode comprehensive --trials 5 --seed 2026 --label my-run

# Skip charts when iterating on the runner
.venv/bin/python experiments/run_benchmark.py --mode quick --no-charts
```

Outputs:

```text
results/runs/<label>-<timestamp>.json            complete report
results/runs/<label>-<timestamp>.csv             one row per trial
results/runs/<label>-<timestamp>-summary.csv     grouped summaries
results/charts/<label>-<timestamp>/*.png         raster figures
results/charts/<label>-<timestamp>/*.svg         vector figures
```

The GUI writes to the same locations from its worker thread.

## Charts

| File | What it shows |
|---|---|
| `runtime_vs_size` | Mean search time against maze side length |
| `expanded_vs_size` | Mean expanded nodes against size |
| `memory_vs_size` | Peak traced memory against size |
| `performance_vs_density` | Runtime versus obstacle density |
| `path_length_comparison` | Mean moves by algorithm |
| `path_cost_comparison` | Mean weighted cost by algorithm |
| `success_rate_vs_density` | Share of trials that reached the goal |
| `sorting_runtime_vs_size` | Mean sorting time against array size |
| `sorting_comparisons_vs_size` | Comparisons against array size |
| `empirical_vs_theoretical` | Measured curves beside reference functions |
| `astar_heuristic_expanded` | A* expansions for each heuristic |
| `astar_heuristic_runtime` | A* runtime for each heuristic |

Charts use the same algorithm colours as the application. They are generated
from the report object, not from hand-written numbers.

## Limitations

- **Single machine.** Results describe the machine in the report. CPU caches,
  thermal state, and background processes differ elsewhere.
- **Python overhead.** Counting operations and object allocation dominate small
  inputs. Big-O describes growth, not constant factors.
- **Traced memory is not RSS.** Values are useful for comparing algorithms, not
  for estimating application memory.
- **Grid movement is four-directional.** Heuristic behavior would change with
  eight-direction movement.
- **Weights are random.** Weighted results describe one distribution of weights
  (uniform 1–9), not every possible weighted graph.
- **Sorting inputs contain duplicates at larger sizes.** Values come from 1–100,
  so arrays with more than 100 elements repeat values. The "sorted" and
  "reverse" distributions are sorted random samples, not strictly monotonic
  sequences of distinct keys; quick sort therefore does not reach its `O(n²)`
  worst case in this run. The bound still holds for strictly sorted distinct
  input.
- **Obstacle generation is not independent of guarantee mode.** Guaranteed mode
  rejects obstacles that disconnect the maze, so the realized density can be
  lower than requested. The reachability check runs for every candidate
  obstacle, which is `O(V²)` in the worst case and is the main cost of
  generating guaranteed obstacle fields at 101×101. Search timing itself is
  measured after generation and is unaffected.
- **Trial counts are modest.** Quick mode is for exploration, not publication.
  The comprehensive run uses three trials per cell; more trials reduce noise but
  do not eliminate it.
- **Warm-up.** There is no explicit CPU warm-up. Python's allocator and caches
  settle during the first few trials, which is one reason for reporting medians
  and minima alongside means.

## Reproducing a published run

1. Check out the same commit listed in the report metadata.
2. Install the exact Python minor version if possible.
3. Close other CPU-heavy applications.
4. Run the command shown in `docs/BENCHMARK_RESULTS.md`.
5. Compare medians first, then means. Expect variation; do not expect identical
   nanoseconds.

## What would improve the study

- Pin CPU frequency and disable turbo boost.
- Run each configuration in a separate process to avoid allocator state.
- Increase trials and report confidence intervals.
- Add CPU-time measurements (`time.process_time_ns`) beside wall time.
- Measure RSS in a separate process for a whole-application view.
- Use property-based tests for path invariants on random mazes.
- Add an eight-direction mode and compare heuristic admissibility.

The current setup is narrow. These points are the main things to keep in mind
when reading its output.
