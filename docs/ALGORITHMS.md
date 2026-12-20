# Algorithms

This document describes what each algorithm does, how it is implemented in
AlgoMaze, and what the interface is actually showing. Complexity statements use
`V` for passable cells and `E` for open passages. For a grid, `E` is `O(V)`, so
search is linear in the number of cells apart from the heap factor.

All algorithms are implemented from scratch with the Python standard library.
They never import Pygame.

## Maze generation

### Depth-first backtracking

A randomised depth-first traversal that carves passages as it goes. The
implementation uses an explicit stack, so a 101×101 maze cannot hit Python's
recursion limit.

```text
stack = [start]
visited = {start}
while stack:
    current = stack[-1]
    candidates = unvisited neighbours of current
    if candidates:
        next = random choice
        carve(current, next)
        visited.add(next)
        stack.append(next)
    else:
        stack.pop()
```

- Every cell is visited exactly once.
- Produces a **perfect maze**: a spanning tree with long, winding corridors.
- Time `O(V)`, space `O(V)`.
- A good default because the result is visually distinctive and always solvable.

### Randomised Prim's algorithm

Grow a tree from a start cell by repeatedly choosing a random edge from the
frontier.

```text
frontier = edges from start to its neighbours
while frontier:
    remove a random edge (a, b) where a is in the tree
    if b is not in the tree:
        carve(a, b)
        add b to the tree
        add edges from b to the frontier
```

- Also produces a perfect maze.
- Tends to create shorter branches and a more uniform texture than DFS.
- Time `O(V + E)` with a list frontier; `O(E log V)` with a heap.
- The implementation uses a list for simplicity because grid degree is at most 4.

### Randomised Kruskal's algorithm

Shuffle every internal edge, then add it unless it connects two cells that are
already in the same set. A disjoint-set (union-find) structure tracks components.

```text
sets = {cell: {cell} for each cell}
for (a, b) in shuffled internal edges:
    if find(a) != find(b):
        carve(a, b)
        union(a, b)
```

- Produces a perfect maze.
- Uses path compression and union by rank/size.
- Time `O(E α(V))`, effectively linear.
- Creates a different texture again; useful for comparing generators visually.

### Random obstacles

Start with a fully open grid and block a requested fraction of cells.

- `guaranteed_solvable=True`: before keeping an obstacle, test reachability from
  start to goal. Revert the obstacle if it would disconnect them. The achieved
  density can be slightly lower than requested.
- `guaranteed_solvable=False`: place obstacles without checks. Mazes may be
  unsolvable or contain isolated regions. This mode exists so the interface can
  demonstrate the difference between *no path* and *a longer path*.
- Each reachability check costs `O(V)` and up to `O(V)` candidates are tested, so
  the guaranteed mode is `O(V²)` in the worst case. That is acceptable for the
  sizes in the application; search timing excludes generation.
- Produces cycles, unlike the perfect generators.

### Perfect mazes versus obstacle fields

| Property | DFS / Prim / Kruskal | Random obstacles (guaranteed) |
|---|---|---|
| Connected | Yes | Yes |
| Cycles | None | Usually many |
| Unique path between cells | Yes | No |
| Solvable | Yes | Yes |
| Visually | Corridors | Open rooms and walls |
| Search behaviour | One route forces deep exploration | Many alternatives, heuristic matters |

## Pathfinding

All searches operate on four-directional movement (no diagonals). A step is
allowed when the shared wall is open in both cells, neither cell is blocked, and
the target is in bounds. The start cell is not charged; every entered cell adds
its weight.

### Breadth-first search (BFS)

FIFO queue. The first time a cell is discovered is via a path with the fewest
edges, so BFS is optimal in moves. On an unweighted maze, moves and cost
coincide; on a weighted maze, BFS still ignores the weights.

```text
queue = deque([start])
discovered = {start}
while queue:
    current = queue.popleft()
    if current == goal: stop
    for neighbour in passable neighbours:
        if neighbour not in discovered:
            discovered.add(neighbour)
            parent[neighbour] = current
            queue.append(neighbour)
```

- Complete on finite graphs: yes.
- Optimal in moves: yes.
- Optimal in weighted cost: **no**. It ignores weights.
- Time `O(V + E)`, space `O(V)`.

### Depth-first search (DFS)

LIFO stack. It dives as deep as possible before backtracking.

- Complete on finite graphs: yes (it eventually visits every reachable cell).
- Optimal: **no**, neither in moves nor in cost.
- Time `O(V + E)`, space `O(V)`.
- Included because the difference between "finds a path" and "finds the best
  path" is one of the central lessons of the Learning Center.

### Dijkstra's algorithm

Priority queue ordered by the best known cost from the start.

```text
distance[start] = 0
heap = [(0, start)]
while heap:
    cost, current = heappop(heap)
    if cost > distance[current]: continue
    if current == goal: stop
    for neighbour in passable neighbours:
        candidate = cost + weight(neighbour)
        if candidate < distance[neighbour]:
            distance[neighbour] = candidate
            parent[neighbour] = current
            heappush(heap, (candidate, neighbour))
```

- Complete: yes.
- Optimal for non-negative weights: yes.
- Time `O((V + E) log V)`, space `O(V)`.
- Works on unweighted grids too, where it behaves like BFS with extra overhead.

### A* search

Dijkstra with a heuristic estimate of the remaining cost:

```text
priority = cost_so_far + heuristic(cell, goal)
```

AlgoMaze implements four heuristics on a four-directional grid:

| Heuristic | Formula | Admissible? | Notes |
|---|---|---|---|
| Manhattan | `|dr| + |dc|` | Yes | Natural for 4-direction movement |
| Euclidean | `sqrt(dr² + dc²)` | Yes | Smaller than Manhattan, usually expands more |
| Chebyshev | `max(|dr|, |dc|)` | Yes | Better suited to 8-direction movement |
| Zero | `0` | Yes | A* degenerates to Dijkstra |

Because every cell weight is at least 1, the step cost is at least 1, so these
heuristics never overestimate the true remaining cost on a four-directional
grid. They are therefore admissible. They are also consistent: moving one cell
changes each estimate by at most 1 while adding at least 1 to the path cost.
With a consistent heuristic and the `finalized` set in the implementation, each
cell is expanded once and A* returns an optimal path. The worst-case time is the
same as Dijkstra's, `O((V + E) log V)`.

A* is not automatically faster in every case. On a completely open grid from
one corner to the opposite corner, every cell lies on some shortest path and
Manhattan A* can expand almost the whole grid. In a perfect maze with winding
corridors, the heuristic prunes more. The benchmark measures the heuristics on
the generated mazes rather than assuming one outcome.

## Search metrics

| Metric | Definition |
|---|---|
| `expanded` | Nodes removed from the frontier and processed |
| `discovered` | Unique nodes ever inserted into the frontier |
| `max_frontier` | Largest frontier size observed |
| `path_length` | Number of moves in the returned path |
| `path_cost` | Sum of entered cell weights, excluding the start |
| `elapsed_ns` | Wall-clock duration of the search loop |
| `found` | Whether the goal was reached |

`path_length` is not `path_cost`. On an unweighted maze they coincide; on a
weighted maze they usually do not. The UI labels both explicitly.

When the goal is unreachable, `found=False`, the path is empty, and `path_cost`
is `None`. The trace ends with a `NO_PATH` event followed by `DONE`.

## Sorting

All sorts receive a list of integers and return a new result object. Every
comparison and mutation goes through `SortTracer`.

Counting rules:

- **Comparison:** one comparison between two elements.
- **Swap:** one exchange of two positions. A swap counts as two writes.
- **Write:** one assignment into the array.

These definitions apply to every algorithm. Merge sort reports writes, not
swaps, because it copies values into a temporary buffer and back.

### Bubble sort

Repeatedly compare adjacent elements and swap when out of order. The version in
AlgoMaze stops early when a pass makes no swaps.

- Best `O(n)` comparisons on sorted input; average/worst `O(n²)`.
- Space `O(1)`, stable, in-place.
- Useful for teaching, not for production.

### Insertion sort

Insert each element into the sorted prefix by shifting larger elements right.

- Best `O(n)`, average/worst `O(n²)`.
- Space `O(1)`, stable, in-place.
- Excellent for small or nearly sorted arrays; this is why real libraries use
  it as a base case inside divide-and-conquer sorts.

### Selection sort

Find the minimum of the unsorted suffix and swap it into place.

- Always `O(n²)` comparisons, at most `n - 1` swaps.
- Space `O(1)`, not stable, in-place.
- Useful when writes are much more expensive than comparisons.

### Merge sort

Split the array in half, sort each half, then merge.

- Always `O(n log n)` comparisons.
- Space `O(n)` auxiliary, stable, not in-place.
- Predictable, which matters for real-time systems.

### Quick sort

Partition around the last element (Lomuto scheme), then sort both sides.

- Average `O(n log n)`, worst `O(n²)` on strictly increasing or decreasing input
  with distinct keys and this pivot.
- Space `O(log n)` stack. The implementation recurses into the smaller side
  first and loops on the larger side, so stack depth stays logarithmic even when
  the running time is quadratic.
- Not stable, in-place.

### Distribution effects

| Distribution | Expected effect |
|---|---|
| Random | Typical average case for all algorithms |
| Sorted | Bubble and insertion are linear; quick sort is quadratic only with distinct keys, because equal elements split the partition |
| Reverse | Insertion and bubble do maximum work; quick sort is also quadratic with distinct keys |
| Nearly sorted | Insertion is close to linear; others do not gain as much |
| Duplicate-heavy | Comparisons still occur, but swaps may drop; duplicate keys change quick sort's partition balance |

The application generates distributions from integers between 1 and 100, so
arrays larger than 100 contain duplicates. The "sorted" and "reverse" inputs are
sorted random samples, not strictly monotonic sequences of distinct keys. The
theoretical worst case for quick sort still exists, but the default inputs do
not always reach it. The benchmark illustrates the difference.

## Why these algorithms

The set covers the essential contrasts:

- **Uninformed vs informed search:** BFS/DFS versus Dijkstra/A*.
- **Optimal vs merely complete:** Dijkstra/A* versus DFS.
- **Moves vs cost:** BFS versus Dijkstra on weighted mazes.
- **Spanning tree generators:** DFS, Prim, Kruskal produce the same class of
  maze through very different processes.
- **Sorting trade-offs:** simplicity, stability, worst-case guarantees, and
  memory use.

The goal is not to implement every algorithm ever published. It is to make the
important distinctions visible, measurable, and explainable.
