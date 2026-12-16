# Pathfinding

Pathfinding answers a simple question: *how do I get from here to there?* The
interesting part is what "best" means and how much work each algorithm does to
find it.

## The problem

Given:

- a grid of passable and blocked cells
- four-directional movement
- a start cell and a goal cell
- optional weights on cells

Find a sequence of adjacent, passable cells from start to goal.

AlgoMaze models the start as free and charges the weight of every entered cell:

```text
cost(path) = sum(weight(cell) for cell in path[1:])
```

On an unweighted maze, every cell has weight 1, so cost equals the number of
moves.

## Frontier, discovered, visited

All four algorithms share a vocabulary:

| Term | Meaning |
|---|---|
| Frontier | cells that have been discovered but not yet processed |
| Discovered | cells ever inserted into the frontier |
| Visited / expanded | cells removed from the frontier and processed |
| Current | the cell being processed in the current event |

The frontier data structure determines the algorithm:

| Structure | Order | Algorithm |
|---|---|---|
| FIFO queue | first in, first out | BFS |
| LIFO stack | last in, first out | DFS |
| Min-heap by cost | cheapest first | Dijkstra |
| Min-heap by cost + heuristic | most promising first | A* |

## Breadth-first search

BFS explores in layers. It is the right choice when every move costs the same
and you want the fewest moves.

```text
queue = deque([start])
discovered = {start}
parents = {start: None}

while queue:
    current = queue.popleft()
    if current == goal:
        return reconstruct(parents, start, goal)
    for neighbour in passable_neighbours(current):
        if neighbour not in discovered:
            discovered.add(neighbour)
            parents[neighbour] = current
            queue.append(neighbour)

return no_path
```

### Properties

- Complete on finite graphs: yes.
- Optimal in moves: yes.
- Optimal in weighted cost: no.
- Time: `O(V + E)`.
- Space: `O(V)`.

### Common mistakes

- Using a list with `pop(0)` instead of a deque. This makes BFS quadratic.
- Marking a cell visited when it is popped instead of when it is discovered.
  Both can work, but the discovered-time version avoids duplicate queue entries.
- Forgetting to reconstruct the path. The search result must include the actual
  route, not just a boolean.

## Depth-first search

DFS follows one branch until it cannot continue, then backtracks.

```text
stack = [start]
discovered = {start}
parents = {start: None}

while stack:
    current = stack.pop()
    if current == goal:
        return reconstruct(parents, start, goal)
    for neighbour in passable_neighbours(current):
        if neighbour not in discovered:
            discovered.add(neighbour)
            parents[neighbour] = current
            stack.append(neighbour)

return no_path
```

### Properties

- Complete on finite graphs: yes.
- Optimal: no.
- Time: `O(V + E)`.
- Space: `O(V)` in the worst case.

### Why include a non-optimal algorithm?

Because "finds a path" and "finds the best path" are different guarantees. DFS
is often faster to reach *some* goal and can use less memory on deep graphs, but
the route may be dramatically longer. Seeing that in the comparison table is
more instructive than reading it in a table.

## Dijkstra's algorithm

Dijkstra expands the cell with the smallest known cost from the start.

```text
distance = {start: 0}
parents = {start: None}
heap = [(0, start)]

while heap:
    cost, current = heappop(heap)
    if cost > distance[current]:
        continue  # stale entry
    if current == goal:
        return reconstruct(parents, start, goal)
    for neighbour in passable_neighbours(current):
        candidate = cost + weight(neighbour)
        if candidate < distance.get(neighbour, INF):
            distance[neighbour] = candidate
            parents[neighbour] = current
            heappush(heap, (candidate, neighbour))

return no_path
```

### Properties

- Complete: yes.
- Optimal for non-negative weights: yes.
- Time: `O((V + E) log V)` with a binary heap.
- Space: `O(V)`.

### Stale entries

Python's `heapq` has no decrease-key. When a better distance is found, push a
new entry. Old entries remain in the heap and are skipped when popped:

```python
if cost > distance[current]:
    continue
```

This is simpler than maintaining an indexed heap and is fast in practice.

## A* search

A* is Dijkstra with a guess about the remaining distance:

