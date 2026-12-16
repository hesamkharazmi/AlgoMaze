# Learning guide

AlgoMaze is a learning tool, not a reference implementation. The goal is to make
abstract ideas concrete: see the frontier grow, watch a sort swap two bars, run
the same maze with four algorithms, and compare measured numbers.

This guide explains how to use the material in a deliberate order.

## Who this is for

- Students learning data structures and algorithms for the first time
- Self-taught developers filling gaps in graph and complexity knowledge
- Interview candidates who can recite `O(n log n)` but cannot explain why
- Instructors who want a visual demonstration that runs locally
- Developers curious about event-driven visualisation and honest benchmarking

No advanced mathematics is required. Some comfort with Python helps, but the
[Python fundamentals](PYTHON_FUNDAMENTALS.md) guide covers the patterns used.

## The four sections of the application

| Section | What you do | What you learn |
|---|---|---|
| Maze Explorer | Generate, navigate, search, compare | Graphs, traversal, heuristics, weighted cost |
| Sorting Visualizer | Run and step through five sorts | Comparisons, swaps, stability, distributions |
| Benchmark Laboratory | Run reproducible experiments | Measurement, statistics, empirical growth |
| Learning Center | Read structured articles | Concepts, pseudocode, trade-offs, mistakes |

The screens are connected. After reading about A* in the Learning Center, open
the Maze Explorer, select A*, and step through the events. After reading about
quicksort's worst case, open the Sorting Visualizer, choose `Sorted`, and watch
the comparison count climb.

## The 24 articles

### Pathfinding

1. **Breadth-First Search** — queues, layers, shortest paths in moves
2. **Depth-First Search** — stacks, backtracking, why it is not optimal
3. **Dijkstra's Algorithm** — priority queues, weighted shortest paths
4. **A* Search** — heuristics, admissibility, informed search

### Maze generation

5. **Recursive Backtracking** — randomised DFS, long corridors
6. **Randomised Prim's Algorithm** — frontier growth, uniform texture
7. **Randomised Kruskal's Algorithm** — union-find, edge shuffling
8. **Random Obstacle Mazes** — density, solvability, unreachable goals
9. **Perfect Mazes vs Mazes with Cycles** — spanning trees and alternatives

### Sorting

10. **Bubble Sort** — adjacent swaps, early exit
11. **Insertion Sort** — shifting, adaptivity, small arrays
12. **Selection Sort** — minimum selection, few writes
13. **Merge Sort** — divide and conquer, stability, auxiliary memory
14. **Quick Sort** — partitioning, pivot choice, worst case

### Foundations

15. **Big-O, Big-Theta, and Big-Omega** — growth bounds without hand-waving
16. **Graphs, Nodes, and Edges** — the model behind the maze
17. **Stacks and Queues** — LIFO, FIFO, and why the choice matters
18. **Priority Queues and Binary Heaps** — the engine of Dijkstra and A*
19. **Recursion** — base cases, call stacks, when to use an explicit stack
20. **Heuristics and Admissibility** — what makes a guess safe
21. **Shortest Paths** — moves versus cost, optimality
22. **Weighted Graphs** — costs, non-negative weights, path cost
23. **Reading the Metrics** — expanded, discovered, frontier, length, cost
24. **From Theory to Experiments** — turning questions into reproducible measurements

## A dependency map

```mermaid
flowchart TD
    A[Python basics] --> B[Lists, dicts, sets]
    B --> C[Stacks and queues]
    C --> D[BFS and DFS]
    B --> E[Graphs]
    E --> D
    C --> F[Priority queues]
    F --> G[Dijkstra]
    E --> G
    G --> H[A*]
    E --> I[Heuristics]
    I --> H
    D --> J[Maze generation]
    F --> J
    B --> K[Sorting basics]
    K --> L[Comparison sorts]
    L --> M[Stability and memory]
    D --> N[Complexity]
    G --> N
    L --> N
    N --> O[Experiments and statistics]
```

## Three study paths

### Path 1: absolute beginner (8–12 hours)

1. Read **Graphs, Nodes, and Edges**.
2. Read **Stacks and Queues**.
3. Open the Maze Explorer, generate a small DFS maze, and navigate it manually.
4. Read **Breadth-First Search** and run BFS on the same maze.
5. Read **Depth-First Search** and compare the path lengths.
6. Read **Big-O, Big-Theta, and Big-Omega**.
7. Read **Bubble Sort** and **Insertion Sort**, then watch both on `Random` and
   `Sorted` arrays.
8. Read **Reading the Metrics** and explain the difference between expanded and
   discovered in your own words.

### Path 2: programmer filling gaps (5–7 hours)

1. Read **Weighted Graphs** and **Shortest Paths**.
2. Read **Dijkstra's Algorithm** and **A\* Search**.
3. In the Maze Explorer, enable Weighted, run BFS and Dijkstra on the same maze,
   and explain why the path lengths and costs differ.
4. Read **Heuristics and Admissibility**.
5. Run A* with Manhattan, Euclidean, Chebyshev, and Zero. Compare expanded nodes
   in the benchmark charts.
6. Read **Merge Sort** and **Quick Sort**.
7. Run both on `Sorted` input. Explain the quicksort comparison count.
8. Read [Benchmark methodology](BENCHMARK_METHODOLOGY.md).

### Path 3: instructor or advanced learner (3–4 hours)

