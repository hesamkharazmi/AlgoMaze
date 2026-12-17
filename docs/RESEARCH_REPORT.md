# Research report

## Abstract

AlgoMaze is a desktop laboratory for maze generation, pathfinding, sorting, and
reproducible benchmarking. This report describes the system, the questions it
was built to investigate, the experimental method, and the limitations of the
evidence it produces. The central claim is modest: a carefully instrumented
visual application can make algorithmic trade-offs observable, and a headless
runner can measure them without the interface contaminating the numbers. The
project does not claim new algorithmic results. It claims a reproducible,
inspectable implementation and an honest account of what its measurements show
on one machine.

## 1. Introduction

Algorithm courses often present complexity tables and pseudocode without giving
students a way to see the consequences. A student may memorize that BFS is
optimal in moves and Dijkstra is optimal in cost, yet still be surprised when
BFS returns a shorter path with a higher weighted cost.

Visualization helps, but many visualizers are animations with no measurements,
or benchmarks with no visual explanation. AlgoMaze connects the two:

- every algorithm can be replayed event by event
- the same algorithms run headless in a benchmark
- raw trials, summaries, and charts are exported
- the learning content explains the concepts behind the pixels

The project also serves as a software-engineering case study: layered
architecture, pure-Python algorithms, a custom widget system, a headless test
suite, and documentation generated from real runs.

## 2. Background

### Graph search

Breadth-first search explores a graph in layers using a FIFO queue. On an
unweighted graph it returns a path with the fewest edges. Depth-first search
uses a LIFO stack and returns a path, but not necessarily a short one. Dijkstra's
algorithm uses a priority queue ordered by accumulated cost and is optimal for
non-negative weights. A* adds an admissible heuristic to the priority and can
reduce the number of expanded vertices (Cormen et al., 2022; Sedgewick &
Wayne, 2011).

### Maze generation

Randomised DFS, Prim, and Kruskal all produce spanning trees of the grid graph.
A spanning tree has no cycles and exactly `V - 1` edges, so the resulting maze is
connected and has a unique path between any two cells. Random obstacle fields
are a different model: an open grid with blocked cells, which may contain cycles
or be disconnected.

### Sorting

Comparison sorts have a lower bound of `Ω(n log n)` in the worst case. Bubble,
insertion, and selection sort are quadratic; merge sort is `Θ(n log n)` with
`O(n)` auxiliary space; quicksort is `O(n log n)` on average and `O(n²)` in the
worst case. Stability and adaptivity are properties that complexity notation
does not capture.

### Measurement

Wall-clock timing uses `time.perf_counter_ns()`, a monotonic high-resolution
clock. Memory uses `tracemalloc`, which tracks Python allocations but not
resident set size. Because `tracemalloc` changes execution speed, timing and
memory must be measured in separate runs.

## 3. Research questions and hypotheses

| # | Question | Hypothesis |
|---|---|---|
| RQ1 | How does search runtime grow with maze size? | Approximately linear in the number of cells, with heap-based algorithms carrying a larger constant |
| RQ2 | Does obstacle density change runtime and success? | Higher density reduces the reachable area; unrestricted mode eventually disconnects the goal |
| RQ3 | Does A* expand fewer nodes than Dijkstra? | Yes on structured mazes; not necessarily on open grids |
| RQ4 | Which heuristic expands fewest nodes? | Manhattan, on four-directional unweighted grids |
| RQ5 | How do sorting algorithms scale? | Quadratic sorts curve upward; merge and quick sort stay closer to `n log n` |
| RQ6 | Do distributions change the ranking? | Yes: sorted input favors insertion/bubble and hurts last-pivot quicksort |
| RQ7 | Does measured growth match theory? | Qualitatively yes; constants and noise obscure exact exponents |

These hypotheses are stated before the experiment so that the results can
surprise us. The report discusses both confirmations and exceptions.

## 4. System and method

### Implementation

- Python 3.12 on Linux
- Pygame 2.6.1 for the interface
- Matplotlib 3.11 for charts
- pytest 9.2 and pytest-cov for tests
- standard library only for algorithms

The maze is a rectangular grid of cells with four wall bits, a blocked flag, and
a positive weight. Generators carve passages or block cells. Searches use
explicit queues, stacks, or heaps. Sorts use a tracer that counts comparisons,
swaps, and writes.

### Instrumentation