```text
priority = cost_so_far + h(current, goal)
```

If `h` is admissible, the first time the goal is popped is an optimal path. If
`h` is also consistent, cells never need to be reopened.

### Heuristics on a four-directional grid

Let `dr = abs(row - goal_row)` and `dc = abs(col - goal_col)`.

| Name | Formula | Behavior |
|---|---|---|
| Manhattan | `dr + dc` | Exact lower bound for 4-direction movement |
| Euclidean | `sqrt(dr² + dc²)` | Smaller, less informed |
| Chebyshev | `max(dr, dc)` | Much smaller when both coordinates differ |
| Zero | `0` | No guidance; equivalent to Dijkstra |

All are admissible because each step costs at least 1. Manhattan is the natural
choice for this movement model; Euclidean and Chebyshev are included to show how
heuristic strength changes the expansion count.

### Where A* shines

- Perfect mazes with winding corridors: the heuristic focuses the search toward
  the goal.
- Weighted fields: the heuristic still underestimates, but it breaks ties.

### Where A* does not help

On an open grid with the goal at the opposite corner, every monotone path has
the same length. Manhattan `f` is constant along all shortest paths, so A* may
expand nearly every cell. The benchmark chart `astar_heuristic_expanded` shows
this honestly rather than claiming a universal speedup.

### Common mistakes

- Using a heuristic that overestimates. The result can be non-optimal.
- Forgetting the `g` term and using only the heuristic (greedy best-first). It
  is fast but not optimal.
- Comparing heuristic values against the wrong movement model. Manhattan is a
  poor fit for eight-direction movement; Chebyshev or octile distance is better.
- Reopening logic. With an inconsistent heuristic, a closed cell may need to be
  reopened. AlgoMaze's heuristics are consistent, so it does not reopen, but the
  code documents the assumption.

## Path reconstruction

All algorithms store `parents[child] = parent`. Starting at the goal and
following parents back to the start yields the path in reverse.

```python
path = []
current = goal
while current is not None:
    path.append(current)
    if current == start:
        break
    current = parents[current]
path.reverse()
```

Guard against a missing goal or a broken chain. A path that does not begin at
the start is invalid.

## Metrics and what they reveal

| Observation | Interpretation |
|---|---|
| BFS and Dijkstra find the same length on unweighted mazes | Expected: all weights are 1 |
| BFS has a lower cost than Dijkstra on a weighted maze | Impossible if Dijkstra is correct |
| Dijkstra has a lower cost but longer path than BFS | Expected: cheaper cells can require more moves |
| DFS has a much longer path | Expected: DFS is not optimal |
| A* expands fewer nodes than Dijkstra | The heuristic is pruning |
| A* expands the same number as Dijkstra | The heuristic provides no discrimination (e.g. open grid) |
| Expanded equals the reachable cell count | The goal was reached last or not at all |
| Success rate below 100% | Some instances are disconnected |

## Step-by-step replay

The interactive view records events:

- `DISCOVER`: a cell enters the frontier
- `UPDATE`: a better distance was found
- `VISIT`: a cell is processed
- `PATH`: a cell belongs to the final path
- `NO_PATH`: the search exhausted the reachable component
- `DONE`: the search finished

`SearchTraceView` maps each event index to the frontier, visited set, current
cell, path, and optional distance/priority values. The interface can step
forward, backward, jump to the end, or restart without re-running the search.

## Choosing an algorithm

| Goal | Algorithm |
|---|---|
| Fewest moves on an unweighted grid | BFS |
| Lowest cost with non-negative weights | Dijkstra |
| Lowest cost with a good heuristic | A* |
| Any path, low memory, simple code | DFS |
| Demonstrate non-optimality | DFS |
| Demonstrate moves versus cost | BFS versus Dijkstra |

## Exercises

1. Build a weighted maze where the shortest path in moves is not the cheapest.
2. Measure how many nodes A* expands with each heuristic on the same perfect
   maze. Explain the ordering.
3. Create an unreachable goal and describe the final frontier state.
4. Implement greedy best-first search and compare its path cost with A*.
5. Prove that Manhattan distance is admissible for four-directional movement
   with minimum step cost 1.