1. Read [Architecture](ARCHITECTURE.md).
2. Trace the event flow from `SearchRecorder` to `SearchTraceView` to the screen.
3. Run the comprehensive benchmark.
4. Read [Benchmark results](BENCHMARK_RESULTS.md) and critique the method.
5. Identify one threat to validity and design an experiment that addresses it.
6. Extend the project with a new heuristic or sorting algorithm and add tests.

## How to read a Learning Center article

Each article uses the same structure:

- **Summary** — one sentence
- **Plain-English explanation** — the idea without notation
- **Worked example** — a small concrete case
- **Pseudocode** — the algorithm without language details
- **Data structures** — what to store and why
- **Complexity** — time and space
- **Trade-offs** — a table of pros and cons
- **Use cases** — where it is appropriate
- **Common mistakes** — errors worth avoiding
- **Callout** — a key insight or warning

The articles are plain data in `algomaze/learning/content.py`. The Pygame screen
renders them, and the same structures can be reused by documentation tooling.

## Exercises that use the app

### Maze Explorer

1. Generate the same maze with seed `42` using DFS, Prim, and Kruskal. Describe
   the visual differences.
2. Run BFS and DFS on a perfect maze. Record path lengths and expanded nodes.
   Explain the gap.
3. Enable Weighted. Find a case where BFS has fewer moves but a higher cost.
4. Run A* with each heuristic on the same weighted maze. Which expands fewest?
5. Disable **Guarantee a path** on a dense obstacle field until you get an
   unreachable goal. What does the trace show at the end?
6. Use Manual mode to reach the goal, then compare your moves and cost with the
   optimal search.

### Sorting Visualizer

7. Run bubble sort on `Sorted` and `Reverse`. Compare comparisons and swaps.
8. Run insertion sort on `Nearly sorted`. Explain why it is fast.
9. Run merge sort and explain why swaps are zero.
10. Run quick sort on `Sorted`. Count comparisons and explain the quadratic
    behavior.
11. Find a distribution where selection sort performs zero swaps.
12. Step backward through a run. Confirm that the array state is restored
    exactly.

### Benchmark Laboratory

13. Run Quick mode. Which generator produces the most expanded nodes for BFS?
14. Compare A* Manhattan and A* Zero on perfect mazes. Is the heuristic always
    better?
15. Look at success rate versus density. At what density does the unrestricted
    mode start failing?
16. Run the same configuration twice. How much do the means differ? Why?
17. Export JSON and inspect one raw trial. Trace it back to a table row.

## Key distinctions to master

| Distinction | Why it matters |
|---|---|
| Path length vs path cost | Weighted graphs make them different |
| Complete vs optimal | DFS is complete but not optimal |
| Best/average/worst case | Quicksort's worst case is real |
| Time vs space | Merge sort trades memory for guarantees |
| Stable vs unstable | Equal elements can reorder |
| In-place vs out-of-place | Memory constraints matter |
| Comparison vs swap vs write | Different algorithms have different costs |
| Wall time vs CPU time | Benchmarks use wall time |
| Traced memory vs RSS | Different measurement scopes |
| Theory vs experiment | Each informs the other |

## Glossary

- **Admissible heuristic:** never overestimates the true remaining cost.
- **A\*:** best-first search using `cost + heuristic`.
- **BFS:** breadth-first search; FIFO frontier.
- **Cycle:** a path that returns to its starting vertex.
- **Dijkstra:** shortest-path algorithm for non-negative weights.
- **Discovered:** inserted into the frontier at least once.
- **Expanded:** removed from the frontier and processed.
- **Frontier:** discovered but not yet expanded.
- **Heap:** a tree-shaped structure with fast minimum access.
- **Heuristic:** an estimate of remaining cost.
- **In-place:** uses constant extra memory.
- **Perfect maze:** connected, no cycles; a spanning tree.
- **Priority queue:** returns the smallest (or largest) priority first.
- **Spanning tree:** a tree connecting every vertex.
- **Stable sort:** preserves the relative order of equal elements.
- **Union-find:** a structure for tracking disjoint sets.
- **Weighted graph:** edges or cells have traversal costs.

## Frequently asked questions

### Why does A* sometimes expand every cell?

Because the heuristic may not discriminate between paths. On an open grid from
corner to corner, every shortest path has the same `f` value.

### Why is DFS in the comparison if it is not optimal?

To show the difference between finding a path and finding the best path. The
table makes the gap measurable.

### Why does merge sort report zero swaps?

It copies values from temporary arrays instead of exchanging positions. The
meaningful counter is writes.

### Why are benchmark times not identical between runs?

Operating-system scheduling, CPU frequency, cache state, and Python's allocator
all vary. Medians and multiple trials reduce the noise; they do not eliminate
it.

### Why is memory reported in bytes but not megabytes?

`tracemalloc` reports exact Python allocation peaks. The UI formats them for
readability; the raw JSON keeps bytes.

### Can I use the code in my own project?

Yes, under the MIT license. Attribution is appreciated but not required beyond
the license terms.

## Next steps

- [Learning roadmap](LEARNING_ROADMAP.md) for a week-by-week plan.
- [Algorithms](ALGORITHMS.md) for pseudocode and complexity.
- [Research report](RESEARCH_REPORT.md) for the experimental narrative.
- [Benchmark results](BENCHMARK_RESULTS.md) for the measured numbers.
