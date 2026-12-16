# Learning roadmap

A structured plan for learning algorithms with AlgoMaze. It assumes roughly
four to six hours per week. Adjust the pace; the order matters more than the
calendar.

## Outcomes

By the end, you should be able to:

- explain what a graph is and model a grid as one
- choose BFS, DFS, Dijkstra, or A* for a stated goal
- distinguish path length from weighted cost
- explain why a heuristic must be admissible
- implement and compare five sorting algorithms
- read a benchmark table critically
- describe time and space complexity without hand-waving
- design a small experiment and state its limitations

## Week 1 — Foundations and the grid

**Read**

- Python fundamentals (sections 1–6)
- Data structures: arrays, tuples, dictionaries, sets
- Graph theory: graphs, grids, paths, cycles

**Do**

- Launch the app and tour all four sections.
- Generate a 15×15 maze with each generator. Describe the differences.
- Navigate one maze manually.
- Draw the grid graph for a 3×3 maze on paper.

**Checkpoint**

Can you explain why a cell position is a tuple and why the grid is stored as a
list of lists?

## Week 2 — Queues, stacks, and traversal

**Read**

- Data structures: deque, stacks, priority queues
- Pathfinding: BFS and DFS
- Learning Center: Stacks and Queues, BFS, DFS

**Do**

- Run BFS and DFS on the same perfect maze.
- Record path length and expanded nodes for both.
- Step through BFS event by event. Identify discovery versus visit.
- Repeat with DFS and find a dead end in the trace.

**Checkpoint**

Explain why BFS is optimal in moves and DFS is not. Use your recorded path
lengths as evidence.

## Week 3 — Weighted graphs and Dijkstra

**Read**

- Graph theory: weighted graphs, shortest paths
- Pathfinding: Dijkstra
- Learning Center: Weighted Graphs, Shortest Paths, Dijkstra

**Do**

- Enable Weighted and run BFS and Dijkstra on the same maze.
- Find a case where BFS has fewer moves but a higher cost.
- Explain what the priority queue stores and why stale entries are skipped.
- Compute the cost of a path by hand and compare with the UI.

**Checkpoint**

Why can BFS return a path with a lower move count but a higher weighted cost?

## Week 4 — Heuristics and A*

**Read**

- Pathfinding: A* and heuristics
- Learning Center: Heuristics and Admissibility
- Time complexity: worst case versus practice

**Do**

- Run A* with Manhattan, Euclidean, Chebyshev, and Zero on one perfect maze.
- Compare expanded nodes and runtime.
- Run the same experiment on an open obstacle field. Explain the difference.
- Prove informally that Manhattan distance never overestimates on a
  four-directional grid.

**Checkpoint**

Why is an admissible heuristic necessary for optimality? Why is consistency
useful?

## Week 5 — Maze generation as graph algorithms

**Read**

- Algorithms: generation section
- Graph theory: trees, spanning trees, connectivity
- Learning Center: Recursive Backtracking, Prim, Kruskal, Perfect Mazes

**Do**

- Generate the same seed with DFS, Prim, and Kruskal.
- Count passages and verify the spanning-tree property.
- Explain how union-find prevents cycles in Kruskal.
- Use unrestricted obstacles until the goal is unreachable. Describe the search
  result.

**Checkpoint**

Why does every perfect maze with `V` cells have exactly `V - 1` passages?

## Week 6 — Sorting fundamentals

**Read**

- Sorting: bubble, insertion, selection
- Data structures: arrays and lists
- Learning Center: Bubble, Insertion, Selection

**Do**

- Run each sort on random, sorted, reverse, and nearly sorted arrays.
- Build a table of comparisons, swaps, and writes.
- Explain bubble sort's early exit.
- Explain why selection sort uses at most `n - 1` swaps.
- Count operations by hand for a six-element array and compare with the UI.

**Checkpoint**

Which algorithm is adaptive, which minimises swaps, and which is stable?

## Week 7 — Divide and conquer

**Read**

- Sorting: merge and quick sort
- Time complexity: recurrence intuition, worst case
- Learning Center: Merge Sort, Quick Sort, Recursion

**Do**

- Run merge sort and quick sort on all distributions.
- Explain why merge sort has zero swaps.
- Run quick sort on sorted input and derive the comparison count.
- Explain how smaller-side-first recursion bounds stack depth.
- Compare stability and memory use.

**Checkpoint**

Why is merge sort predictable but memory-hungry, while quicksort is fast on
average but vulnerable to bad pivots?

## Week 8 — Experiments and communication

**Read**

- Benchmark methodology
- Benchmark results
- Research report
- Time complexity: empirical growth

**Do**

- Run Quick mode and then Comprehensive mode.
- Pick one chart and write a three-paragraph interpretation: what it shows, what
  it does not show, and one threat to validity.
- Run the same configuration twice and compare medians.
- Export JSON and inspect one raw trial.
- Write a one-page summary for a non-technical reader.

**Checkpoint**

Can you state a claim, the evidence for it, and the conditions under which it
might fail?

## Optional advanced projects

1. Add bidirectional BFS and compare expanded nodes.
2. Add jump point search and explain why it works on uniform grids.
3. Add a non-comparison sort (counting sort) and discuss its constraints.
4. Replace the list frontier in Prim with a heap and measure the difference.
5. Add confidence intervals to the benchmark summaries.
6. Run the benchmark under CPU pinning and compare variance.
7. Build a CLI that renders a maze as ASCII and runs a search.
8. Add a new theme and verify contrast ratios.
9. Profile the UI with 101×101 mazes and optimize the renderer.
10. Port the algorithms to a second language and compare constant factors.

## Study habits

- **Predict before you run.** Write down the expected winner or path length,
  then check. Surprises are where learning happens.
- **Explain out loud.** If you cannot explain a metric to a friend, you do not
  understand it yet.
- **Change one variable.** Keep the maze and seed fixed while changing the
  algorithm.
- **Use small inputs.** A 5×5 maze is easier to trace by hand than a 101×101 one.
- **Record your results.** A simple table of seed, algorithm, path length, cost,
  and expanded nodes makes patterns visible.
- **Revisit after a week.** Spaced repetition beats cramming.

## Self-assessment

Rate yourself 1–5 on each statement:

- I can model a grid as a graph.
- I can implement BFS with a queue.
- I can explain why DFS is not optimal.
- I can implement Dijkstra with a heap.
- I can explain admissibility and consistency.
- I can choose between BFS, Dijkstra, and A*.
- I can explain the spanning-tree property of perfect mazes.
- I can implement five sorting algorithms from memory.
- I can distinguish comparisons, swaps, and writes.
- I can read a benchmark table and identify its limitations.
- I can state time and space complexity for each algorithm.
- I can design a controlled experiment.

A score of 3 or below on any item is a good candidate for the next study
session.

## Where to go next

- [Algorithms](ALGORITHMS.md)
- [Pathfinding](PATHFINDING.md)
- [Sorting](SORTING.md)
- [Time complexity](TIME_COMPLEXITY.md)
- [Benchmark methodology](BENCHMARK_METHODOLOGY.md)
- [Research report](RESEARCH_REPORT.md)