Algorithms optionally emit immutable events. The benchmark disables recording
so that allocation and list growth are outside the timed region. The UI enables
recording and replays events. This dual mode is the key design decision that
allows one implementation to serve both purposes.

### Experimental design

A paired design is used: within a trial, every algorithm solves the same maze or
sorts the same array. Seeds are derived deterministically from a base seed, the
size, the trial index, and the generator index. Trials are repeated two or three
times depending on the configuration. Raw trials are retained.

Full details are in [Benchmark methodology](BENCHMARK_METHODOLOGY.md).

### Metrics

- runtime in nanoseconds
- peak traced memory in bytes
- expanded, discovered, and maximum frontier nodes
- path length and weighted path cost
- success rate
- comparisons, swaps, and writes for sorting

Summaries report count, mean, median, standard deviation, minimum, maximum, and
p95.

### Verification

The test suite contains 170 tests at the time of writing. It covers:

- wall symmetry and connectivity
- spanning-tree properties
- deterministic generation
- solvability guarantees
- path validity and optimality
- unreachable and blocked endpoints
- heuristic admissibility on open grids
- sorting correctness on five distributions
- counting invariants
- replay forward and backward
- statistics and export round trips
- headless rendering of all four screens

Tests are necessary but not sufficient: they verify invariants, not the
representativeness of the benchmark inputs.

## 5. Results

The measured results are published in
[Benchmark results](BENCHMARK_RESULTS.md), generated directly from the JSON
report. The companion charts are stored under `docs/assets/charts/` and
`results/charts/`.

The results section is deliberately separated from this narrative so that the
numbers can be regenerated without editing prose. The report includes:

- environment metadata
- raw trial counts
- grouped summaries
- runtime, expansion, memory, and success charts
- sorting comparisons and runtime charts
- A* heuristic comparisons
- a discussion of anomalies

### Headline measurements from the published run

| Question | Measurement |
|---|---|
| RQ1 | 51×51 DFS mazes, median search time: BFS 4.04 ms, DFS 4.73 ms, A* 11.55 ms, Dijkstra 12.90 ms |
| RQ2 | 51×51 unrestricted obstacle fields: 66.7% success at density 0.10 and 0.20, 0% at 0.30 and above; guaranteed mode stayed at 100% |
| RQ3 | 101×101 DFS mazes: A* (Manhattan) expanded 3,857 nodes versus Dijkstra's 4,107 |
| RQ4 | 51×51 DFS mazes: Manhattan 1,189 expansions, Euclidean 1,201, Chebyshev 1,205, Zero 1,281. At 101×101 the ordering changed: Chebyshev 3,857, Euclidean 3,884, Manhattan 3,891 |
| RQ5 | 1,024 random values: Quick 22.22 ms, Merge 30.75 ms, Selection 500.70 ms, Insertion 509.92 ms, Bubble 761.58 ms (median) |
| RQ6 | At n = 512, sorted input made Quick sort slower than Merge sort (28.76 ms vs 9.16 ms) and Bubble sort fast (0.85 ms) |
| RQ7 | BFS median time rose from 1.38 ms at 15×15 to 18.25 ms at 101×101 while cell count rose about 45×; fixed overhead dominates the smallest sizes |

These values are descriptive and machine-specific. RQ4 is a useful example of a
hypothesis that holds at one size and not at another: the three geometric
heuristics are close, and noise plus maze structure can reorder them.

### Qualitative findings that do not depend on a single run

1. **Path length and path cost diverge on weighted mazes.** This follows from the
   definitions and is visible in the comparison table whenever BFS and Dijkstra
   choose different routes.
2. **A* is not always faster.** On an open grid with the goal at the opposite
   corner, many paths tie for optimality and the heuristic may not prune.
3. **Quicksort's worst case is reproducible.** Sorted input with a last-element
   pivot produces a quadratic comparison count.
4. **Merge sort performs writes, not swaps.** The counter makes the distinction
   explicit.
5. **Success rate depends on guarantee mode.** Guaranteed obstacle mazes remain
   solvable by construction; unrestricted ones can fail.

These are structural consequences of the implementations, not statistical
claims. The measured magnitudes are in the results document.

## 6. Discussion

### What visualization adds

A table can say that DFS is not optimal. A replay shows *why*: the frontier
pushes deep into a corridor, backtracks through dead ends, and finally reaches
the goal through a route that may be much longer than BFS's. The event trace
makes the difference a sequence of observable decisions rather than an
assertion.

