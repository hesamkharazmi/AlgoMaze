# Time complexity

Big-O notation is the language we use to describe how running time grows. It is
powerful, easy to misread, and frequently oversold. This guide explains the
notation, applies it to AlgoMaze's algorithms, and shows how measured data can
support or contradict a theoretical claim.

## The three bounds

For functions `f(n)` and `g(n)`:

- `f(n) = O(g(n))` means `f` grows **no faster than** `g` asymptotically. There
  exist constants `c > 0` and `n₀` such that `f(n) ≤ c · g(n)` for all
  `n ≥ n₀`.
- `f(n) = Ω(g(n))` means `f` grows **at least as fast as** `g`.
- `f(n) = Θ(g(n))` means both: `f` grows at the same rate as `g`, up to constant
  factors.

```text
O: upper bound
Ω: lower bound
Θ: tight bound
```

People often say "O" when they mean "Θ". For example, saying "merge sort is
O(n²)" is technically true (it never grows faster than `n²`), but it is
misleading. "Merge sort is Θ(n log n)" is the useful statement.

## Growth table

Assume one unit of work per operation and ignore constants.

| Complexity | n = 10 | n = 100 | n = 1,000 | n = 10,000 |
|---|---:|---:|---:|---:|
| `O(1)` | 1 | 1 | 1 | 1 |
| `O(log n)` | ~3 | ~7 | ~10 | ~13 |
| `O(n)` | 10 | 100 | 1,000 | 10,000 |
| `O(n log n)` | ~33 | ~664 | ~9,966 | ~132,877 |
| `O(n²)` | 100 | 10,000 | 1,000,000 | 100,000,000 |
| `O(2ⁿ)` | 1,024 | astronomical | — | — |

The difference between `n log n` and `n²` is small at `n = 10` and enormous at
`n = 1,000`. Constants dominate small inputs; growth dominates large ones.

## Applying complexity to AlgoMaze

Let `V` be the number of passable cells and `E` the number of open passages. For
a grid, `E ≤ 4V`, so `O(V + E) = O(V)`.

### Maze generation

| Algorithm | Time | Space |
|---|---|---|
| DFS backtracker | `O(V)` | `O(V)` |
| Prim (list frontier) | `O(V + E)` | `O(V)` |
| Kruskal | `O(E α(V))` | `O(V)` |
| Random obstacles, guaranteed | `O(V²)` worst case | `O(V)` |
| Random obstacles, unrestricted | `O(V)` | `O(V)` |

The guaranteed obstacle generator can test reachability after every placement,
which is a full traversal in the worst case. This is acceptable for the sizes in
the app but would be slow for enormous grids. A smarter approach would maintain
connectivity incrementally.

### Pathfinding

| Algorithm | Time | Space | Optimal? |
|---|---|---|---|
| BFS | `O(V + E)` | `O(V)` | Fewest moves |
| DFS | `O(V + E)` | `O(V)` | No |
| Dijkstra | `O((V + E) log V)` | `O(V)` | Lowest cost |
| A* | `O((V + E) log V)` worst case | `O(V)` | Lowest cost with admissible `h` |

A* can be much faster in practice because the heuristic reduces the number of
expanded vertices. Its worst-case bound is the same as Dijkstra's.

### Sorting

| Algorithm | Best | Average | Worst | Space | Stable |
|---|---|---|---|---|---|
| Bubble | `O(n)` | `O(n²)` | `O(n²)` | `O(1)` | Yes |
| Insertion | `O(n)` | `O(n²)` | `O(n²)` | `O(1)` | Yes |
| Selection | `O(n²)` | `O(n²)` | `O(n²)` | `O(1)` | No |
| Merge | `O(n log n)` | `O(n log n)` | `O(n log n)` | `O(n)` | Yes |
| Quick | `O(n log n)` | `O(n log n)` | `O(n²)` | `O(log n)` | No |

## Constants matter

Two algorithms with the same complexity can differ by a large constant factor.
BFS and Dijkstra are both `O(V)` on a grid in the sense that `E = O(V)`, but
Dijkstra maintains a heap and performs more work per step. On an unweighted
maze, BFS is the better choice.

