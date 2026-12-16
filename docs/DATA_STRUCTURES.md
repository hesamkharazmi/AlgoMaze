# Data structures

Every algorithm in AlgoMaze is a story about choosing the right data structure.
This guide explains each one, its cost, and where the project uses it.

Notation: `n` is the number of elements, `V` the number of cells, `E` the number
of open passages.

## Arrays and lists

A Python `list` is a dynamic array of references. Indexing is `O(1)`, appending
is amortised `O(1)`, inserting or deleting in the middle is `O(n)`.

Used for:

- the maze grid (`list[list[Cell]]`)
- paths (`list[Position]`)
- recorded events
- sorting input and output

```python
values = [4, 1, 3]
values[1] = 9          # O(1)
values.append(2)       # amortised O(1)
values.insert(0, 7)    # O(n)
```

Sorting algorithms mutate a list in place (through the tracer) or copy into an
auxiliary list, depending on the algorithm.

## Tuples

A tuple is an immutable sequence. Positions are tuples `(row, col)`:

- hashable, so usable as dictionary keys and set members
- compact
- safe to share

```python
position = (3, 7)
row, col = position
parents[position] = (2, 7)
```

Never use a list as a dictionary key; lists are unhashable.

## Dictionaries

A hash table with average `O(1)` lookup, insertion, and deletion. Python
dictionaries preserve insertion order, but algorithms should not depend on that
unless it is documented.

Used for:

- `parents`: cell → predecessor, for path reconstruction
- `distance`: cell → best known cost
- `discover_index` / `visit_index`: cell → event index in replay
- grouping benchmark trials by their independent variables

```python
distances: dict[Position, int] = {start: 0}
if candidate < distances.get(neighbour, float("inf")):
    distances[neighbour] = candidate
```

`dict.get` avoids a `KeyError` when a key may be absent.

## Sets

A set is a hash table of unique values with average `O(1)` membership tests.

Used for:

- `visited` / `discovered` cells
- the selected algorithms in comparison mode
- the set of sorted indices in a sort frame

```python
visited: set[Position] = set()
if neighbour not in visited:
    visited.add(neighbour)
```

A set is the correct structure for "have I seen this before?". A list would make
the check `O(n)` and turn BFS into `O(V²)`.

## Deque

`collections.deque` is a double-ended queue backed by a doubly linked list of
blocks. Appending and popping at either end is `O(1)`.

BFS needs FIFO order:

```python
from collections import deque

queue = deque([start])
while queue:
    current = queue.popleft()
    ...
    queue.append(neighbour)
```

Using a list and `pop(0)` would shift every remaining element, which is `O(n)`
per removal and makes BFS quadratic.

DFS uses a stack. A list is fine because only the end is touched:

```python
stack = [start]
current = stack.pop()
stack.append(neighbour)
```

## Priority queues and heaps

A binary min-heap gives `O(log n)` push and pop and `O(1)` access to the
minimum. Python exposes one through `heapq`:

```python
import heapq

heap: list[tuple[float, Position]] = [(0, start)]
cost, current = heapq.heappop(heap)
heapq.heappush(heap, (new_cost, neighbour))
```

Dijkstra orders by accumulated cost. A* orders by `cost + heuristic`.

### Lazy deletion

Python's `heapq` has no decrease-key operation. AlgoMaze uses **lazy deletion**:
push a new entry when a better cost is found, and skip stale entries when they
are popped.

```python
cost, current = heapq.heappop(heap)
if cost > distance.get(current, inf):
    continue  # stale entry
```

This keeps the heap simple at the cost of storing duplicates. The heap can grow
to `O(E)` entries.

### Tie-breaking

Tuples compare lexicographically. If two entries have the same priority, Python
compares their positions. This is deterministic and avoids the "unorderable
types" error that occurs when priorities tie and the second element is not
comparable.

## Disjoint-set (union-find)

Kruskal's algorithm needs to know whether two cells are already in the same
connected component. A disjoint-set forest supports this efficiently.

