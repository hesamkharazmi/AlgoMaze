# Graph theory

AlgoMaze is a graph playground disguised as a maze. This guide covers the graph
ideas needed to understand the generators, searches, and metrics.

## Graphs

A graph `G = (V, E)` is a set of vertices (nodes) and a set of edges connecting
them. A grid maze is a graph:

- each passable cell is a vertex
- each open passage between two adjacent cells is an undirected edge

```text
(0,0) — (0,1) — (0,2)
  |               |
(1,0)   (1,1) — (1,2)
```

The missing edge between `(1,0)` and `(1,1)` represents a wall.

### Undirected

Passages are undirected: if you can walk from `a` to `b`, you can walk back.
Carving removes the wall from both cells, so the model enforces symmetry.

### Unweighted versus weighted

An unweighted graph treats every edge as cost 1. A weighted graph assigns a cost
to traversing an edge. AlgoMaze assigns a weight to each **cell**; entering a
cell costs its weight. This is equivalent to a weighted edge into that cell.

```text
enter_cost(path) = sum(weight(cell) for cell in path[1:])
```

The start cell is free. On an unweighted maze every weight is 1, so path cost
equals path length.

### Degree

The degree of a vertex is the number of edges incident to it. On a
four-directional grid the maximum degree is 4. Corridor cells in a perfect maze
typically have degree 2; junctions have degree 3 or 4; dead ends have degree 1.

## Walks, paths, and cycles

- A **walk** can repeat vertices and edges.
- A **path** does not repeat vertices.
- A **simple cycle** starts and ends at the same vertex without repeating any
  other vertex.

A perfect maze has no cycles. A random obstacle field usually has many.

## Trees and spanning trees

A tree is a connected graph with no cycles. For a graph with `V` vertices, any
tree has exactly `V - 1` edges.

A spanning tree of a connected graph is a tree that includes every vertex.

```mermaid
graph LR
    A((A)) --- B((B))
    B --- C((C))
    C --- D((D))
    B --- E((E))
```

This tree has 5 vertices and 4 edges. There is exactly one path between any two
vertices.

### Perfect mazes

AlgoMaze's DFS, Prim, and Kruskal generators produce spanning trees of the grid
graph. The resulting maze is called **perfect**:

- every cell is reachable
- there is exactly one path between any two cells
- adding any closed passage would create a cycle

`Maze.is_perfect()` checks that the maze is connected and has exactly
`passable_cells - 1` passages. For a full rectangular grid that is
`width * height - 1`.

### Why unique paths matter

With one route between start and goal, an uninformed search cannot get lucky.
DFS may wander down long dead ends. BFS and Dijkstra must explore the corridor
structure. This makes generator differences visible in the search metrics.

Random obstacle fields have cycles, so there are many routes. Heuristics and
frontier order matter more.

## Connectivity

A graph is connected if there is a path between every pair of vertices.
`Maze.is_connected()` performs a traversal from the first passable cell and
checks that it reaches every passable cell.

Blocked cells are removed from the graph. Random obstacles with the guarantee
disabled can disconnect the goal from the start, producing an **unsolvable**
instance. The search then explores the entire reachable component and reports
`found=False`.

## Graph representations

There are three common representations:

| Representation | Space | Edge lookup | Best for |
|---|---|---|---|
| Adjacency matrix | `O(V²)` | `O(1)` | dense graphs |
| Adjacency list | `O(V + E)` | `O(degree)` | sparse graphs |
| Implicit grid | `O(V)` | `O(1)` by offset | grids |

AlgoMaze uses an implicit grid. A cell knows its four wall bits, and neighbours
are computed by adding a direction offset:

```python
for direction, (dr, dc) in DELTAS.items():
    next_row, next_col = row + dr, col + dc
    if in_bounds(...) and not cell.has_wall(direction):
        yield next_cell
```

This avoids storing an adjacency list for every cell. The grid structure *is*
the representation.

## Traversal

### Breadth-first

BFS explores in layers of increasing distance from the start:

```text
layer 0: start
layer 1: cells one step away
layer 2: cells two steps away
...
```