Conversely, an algorithm with a worse asymptotic bound can win on small inputs.
Insertion sort is `O(n²)`, but for `n = 8` it often beats merge sort because it
has no allocation and a tight inner loop.

## Amortised complexity

Appending to a Python list is `O(1)` amortised. Occasionally the list must grow
and copy all elements, which is `O(n)`, but the cost spread over many appends is
constant. This is why BFS's queue operations are considered constant time.

Amortised analysis is not a guarantee for every individual operation. A single
append can be slow.

## Space complexity

Time is not the only resource.

- Merge sort uses `O(n)` extra memory for temporary arrays.
- Quick sort uses `O(log n)` stack space on average; AlgoMaze bounds it to
  `O(log n)` even in the worst case by recursing into the smaller side.
- Search algorithms store parents and distances, which is `O(V)`.
- Event recording adds memory proportional to the number of steps.

`tracemalloc` measures peak Python allocations, which is why the benchmark
reports memory separately.

## Worst case, average case, best case

- **Best case:** the most favorable input.
- **Worst case:** the least favorable input.
- **Average case:** expected over a distribution of inputs.

Bubble sort is `O(n)` best, `O(n²)` average and worst. Quick sort with a
last-element pivot is `O(n log n)` average but `O(n²)` on sorted input. Saying
"quicksort is `O(n log n)`" without qualification is incomplete.

## Empirical complexity

The benchmark measures runtime at several sizes. You can estimate growth by
comparing ratios:

```text
Doubling n:
  linear:       time roughly doubles
  n log n:      time slightly more than doubles
  quadratic:    time roughly quadruples
```

Real measurements are noisy. Cache effects, allocation, and Python overhead can
make a curve look unlike the theoretical class. Use multiple sizes and trials,
and prefer medians or minima when outliers are present.

### A sanity check

If `n` doubles from 256 to 512 and a sort's time goes from `t` to `4t`, that is
consistent with quadratic behavior. If it goes from `t` to about `2.2t`, that is
consistent with `n log n`. One data point is not enough; check the trend across
several sizes.

### What measurement cannot prove

A finite experiment cannot prove an asymptotic bound. It can only show behavior
on the tested range. A curve that looks linear for `n ≤ 1,000` may become
quadratic later. Theory and measurement are complementary:

- theory tells you what to expect and why
- measurement tells you what actually happens on real hardware

## Common fallacies

- **"O(1) is always fast."** A constant-time operation can still be expensive if
  the constant is huge.
- **"O(n²) is always slow."** For small `n`, it may be faster than an
  `O(n log n)` algorithm with allocation overhead.
- **"Big-O describes runtime."** It describes growth, not seconds. Hardware,
  language, and implementation matter.
- **"Average case is what always happens."** Average is over a distribution; an
  adversarial input can hit the worst case.
- **"Logarithms are all the same."** Base changes only a constant factor, so
  `log₂ n` and `ln n` have the same complexity. That does not mean their
  constants are equal.
- **"Recursion is slower."** Function call overhead matters, but recursion can
  also be clearer and use less code. Measure if it matters.

## Practical advice

1. Choose the right complexity class for the expected input size.
2. Measure before optimizing constants.
3. Prefer clear code until a profile shows a bottleneck.
4. Watch memory as carefully as time.
5. State the input model. Complexity on a grid is not the same as on an
   arbitrary graph.
6. Report the machine and the method when quoting measurements.

## Exercises

1. Derive the `O(n log n)` comparison bound for comparison sorts.
2. Explain why BFS is `O(V + E)` and not `O(V²)` when implemented with a deque.
3. Estimate the runtime ratio when `n` triples for linear, `n log n`, and
   quadratic algorithms.
4. Find an input where insertion sort beats merge sort at `n = 32`.
5. Explain why A* has the same worst-case complexity as Dijkstra but can be much
   faster in practice.
6. Look at the benchmark charts and identify one curve that matches theory and
   one that is distorted by constants or noise.