```python
class UnionFind:
    def __init__(self, items):
        self.parent = {item: item for item in items}
        self.rank = {item: 0 for item in items}

    def find(self, item):
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]  # path compression
            item = self.parent[item]
        return item

    def union(self, a, b):
        root_a, root_b = self.find(a), self.find(b)
        if root_a == root_b:
            return False
        if self.rank[root_a] < self.rank[root_b]:
            root_a, root_b = root_b, root_a
        self.parent[root_b] = root_a
        if self.rank[root_a] == self.rank[root_b]:
            self.rank[root_a] += 1
        return True
```

- `find` follows parent links, compressing the path.
- `union` attaches the shorter tree under the taller one.
- With both optimisations, a sequence of `m` operations is `O(m α(n))`, where
  `α` is the inverse Ackermann function and is effectively a small constant.

Kruskal processes `E` edges, so the total is `O(E α(V))`.

## Matrices as grids

A grid is a special graph. The maze stores cells in row-major order:

```python
cells[row][col]
```

This gives `O(1)` access and good cache locality when scanning rows. The
trade-off is that sparse graphs with huge coordinate spaces would waste memory;
mazes are dense by nature, so a matrix is appropriate.

## Stacks and recursion

The call stack is a stack. Recursive algorithms use it implicitly:

- merge sort recurses on halves
- quick sort recurses on partitions
- recursive DFS generation would recurse on cells

Deep recursion can raise `RecursionError`. AlgoMaze uses an explicit stack for
maze generation and pathfinding. Merge sort and quick sort recurse on
`O(log n)` depth (quick sort uses smaller-side-first recursion to bound stack
depth), which is safe.

## Event logs

An event log is an append-only list of immutable records. It is a simple
structure with useful properties:

- replay is sequential and cache-friendly
- indexes can be built once for random access
- events can be filtered without mutating the source
- tests can assert on exact sequences

The cost is memory proportional to the number of steps. Benchmarks disable
recording for this reason.

## Checkpoints

`SortReplay` stores a full snapshot every 250 events. This is a time–space
trade-off:

- replaying from the start for every seek is `O(n)` per frame
- storing every frame is `O(n²)` memory
- checkpoints make seeking `O(250)` while using `O(n / 250)` snapshots

```text
events:       e0 e1 e2 ... e249 e250 ... e499 e500 ...
checkpoints:  C0                 C1            C2
```

To seek to event 430, restore checkpoint `C1` (event 250) and apply events
251–430.

## Choosing a structure: a checklist

1. What operations dominate? Lookup, insertion, deletion, or ordered access?
2. What is the required order? FIFO, LIFO, priority, or none?
3. How large can the data get? Does memory matter?
4. Do you need determinism? Avoid iteration over unordered sets when output
   order matters.
5. Is the structure built once or updated frequently?
6. Can a simpler structure meet the complexity budget?

Most performance bugs in algorithm code come from using a list where a set, a
deque, or a heap is required. The second most common is forgetting that Python's
`dict` and `set` are average-case, not worst-case, `O(1)`.

## Where each structure appears

| Structure | File | Purpose |
|---|---|---|
| `list[list[Cell]]` | `core/maze.py` | grid storage |
| `tuple[int, int]` | throughout | immutable positions |
| `dict` | `pathfinding/common.py` | parents and distances |
| `set` | `pathfinding/*.py` | visited and discovered |
| `deque` | `pathfinding/bfs.py` | FIFO frontier |
| `list` as stack | `pathfinding/dfs.py`, `generation/*.py` | LIFO frontier |
| `heapq` | `pathfinding/dijkstra.py`, `astar.py` | priority frontier |
| union-find | `generation/kruskal.py` | component tracking |
| `frozenset` | `visualization/trace.py` | immutable sorted indices |
| `list[Event]` | `core/events.py` | replay logs |
| checkpoint list | `visualization/trace.py` | fast seeking |
