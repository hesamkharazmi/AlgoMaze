# Sorting

Sorting is the most studied problem in introductory algorithms courses, and for
good reason: the trade-offs are visible, measurable, and genuinely matter.

## The problem

Given a sequence of values, produce a permutation in non-decreasing order.

AlgoMaze sorts lists of integers. It records enough information to replay every
comparison and mutation, and it counts operations with one definition shared by
all five algorithms.

## Counting rules

| Operation | Definition | Effect on counters |
|---|---|---|
| Comparison | One comparison of two elements | `comparisons += 1` |
| Swap | One exchange of two positions | `swaps += 1`, `writes += 2` |
| Write | One assignment into the array | `writes += 1` |

Why define both swaps and writes?

- A swap is a logical operation that moves two elements.
- A write is the physical cost of storing a value.
- Merge sort copies values from a temporary buffer, so it performs writes but
  no swaps.
- Selection sort performs few swaps but many comparisons.

Reporting only one number would hide these differences.

## Bubble sort

Compare adjacent pairs and swap when out of order. After each pass, the largest
remaining element is in place.

```text
for end from n-1 down to 1:
    swapped = false
    for i from 0 to end-1:
        if a[i] > a[i+1]:
            swap(a, i, i+1)
            swapped = true
    if not swapped:
        stop
```

Example: `[4, 2, 7, 1]`

```text
pass 1: [2, 4, 1, 7]
pass 2: [2, 1, 4, 7]
pass 3: [1, 2, 4, 7]
```

- Best: `O(n)` comparisons and no swaps on sorted input (early exit).
- Average/worst: `O(n²)`.
- Space: `O(1)`.
- Stable: yes (equal elements are not swapped).
- In-place: yes.

Bubble sort is a teaching algorithm. Its value here is that its behavior on
sorted input is easy to see and its comparison count is predictable.

## Insertion sort

Maintain a sorted prefix. Take the next element and shift larger elements right
until it fits.

```text
for i from 1 to n-1:
    key = a[i]
    j = i - 1
    while j >= 0 and a[j] > key:
        a[j+1] = a[j]
        j -= 1
    a[j+1] = key
```

Example: `[3, 1, 4, 2]`

```text
i=1: [1, 3, 4, 2]
i=2: [1, 3, 4, 2]
i=3: [1, 2, 3, 4]
```

- Best: `O(n)` on sorted input.
- Average/worst: `O(n²)`.
- Space: `O(1)`.
- Stable: yes.
- In-place: yes.
- Adaptive: excellent for nearly sorted data.

Insertion sort is not a toy. Many standard libraries use it for small subarrays
inside quicksort or merge sort because its constant factors are small.

## Selection sort

Find the minimum of the unsorted suffix and swap it into the next position.

```text
for i from 0 to n-2:
    minimum = i
    for j from i+1 to n-1:
        if a[j] < a[minimum]:
            minimum = j
    if minimum != i:
        swap(a, i, minimum)
```

Example: `[5, 2, 4, 1]`

```text
i=0: [1, 2, 4, 5]
i=1: [1, 2, 4, 5]
i=2: [1, 2, 4, 5]
```

- Comparisons: exactly `n(n-1)/2` in every case.
- Swaps: at most `n-1`.
- Time: `O(n²)`.
- Space: `O(1)`.
- Stable: no.
- In-place: yes.

Selection sort is useful when writes are expensive and comparisons are cheap,
because it minimises the number of swaps.

## Merge sort

Split the array in half, sort each half recursively, then merge the two sorted
halves.

```text
merge_sort(a, low, high):
    if low >= high: return
    mid = (low + high) / 2
    merge_sort(a, low, mid)
    merge_sort(a, mid+1, high)
    merge(a, low, mid, high)
```

Merging:

```text
left = copy of a[low..mid]
right = copy of a[mid+1..high]
i = j = 0
for k from low to high:
    if i == len(left): a[k] = right[j++]
    elif j == len(right): a[k] = left[i++]
    elif left[i] <= right[j]: a[k] = left[i++]
    else: a[k] = right[j++]
```

- Time: `O(n log n)` in all cases.
- Space: `O(n)` auxiliary.
- Stable: yes, if the merge takes the left element when equal.
- In-place: no.
- Counters: many writes, no swaps.

Merge sort's predictability is its strength. It does not degrade on sorted or
reverse input, and it is stable. The cost is the extra memory.

## Quick sort

Choose a pivot, partition the array so smaller elements are on the left and
larger on the right, then sort both sides.

AlgoMaze uses the Lomuto scheme with the last element as pivot:

```text
partition(a, low, high):
    pivot = a[high]
    boundary = low
    for scan from low to high-1:
        if a[scan] < pivot:
            swap(a, boundary, scan)
            boundary += 1
    swap(a, boundary, high)
    return boundary
```

- Average: `O(n log n)`.
- Worst: `O(n²)` when the pivot is consistently extreme (sorted or reverse
  input with a last-element pivot).
- Space: `O(log n)` stack on average.
- Stable: no.
- In-place: yes.

### Recursion depth

Naive quicksort can recurse `O(n)` deep in the worst case. AlgoMaze recurses into
the smaller side and loops on the larger side:

```text
while low < high:
    pivot = partition(a, low, high)
    if pivot - low < high - pivot:
        quick_sort(a, low, pivot - 1)
        low = pivot + 1
    else:
        quick_sort(a, pivot + 1, high)
        high = pivot - 1
```

This bounds stack depth to `O(log n)` even though the worst-case time remains
`O(n²)`. It is a good example of separating time complexity from space
complexity.

### Randomised pivots

Production quicksort usually chooses a random pivot or median-of-three to avoid
adversarial inputs. AlgoMaze keeps the simple last-element rule because it makes
the worst case reproducible and demonstrates why pivot choice matters.

## Stability

A sort is stable if equal elements retain their original relative order. This
matters when sorting records by one key after sorting by another.

To see stability, imagine sorting pairs by the first value:

```text
input:  (1, "a"), (2, "b"), (1, "c")
stable: (1, "a"), (1, "c"), (2, "b")
unstable: (1, "c"), (1, "a"), (2, "b")
```

Bubble, insertion, and merge sort are stable. Selection and quick sort are not.
AlgoMaze sorts integers, where stability is invisible, but the property is
explained in the Learning Center because it matters in real code.

## Adaptivity

An adaptive sort does less work on partially sorted input.

| Algorithm | Sorted input | Reverse input | Nearly sorted |
|---|---|---|---|
| Bubble | `O(n)` | `O(n²)` | close to `O(n)` |
| Insertion | `O(n)` | `O(n²)` | close to `O(n)` |
| Selection | `O(n²)` | `O(n²)` | `O(n²)` |
| Merge | `O(n log n)` | `O(n log n)` | `O(n log n)` |
| Quick (last pivot) | `O(n²)` | `O(n²)` | depends on disorder |

The visualizer and benchmark include these distributions so the differences are
measurable rather than asserted.

## In-place versus out-of-place

- In-place: uses `O(1)` or `O(log n)` extra memory (excluding the input).
- Out-of-place: allocates memory proportional to the input.

Bubble, insertion, selection, and quick sort are in-place. Merge sort allocates
`O(n)` for temporary arrays. In a memory-constrained environment, that matters.

## Comparison lower bound

Any comparison-based sort needs at least `Ω(n log n)` comparisons in the worst
case. There are `n!` possible permutations and each comparison has two outcomes,
so a decision tree needs at least `log2(n!) = Θ(n log n)` leaves.

This does not mean every `O(n log n)` sort is equally fast. Constant factors,
memory access patterns, and adaptivity matter. It also does not apply to
non-comparison sorts such as counting sort or radix sort, which are outside this
project.

## What the visualizer shows

`SortReplay` reconstructs a frame from events:

- bar heights: current array values
- active indices: the pair being compared or written
- pivot: the current quick-sort pivot
- range: the subarray being processed
- sorted set: indices already in final position
- counters: comparisons, swaps, writes

Because events are recorded, the visualizer can step backward. It does not undo
operations by guessing; it restores a checkpoint and replays forward.

## Common mistakes

- **Assuming merge sort swaps.** It copies. The counter that matters is writes.
- **Assuming selection sort is stable.** It is not, because a long-distance swap
  can jump an equal element over another.
- **Assuming quicksort is always `O(n log n)`.** The worst case is real,
  especially with a bad pivot rule.
- **Ignoring the cost of comparisons.** Comparing strings or objects can be much
  more expensive than comparing integers.
- **Benchmarking with tiny arrays.** Constant factors and interpreter overhead
  dominate; growth is hard to see.
- **Forgetting that `sorted()` in Python is Timsort.** The project implements its
  own algorithms precisely so the comparison is not hidden behind a library.

## Exercises

1. Sort `[3, 1, 4, 1, 5, 9, 2, 6]` by hand with each algorithm and count
   comparisons.
2. Explain why bubble sort performs `n - 1` comparisons on sorted input.
3. Construct an input where selection sort performs zero swaps.
4. Show why quick sort's last-element pivot is bad for sorted input.
5. Modify merge sort to sort in descending order and verify stability.
6. Design a distribution where insertion sort beats merge sort despite the
   asymptotic difference.