### What benchmarking adds

A replay can make an algorithm look fast because the animation is slower than
the computation. The benchmark separates the algorithm from the animation and
reports real durations. It also exposes cases where intuition fails, such as A*
on open grids.

### What the combination adds

The same code path serves both views. There is no "demo implementation" and
"real implementation" that can drift apart. A bug fixed for the visualizer is
fixed for the benchmark, and vice versa.

### Engineering observations

- Event recording is a clean separation of concerns but has a real memory cost.
- Checkpoints make backward stepping practical for sorting.
- Caching static maze walls is essential for interactive replay at 101×101.
- A custom widget system is a significant amount of code, but it keeps the
  visual language coherent.
- Headless rendering with SDL's dummy driver makes UI tests practical on CI.

## 7. Threats to validity

### Internal validity

- **Paired instances** control for maze and array differences.
- **Separate memory runs** avoid `tracemalloc` distorting timing.
- **Disabled event recording** avoids tracing overhead.
- **Deterministic seeds** make runs reproducible.
- **Residual risk:** CPU frequency scaling, thermal state, and background load
  are not controlled.

### External validity

- Results are from one machine and one Python version.
- Grid movement is four-directional; eight-direction movement would change
  heuristic behavior.
- Weights are uniform random integers from 1 to 9, not an arbitrary
  distribution.
- Maze sizes are modest (up to 101×101).
- Sorting arrays are integers, so comparison cost is constant.

### Construct validity

- `expanded` is defined as nodes removed from the frontier. Implementations that
  mark visited at discovery time could report differently.
- `peak traced memory` is not process memory.
- Wall-clock time includes interpreter overhead and allocation.
- Success rate counts found paths, not path quality. Path length and cost are
  separate metrics for that reason.

### Conclusion validity

- Trial counts are small. Differences of a few percent should not be treated as
  meaningful without more repetitions.
- Charts are descriptive, not inferential. No confidence intervals or
  significance tests are reported.
- The qualitative claims are stronger than the quantitative ones.

## 8. Future work

1. Add confidence intervals and a paired statistical test.
2. Pin CPU frequency and run trials in isolated processes.
3. Measure RSS in a separate process for an application-level memory view.
4. Add eight-direction movement and octile distance.
5. Add bidirectional BFS and jump point search.
6. Add non-comparison sorts with explicit constraints.
7. Build a property-based test suite for path invariants.
8. Add a CLI/ASCII mode for headless teaching.
9. Profile the renderer at 201×201 and optimize further.
10. Support loading and editing saved mazes in the UI.

## 9. Conclusion

AlgoMaze demonstrates that a visual algorithm laboratory and a serious benchmark
can share one implementation. The architecture keeps algorithms independent of
Pygame, records events only when needed, and measures timing and memory
separately. The result is a tool that is useful for learning, teaching, and
discussing measurement honestly.

The project does not claim to settle which algorithm is "best". It shows that
the answer depends on the goal, the graph, the input distribution, and the
machine. That dependence is the lesson.

## References

- Cormen, T. H., Leiserson, C. E., Rivest, R. L., & Stein, C. (2022).
  *Introduction to Algorithms* (4th ed.). MIT Press.
- Sedgewick, R., & Wayne, K. (2011). *Algorithms* (4th ed.). Addison-Wesley.
- Python Software Foundation. *time — Time access and conversions*.
  https://docs.python.org/3/library/time.html
- Python Software Foundation. *tracemalloc — Trace memory allocations*.
  https://docs.python.org/3/library/tracemalloc.html
- Pygame Community. *Pygame documentation*. https://www.pygame.org/docs/
- Matplotlib Development Team. *Matplotlib documentation*.
  https://matplotlib.org/stable/
- pytest Development Team. *pytest documentation*. https://docs.pytest.org/

## Appendix A — Reproducing the published run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python experiments/run_benchmark.py --mode comprehensive --trials 3 --seed 2026
python tools/capture_assets.py
python -m pytest
```

The environment metadata in the JSON report identifies the machine and commit.
Compare medians first, then means. Expect variation in nanoseconds; do not
expect identical values.

## Appendix B — Test summary

```text
170 passed in 10.75s
170 passed in 37.10s with --cov=algomaze (TOTAL 80%)
```

The exact count is reported by pytest and may grow as tests are added. The
coverage percentage refers to statement coverage measured on the final
development snapshot; it is not an estimate.