With a FIFO queue, the first discovery of a vertex is via a shortest path in
number of edges.

### Depth-first

DFS follows one branch to its end before backtracking. It uses a LIFO stack (or
recursion). The first path found is not generally shortest.

### Priority-first

Dijkstra and A* use a priority queue. Dijkstra expands the vertex with the
smallest known distance. A* expands the vertex with the smallest
`distance + heuristic`. Both are instances of a best-first search framework.

```mermaid
flowchart TD
    S((Start)) --> A((A))
    S --> B((B))
    A --> C((Goal))
    B --> C
    B --> D((D))
    D --> C
```

In this graph, BFS reaches the goal in two edges via `A` or `B`. DFS might go
`S → B → D → C`, also two edges here, but in a larger graph it can take a much
longer route.

## Shortest paths

Two different questions:

1. **Fewest edges:** BFS on an unweighted graph.
2. **Lowest total weight:** Dijkstra on a graph with non-negative weights; A*
   when a heuristic is available.

On a weighted maze, the answer to (1) and (2) can differ. AlgoMaze shows both
`path_length` and `path_cost` to make that concrete.

### Optimal substructure

Shortest paths have optimal substructure: a shortest path from `s` to `t` that
passes through `v` contains a shortest path from `s` to `v`. Dijkstra and A*
exploit this to finalise a vertex once its best distance is known.

### Non-negative weights

Dijkstra requires non-negative edge weights. AlgoMaze uses weights from 1 to 9,
so the requirement holds. Algorithms such as Bellman–Ford are needed when
negative edges exist; they are outside this project's scope.

## Heuristics

A heuristic `h(v)` estimates the remaining cost from `v` to the goal.

- **Admissible:** `h(v)` never overestimates the true remaining cost. A* with an
  admissible heuristic is optimal.
- **Consistent (monotone):** `h(u) ≤ cost(u, v) + h(v)` for every edge. A
  consistent heuristic is admissible, and A* never needs to reopen a closed
  vertex.

On a four-directional grid with minimum step cost 1, Manhattan distance is
admissible and consistent. Euclidean and Chebyshev distances are also
admissible because they never exceed Manhattan for the same displacement.
Chebyshev is smaller than Manhattan when both row and column differ, so it
usually prunes less. The zero heuristic makes A* behave like Dijkstra.

### Why A* can still expand everything

If many paths have the same `f = g + h`, A* may expand most of them before the
goal is finalised. On an open grid from corner to corner, every monotone path is
a shortest path, so the heuristic does not discriminate. Perfect mazes and
weighted fields create more variation and give the heuristic room to work.

## Connectivity algorithms

### Flood fill

`reachable_from(origin)` is a BFS/DFS over passable cells. It is used to:

- check solvability
- keep random obstacle mazes connected
- verify that a generated maze is connected

### Union-find

Kruskal's generator adds edges in random order and uses union-find to detect
cycles. An edge is kept only when its endpoints are in different components.
After `V - 1` successful unions, the spanning tree is complete.

## Graph metrics in the app

| Metric | Graph interpretation |
|---|---|
| Expanded | vertices removed from the frontier |
| Discovered | vertices inserted into the frontier at least once |
| Max frontier | maximum size of the frontier set |
| Path length | number of edges in the returned path |
| Path cost | sum of entered vertex weights |
| Success | whether the goal is in the same connected component |

## Exercises

1. Draw the grid graph for a 3×3 maze with a wall between the centre and its
   northern neighbour. Count vertices and edges.
2. Prove that a connected graph with `V` vertices and `V - 1` edges is a tree.
3. Construct a weighted graph where BFS finds a shorter path but Dijkstra finds
   a cheaper one.
4. Find a heuristic that is admissible but not consistent on a weighted grid.
5. Explain why a perfect maze has no cycles but can still have dead ends.

## Further reading

- [Pathfinding](PATHFINDING.md) for algorithm details.
- [Algorithms](ALGORITHMS.md) for pseudocode and complexity.
- [Data structures](DATA_STRUCTURES.md) for queues, heaps, and union-find.
