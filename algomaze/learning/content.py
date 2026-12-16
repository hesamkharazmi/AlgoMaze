"""Educational content for the in-app Algorithm Learning Center.

The content is plain data so it can be rendered by the Pygame UI and reused
by documentation tooling.  Complexity claims describe the exact variants that
AlgoMaze implements.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Block:
    kind: str
    text: str = ""
    items: tuple[str, ...] = ()
    headers: tuple[str, ...] = ()
    rows: tuple[tuple[str, ...], ...] = ()
    label: str = ""


@dataclass(frozen=True, slots=True)
class Article:
    key: str
    title: str
    category: str
    summary: str
    blocks: tuple[Block, ...] = field(default_factory=tuple)


def _p(text: str) -> Block:
    return Block("p", text=text)


def _h2(text: str) -> Block:
    return Block("h2", text=text)


def _h3(text: str) -> Block:
    return Block("h3", text=text)


def _bullets(*items: str) -> Block:
    return Block("bullets", items=tuple(items))


def _code(text: str) -> Block:
    return Block("code", text=text.strip("\n"))


def _callout(text: str, label: str = "Key takeaway") -> Block:
    return Block("callout", text=text, label=label)


def _table(headers: tuple[str, ...], rows: tuple[tuple[str, ...], ...]) -> Block:
    return Block("table", headers=headers, rows=rows)


def _algorithm_article(
    key: str,
    title: str,
    category: str,
    summary: str,
    intro: str,
    example: str,
    pseudocode: str,
    structures: str,
    best: str,
    average: str,
    worst: str,
    space: str,
    advantages: tuple[str, ...],
    limitations: tuple[str, ...],
    use_cases: tuple[str, ...],
    mistakes: tuple[str, ...],
    takeaway: str,
) -> Article:
    blocks = (
        _h2("Plain-English explanation"),
        _p(intro),
        _h3("Intuitive example"),
        _p(example),
        _h3("Pseudocode"),
        _code(pseudocode),
        _h3("Data structures used"),
        _p(structures),
        _h3("Complexity"),
        _table(
            ("Case", "Time", "Space"),
            (
                ("Best", best, space),
                ("Average", average, space),
                ("Worst", worst, space),
            ),
        ),
        _h3("Advantages"),
        _bullets(*advantages),
        _h3("Limitations"),
        _bullets(*limitations),
        _h3("Appropriate use cases"),
        _bullets(*use_cases),
        _h3("Common implementation mistakes"),
        _bullets(*mistakes),
        _callout(takeaway),
    )
    return Article(key, title, category, summary, blocks)


ARTICLES: dict[str, Article] = {}


def _register(article: Article) -> None:
    ARTICLES[article.key] = article


# ---------------------------------------------------------------------------
# Pathfinding
# ---------------------------------------------------------------------------
_register(
    _algorithm_article(
        "bfs",
        "Breadth-First Search",
        "Pathfinding",
        "Explores a graph level by level with a FIFO queue.",
        "Breadth-first search starts at the source and visits every neighbour "
        "one step away, then every cell two steps away, and so on. Because it "
        "finishes an entire distance layer before moving deeper, the first time "
        "it reaches the destination it has used the fewest possible moves. It "
        "does not look at cell weights, so it minimises move count rather than "
        "weighted cost.",
        "Imagine dropping a stone into water: the ripple expands evenly in all "
        "directions. In a maze, BFS marks all cells at distance 1, then all "
        "cells at distance 2, until the destination is reached. On an open grid "
        "this looks like a diamond-shaped wavefront.",
        """
queue = empty FIFO queue
visited = {start}
predecessor[start] = none
queue.push(start)

while queue is not empty:
    current = queue.pop_left()
    if current == goal:
        return rebuild_path(predecessor, goal)

    for neighbour in open_neighbours(current):
        if neighbour not in visited:
            visited.add(neighbour)
            predecessor[neighbour] = current
            queue.push(neighbour)

return no_path
""",
        "A queue (FIFO) stores the frontier. A set stores discovered cells and "
        "a dictionary stores predecessor links for path reconstruction.",
        "O(V + E)",
        "O(V + E)",
        "O(V + E)",
        "O(V)",
        (
            "Complete on finite graphs: it finds a path whenever one exists.",
            "Optimal for unweighted graphs (fewest moves).",
            "Simple to implement and reason about.",
            "The visited wave is easy to visualise and teach.",
        ),
        (
            "Ignores weights, so it can return a cheap-in-moves but expensive path.",
            "Can explore many nodes before reaching a distant goal.",
            "Stores the whole frontier and visited set in memory.",
        ),
        (
            "Shortest number of steps in unweighted grids.",
            "Social-network degrees of separation.",
            "Flood-fill and reachability checks.",
        ),
        (
            "Using a list with pop(0), which is O(n); use collections.deque.",
            "Marking cells visited on dequeue instead of enqueue, causing duplicates.",
            "Claiming BFS minimises cost on weighted graphs.",
            "Forgetting to handle start == goal.",
        ),
        "BFS answers 'what is the fewest number of moves?' but not 'what is the "
        "cheapest route when moves have different prices?'.",
    )
)

_register(
    _algorithm_article(
        "dfs",
        "Depth-First Search",
        "Pathfinding",
        "Follows one branch as far as possible before backtracking.",
        "Depth-first search puts the start cell on a stack, then repeatedly "
        "takes the most recently added cell and pushes its unvisited "
        "neighbours. This dives down a single corridor until it hits a dead "
        "end, then backs up to the most recent junction. It is complete on a "
        "finite graph but makes no promise about path quality.",
        "Think of exploring a cave with a rope. You keep walking forward and "
        "unrolling the rope; when the tunnel ends you follow the rope back to "
        "the last fork. In a perfect maze, DFS often finds a long, winding "
        "route rather than the shortest one.",
        """
stack = [start]
visited = {start}
predecessor[start] = none

while stack is not empty:
    current = stack.pop()
    if current == goal:
        return rebuild_path(predecessor, goal)

    for neighbour in reverse(open_neighbours(current)):
        if neighbour not in visited:
            visited.add(neighbour)
            predecessor[neighbour] = current
            stack.push(neighbour)

return no_path
""",
        "A stack (LIFO) is the frontier. Sets and dictionaries track discovery "
        "and predecessors. The same stack idea generates mazes by backtracking.",
        "O(V + E)",
        "O(V + E)",
        "O(V + E)",
        "O(V)",
        (
            "Very low memory overhead compared with best-first search on wide graphs.",
            "Natural for exhaustive exploration, cycle detection, and topological sorting.",
            "Often reaches deep goals quickly when the branch order is lucky.",
        ),
        (
            "Does not guarantee a shortest path, in moves or in cost.",
            "Can explore a huge branch before trying a much better one.",
            "Recursive implementations can exceed Python's recursion limit.",
        ),
        (
            "Maze and puzzle exploration where any path is acceptable.",
            "Connected-component labelling and cycle detection.",
            "Backtracking problems such as Sudoku or N-Queens.",
        ),
        (
            "Assuming DFS returns the shortest path.",
            "Using recursion on large grids without raising the limit or using a stack.",
            "Marking a node visited only after popping, which can duplicate work.",
        ),
        "DFS is about reachability and structure, not optimality. Use it when "
        "any valid path is enough or when you need exhaustive exploration.",
    )
)

_register(
    _algorithm_article(
        "dijkstra",
        "Dijkstra's Algorithm",
        "Pathfinding",
        "Grows the cheapest-known region using a priority queue.",
        "Dijkstra's algorithm keeps the best known cost from the start to every "
        "cell. It repeatedly finalises the unfinalised cell with the smallest "
        "tentative cost, then relaxes its neighbours. With strictly positive "
        "edge costs, once a cell is popped from the priority queue its cost can "
        "never improve, so it is safe to finalise. AlgoMaze charges the weight "
        "of the cell being entered.",
        "Imagine delivering parcels where each road has a toll. You always "
        "expand the cheapest delivery route found so far. A toll-free road may "
        "be longer in steps but cheaper overall; Dijkstra finds the cheapest "
        "total toll, which is why it can disagree with BFS on weighted mazes.",
        """
distance[start] = 0
predecessor[start] = none
heap.push((0, start))
finalised = empty set

while heap is not empty:
    current_cost, current = heap.pop_min()
    if current in finalised: continue
    finalised.add(current)

    if current == goal:
        return rebuild_path(predecessor, goal)

    for neighbour in open_neighbours(current):
        candidate = current_cost + enter_cost(neighbour)
        if candidate < distance[neighbour]:
            distance[neighbour] = candidate
            predecessor[neighbour] = current
            heap.push((candidate, neighbour))

return no_path
""",
        "A binary min-heap is the priority queue. Dictionaries hold tentative "
        "distances and predecessors; a set holds finalised cells. Stale heap "
        "entries are skipped.",
        "O((V + E) log V)",
        "O((V + E) log V)",
        "O((V + E) log V)",
        "O(V)",
        (
            "Guarantees a minimum-cost path when all edge costs are positive.",
            "Works on weighted graphs, unlike BFS.",
            "The distance table is useful beyond the final path.",
        ),
        (
            "Does not handle negative edge weights (use Bellman-Ford instead).",
            "Can explore almost the whole graph when the goal is far away.",
            "Requires a priority queue for good performance; list scans are O(V²).",
        ),
        (
            "Road networks, transit routing, and network latency.",
            "Any grid where entering a cell has a non-uniform cost.",
            "Situations where the cheapest route matters more than the fewest steps.",
        ),
        (
            "Finalising a node when it is pushed instead of when it is popped.",
            "Forgetting to skip stale heap entries.",
            "Using Dijkstra with negative weights.",
            "Confusing path length (moves) with path cost (sum of weights).",
        ),
        "Dijkstra is BFS with a cost-aware priority queue. Positive weights are "
        "the key assumption.",
    )
)

_register(
    _algorithm_article(
        "astar",
        "A* Search",
        "Pathfinding",
        "Dijkstra guided by an estimate of the remaining distance.",
        "A* orders the frontier by f(n) = g(n) + h(n), where g is the known cost "
        "from the start and h estimates the remaining cost to the goal. With an "
        "admissible heuristic, h never overestimates, so A* still finds an "
        "optimal path. A consistent heuristic also guarantees that no node needs "
        "to be reopened. The zero heuristic turns A* into Dijkstra's algorithm.",
        "If you are driving to a city, you prefer roads that head roughly "
        "toward it. The heuristic is that intuition. Manhattan distance is a "
        "good guide for four-directional movement; Euclidean distance is more "
        "optimistic; Chebyshev is even smaller; zero removes the guidance "
        "entirely.",
        """
g[start] = 0
f[start] = heuristic(start, goal)
predecessor[start] = none
heap.push((f[start], start))
finalised = empty set

while heap is not empty:
    current = heap.pop_min()
    if current in finalised: continue
    finalised.add(current)

    if current == goal:
        return rebuild_path(predecessor, goal)

    for neighbour in open_neighbours(current):
        candidate = g[current] + enter_cost(neighbour)
        if candidate < g[neighbour]:
            g[neighbour] = candidate
            predecessor[neighbour] = current
            heap.push((candidate + heuristic(neighbour, goal), neighbour))

return no_path
""",
        "A binary min-heap keyed by f-score, plus dictionaries for g-scores and "
        "predecessors. A tie-breaking counter keeps equal priorities stable.",
        "O(E log V) with a perfect heuristic",
        "O(E log V) typical",
        "O(E log V) worst (heuristic-dependent)",
        "O(V)",
        (
            "Usually expands far fewer nodes than Dijkstra.",
            "Optimal with an admissible heuristic.",
            "Heuristics are modular and can be compared empirically.",
        ),
        (
            "A non-admissible heuristic can return a non-optimal path.",
            "Performance depends heavily on heuristic quality.",
            "The heuristic must respect the movement and cost model.",
        ),
        (
            "Grid pathfinding in games and robotics.",
            "Route planning with a reliable distance estimate.",
            "Anywhere Dijkstra is too slow but a lower bound is available.",
        ),
        (
            "Using Manhattan distance for eight-directional movement without scaling.",
            "Forgetting to add the cost of entering a cell to g.",
            "Using an inadmissible heuristic and still claiming optimality.",
            "Comparing A* runs with different heuristics as if they were the same algorithm.",
        ),
        "A* is only as good as its heuristic, and only as correct as its "
        "admissibility. Always state the movement and cost assumptions.",
    )
)

# ---------------------------------------------------------------------------
# Maze generation
# ---------------------------------------------------------------------------
_register(
    _algorithm_article(
        "maze_dfs",
        "Recursive Backtracking",
        "Maze Generation",
        "Carves a perfect maze by walking randomly and backtracking at dead ends.",
        "Recursive backtracking is depth-first search over the grid of cells. "
        "Start with every wall intact. Move to a random unvisited neighbour, "
        "remove the wall between the two cells, and continue. When there are no "
        "unvisited neighbours, step back along the stack. The result is a "
        "perfect maze: every cell is reachable and there is exactly one path "
        "between any two cells.",
        "Picture a gardener with a hedge maze. They walk forward, cutting a "
        "passage, and only turn back when a hedge blocks every direction. The "
        "stack is the trail of breadcrumbs back to the last junction.",
        """
stack = [start]
visited = {start}

while stack is not empty:
    current = stack.top()
    candidates = unvisited_neighbours(current)

    if candidates is empty:
        stack.pop()
    else:
        neighbour = random_choice(candidates)
        carve(current, neighbour)
        visited.add(neighbour)
        stack.push(neighbour)
""",
        "An explicit stack avoids recursion limits. A visited set prevents "
        "revisiting cells. The maze itself is the output data structure.",
        "O(V)",
        "O(V)",
        "O(V)",
        "O(V)",
        (
            "Produces perfect mazes with long, winding corridors.",
            "Simple to implement iteratively.",
            "Every cell is connected by construction.",
        ),
        (
            "Low junction density makes some mazes feel like one long tunnel.",
            "Not uniform over all perfect mazes.",
        ),
        ("Classic adventure mazes and puzzle levels.", "Teaching graph traversal and backtracking."),
        (
            "Recursing without a limit on a 101×101 maze.",
            "Forgetting to remove the wall on both cells.",
            "Choosing from all neighbours instead of unvisited neighbours.",
        ),
        "The generation stack and the pathfinding stack are the same idea: "
        "last in, first out.",
    )
)

_register(
    _algorithm_article(
        "maze_prims",
        "Randomised Prim's Algorithm",
        "Maze Generation",
        "Grows a perfect maze from a seed by adding random frontier walls.",
        "Prim's algorithm starts with one visited cell. The walls on the edge of "
        "the visited region form a frontier. Pick a random frontier wall, carve "
        "into the unvisited cell behind it, and add that cell's walls to the "
        "frontier. The tree grows outward in a bushy shape, producing many short "
        "branches and dead ends.",
        "Imagine a crystal growing from a seed: new material appears all around "
        "the edge, not just at the tip. The maze expands from many boundary "
        "points at once.",
        """
visited = {start}
frontier = walls_around(start)

while frontier is not empty:
    wall = random_choice(frontier)
    source, target = endpoints(wall)
    if target in visited:
        continue
    carve(source, target)
    visited.add(target)
    frontier.add(walls_around(target))
""",
        "A list or set of frontier walls. A visited set. The maze stores the "
        "carved passages.",
        "O(V)",
        "O(V)",
        "O(V)",
        "O(V)",
        (
            "Perfect and fully connected by construction.",
            "Produces more branching and shorter dead ends than backtracking.",
            "Easy to animate as a growing region.",
        ),
        (
            "Less uniform than Kruskal's algorithm over all spanning trees.",
            "Requires careful duplicate handling in the frontier.",
        ),
        ("Mazes with many junctions and choices.", "Procedural level generation."),
        (
            "Adding walls whose target is already visited.",
            "Carving before checking whether the target is in the tree.",
        ),
        "Prim's grows one region outward; Kruskal's joins many regions together.",
    )
)

_register(
    _algorithm_article(
        "maze_kruskal",
        "Randomised Kruskal's Algorithm",
        "Maze Generation",
        "Joins random walls whose cells are in different components.",
        "Kruskal's algorithm treats every cell as its own component. Shuffle all "
        "internal walls, then process them one by one: if the two cells belong "
        "to different components, remove the wall and merge the components. If "
        "they are already connected, removing the wall would create a cycle, so "
        "skip it. The result is a uniformly random spanning tree of the grid.",
        "Imagine many small villages connected by potential roads. You build "
        "the cheapest available road only when it joins two previously separate "
        "groups. The final road network connects every village without loops.",
        """
sets = disjoint_set(every cell)
walls = shuffled(internal_walls)

for wall in walls:
    a, b = endpoints(wall)
    if sets.find(a) != sets.find(b):
        sets.union(a, b)
        carve(a, b)
""",
        "Union-find (disjoint set) with path compression and union by rank. A "
        "shuffled edge list.",
        "O(E α(V))",
        "O(E α(V))",
        "O(E α(V))",
        "O(V + E)",
        (
            "Produces a perfect maze with a more uniform structure.",
            "Union-find is nearly constant time per operation.",
            "Naturally avoids cycles.",
        ),
        (
            "Needs to store and shuffle every edge.",
            "Slightly more complex than backtracking.",
        ),
        ("Mazes with balanced texture.", "Teaching minimum spanning trees and union-find."),
        (
            "Forgetting path compression or union by rank.",
            "Carving an edge whose endpoints are already connected.",
        ),
        "A perfect maze is a spanning tree. Kruskal's builds it by joining "
        "components; Prim's grows one component.",
    )
)

_register(
    Article(
        "maze_obstacles",
        "Random Obstacle Mazes",
        "Maze Generation",
        "Scatter blocked cells on an open grid, with optional solvability.",
        (
            _h2("What it does"),
            _p(
                "Random obstacle generation starts from a fully open grid and "
                "blocks a fraction of cells. This is not a perfect maze: the "
                "open space usually contains cycles, and some areas may be "
                "disconnected. It is useful for comparing algorithms under "
                "different densities, because the structure is not constrained "
                "to a single corridor."
            ),
            _h2("Guaranteed-solvable mode"),
            _p(
                "When guaranteed-solvable mode is on, each candidate obstacle is "
                "placed tentatively. AlgoMaze checks whether the destination is "
                "still reachable from the start; if not, the obstacle is removed. "
                "The final density can therefore be slightly below the requested "
                "value. The maze remains connected between start and destination, "
                "but other regions may still be disconnected."
            ),
            _h2("Unrestricted mode"),
            _p(
                "When the guarantee is off, obstacles are placed without a "
                "connectivity check. The destination may be unreachable, which is "
                "a valid experimental condition. Algorithms must report failure "
                "rather than crash or invent a path."
            ),
            _h3("Why density matters"),
            _p(
                "Low density leaves many alternative routes, so BFS and A* find "
                "short paths and explore broadly. High density creates narrow "
                "corridors and bottlenecks, which can make DFS wander and force "
                "Dijkstra to expand a large portion of the reachable area. At very "
                "high density the goal may be walled off entirely."
            ),
            _callout(
                "A solvable maze is not necessarily connected. Guaranteed "
                "solvability only promises that a route from start to goal exists."
            ),
        ),
    )
)

_register(
    Article(
        "perfect_mazes",
        "Perfect Mazes vs Mazes with Cycles",
        "Maze Generation",
        "Why 'perfect' is a precise graph property, not a quality judgement.",
        (
            _h2("Definition"),
            _p(
                "A perfect maze is connected and acyclic. In graph terms it is a "
                "spanning tree over the passable cells: exactly one simple path "
                "connects any pair of cells. 'Perfect' does not mean fun, "
                "beautiful, or difficult; it is a structural guarantee."
            ),
            _h3("Counting passages"),
            _p(
                "For a fully passable grid with V cells, a perfect maze has exactly "
                "V − 1 open internal passages. More passages imply at least one "
                "cycle; fewer passages imply the maze is disconnected. AlgoMaze "
                "checks both connectivity and the passage count when reporting "
                "whether a maze is perfect."
            ),
            _h2("Cycles"),
            _p(
                "A cycle gives multiple routes between two cells. This can make a "
                "maze more interesting for navigation and gives pathfinding "
                "algorithms real choices. Random obstacle fields usually contain "
                "cycles even when they are solvable."
            ),
            _h2("Disconnected regions"),
            _p(
                "Obstacles can create isolated pockets. If the start and goal are "
                "in different components, no algorithm can succeed. The correct "
                "behaviour is to report 'no path found' and still show which cells "
                "were explored. Comparing only successful runs would hide this "
                "outcome and bias benchmark results."
            ),
            _callout(
                "Perfect = connected + acyclic. Solvable = start and goal are in "
                "the same connected component."
            ),
        ),
    )
)

# ---------------------------------------------------------------------------
# Sorting
# ---------------------------------------------------------------------------
_register(
    _algorithm_article(
        "bubble",
        "Bubble Sort",
        "Sorting",
        "Repeatedly swaps adjacent out-of-order pairs.",
        "Bubble sort walks through the array comparing each adjacent pair. If "
        "the left value is larger, it swaps them. After one pass, the largest "
        "remaining value has 'bubbled' to the end. Repeating this for shorter "
        "suffixes sorts the array. With an early-exit flag, an already sorted "
        "array needs only one pass.",
        "Compare people in a line by height, swapping neighbours until the "
        "tallest person reaches the end. Then repeat for the rest of the line.",
        """
for end from n-1 down to 1:
    swapped = false
    for i from 0 to end-1:
        if array[i] > array[i+1]:
            swap(array[i], array[i+1])
            swapped = true
    if not swapped: break
""",
        "The array itself. Only a few scalar variables are needed.",
        "O(n)",
        "O(n²)",
        "O(n²)",
        "O(1)",
        (
            "Extremely easy to explain and verify.",
            "Stable and in-place.",
            "Detects already sorted input in O(n) with early exit.",
        ),
        (
            "Quadratic on random data; impractical for large arrays.",
            "Performs many swaps compared with selection sort.",
        ),
        ("Teaching sorting and loop invariants.", "Tiny arrays where clarity beats speed."),
        (
            "Forgetting the early-exit optimisation and claiming O(n) best case.",
            "Using an off-by-one bound on the inner loop.",
        ),
        "Bubble sort is a teaching algorithm. Its best case is O(n), but its "
        "average and worst cases are O(n²).",
    )
)

_register(
    _algorithm_article(
        "insertion",
        "Insertion Sort",
        "Sorting",
        "Builds a sorted prefix by inserting each new element.",
        "Insertion sort treats the first element as a sorted prefix. For each "
        "following element, it saves the value and shifts larger prefix elements "
        "one slot to the right until the correct position is found, then writes "
        "the saved value. It is stable and performs well on small or nearly "
        "sorted arrays.",
        "Sorting a hand of playing cards: pick up the next card and slide it left "
        "past every larger card until it fits.",
        """
for i from 1 to n-1:
    key = array[i]
    j = i - 1
    while j >= 0 and array[j] > key:
        array[j+1] = array[j]
        j = j - 1
    array[j+1] = key
""",
        "The array plus a saved key and index. No auxiliary array.",
        "O(n)",
        "O(n²)",
        "O(n²)",
        "O(1)",
        (
            "Stable and in-place.",
            "Excellent for nearly sorted data and small arrays.",
            "Often used as the base case inside hybrid sorts.",
        ),
        (
            "Quadratic on random or reverse-sorted data.",
            "Shifting is expensive when writes are costly.",
        ),
        ("Small arrays.", "Nearly sorted data.", "Base case for divide-and-conquer sorts."),
        (
            "Comparing the saved key against an already overwritten slot.",
            "Forgetting that the shift loop must stop at index 0.",
        ),
        "Insertion sort is the best of the simple quadratic sorts on nearly "
        "sorted input.",
    )
)

_register(
    _algorithm_article(
        "selection",
        "Selection Sort",
        "Sorting",
        "Repeatedly selects the minimum of the unsorted suffix.",
        "Selection sort scans the unsorted suffix for its smallest value and "
        "swaps it into the next position. After each pass the sorted prefix grows "
        "by one. It always performs about n(n−1)/2 comparisons but at most n−1 "
        "swaps, which matters when writes are expensive.",
        "Looking through a pile of cards for the lowest card, placing it first, "
        "then searching the remaining pile for the next lowest.",
        """
for i from 0 to n-2:
    minimum = i
    for j from i+1 to n-1:
        if array[j] < array[minimum]:
            minimum = j
    if minimum != i:
        swap(array[i], array[minimum])
""",
        "The array and a minimum index. No extra memory.",
        "O(n²)",
        "O(n²)",
        "O(n²)",
        "O(1)",
        (
            "Minimises the number of swaps.",
            "In-place and predictable.",
            "Easy to reason about the sorted prefix invariant.",
        ),
        (
            "Always quadratic, even when the input is sorted.",
            "Not stable: a long-distance swap can reorder equal values.",
        ),
        ("Very small arrays.", "Situations where writes are much more expensive than comparisons."),
        (
            "Claiming it is stable.",
            "Swapping unconditionally and inflating swap counts.",
        ),
        "Selection sort trades many comparisons for very few writes, and it is "
        "not stable.",
    )
)

_register(
    _algorithm_article(
        "merge",
        "Merge Sort",
        "Sorting",
        "Divides the array, sorts halves recursively, and merges them.",
        "Merge sort splits the array in half, recursively sorts each half, then "
        "merges the two sorted halves by repeatedly taking the smaller front "
        "element. The merge needs an auxiliary buffer. Its running time is "
        "O(n log n) in every case, and it is stable, but it is not in-place.",
        "Two sorted piles of cards are merged into one by comparing the top cards "
        "and placing the smaller one next. The recursion creates those sorted "
        "piles from smaller and smaller pieces.",
        """
merge_sort(low, high):
    if low >= high: return
    mid = (low + high) / 2
    merge_sort(low, mid)
    merge_sort(mid+1, high)
    merge(low, mid, high)

merge(low, mid, high):
    copy left and right halves
    while both halves have elements:
        take the smaller front element
    copy any remainder back
""",
        "Recursion for the divide-and-conquer structure and an auxiliary array "
        "for merging.",
        "O(n log n)",
        "O(n log n)",
        "O(n log n)",
        "O(n)",
        (
            "Guaranteed O(n log n), unlike quick sort.",
            "Stable.",
            "Predictable performance and easy parallelisation.",
        ),
        (
            "Needs O(n) auxiliary memory.",
            "Extra writes during copy-back.",
            "Recursion overhead for tiny arrays.",
        ),
        ("Sorting linked lists (where merging is cheap).", "Stable sorting of large datasets.", "External sorting."),
        (
            "Reusing a single temporary buffer incorrectly across recursive calls.",
            "Losing stability by taking the right element on ties.",
            "Forgetting to copy the remainder.",
        ),
        "Merge sort buys guaranteed performance and stability with O(n) extra "
        "memory.",
    )
)

_register(
    _algorithm_article(
        "quick",
        "Quick Sort",
        "Sorting",
        "Partitions around a pivot, then sorts each side.",
        "Quick sort chooses a pivot and partitions the array so that smaller "
        "elements are on the left and larger elements on the right. The pivot is "
        "then in its final position. Recursively sorting both sides completes the "
        "sort. AlgoMaze uses Lomuto partitioning with the last element as pivot "
        "and recurses into the smaller side first to bound stack depth.",
        "Separate a deck into cards lower than a chosen card and cards higher "
        "than it. The chosen card is now in its final place; repeat with each "
        "pile.",
        """
quick_sort(low, high):
    while low < high:
        pivot_index = partition(low, high)
        recurse into the smaller side
        continue with the larger side

partition(low, high):
    pivot = array[high]
    boundary = low
    for scan from low to high-1:
        if array[scan] < pivot:
            swap(boundary, scan)
            boundary += 1
    swap(boundary, high)
    return boundary
""",
        "Recursion or an explicit stack for subranges. Partitioning is in-place.",
        "O(n log n)",
        "O(n log n)",
        "O(n²)",
        "O(log n) stack",
        (
            "Very fast in practice with good locality.",
            "In-place partitioning.",
            "Average O(n log n) with small constants.",
        ),
        (
            "Worst case O(n²), for example sorted input with a last-element pivot.",
            "Not stable.",
            "Performance depends on pivot choice and input distribution.",
        ),
        ("General-purpose in-memory sorting.", "Arrays where auxiliary memory is limited."),
        (
            "Assuming it is always O(n log n).",
            "Using Lomuto partitioning on duplicate-heavy data without a three-way split.",
            "Recursing into both sides naively and risking deep stacks.",
        ),
        "Quick sort is usually fast, but its guarantee is weaker than merge "
        "sort's. The pivot rule matters.",
    )
)

# ---------------------------------------------------------------------------
# Foundations
# ---------------------------------------------------------------------------
_register(
    Article(
        "complexity",
        "Big-O, Big-Theta, and Big-Omega",
        "Foundations",
        "What asymptotic notation actually claims.",
        (
            _h2("The idea"),
            _p(
                "Asymptotic notation describes how a function grows as its input "
                "becomes large, ignoring constant factors and small inputs. It is "
                "a statement about growth, not a stopwatch measurement."
            ),
            _h3("Big-O: an upper bound"),
            _p(
                "f(n) = O(g(n)) means there exist constants c > 0 and n₀ such that "
                "f(n) ≤ c·g(n) for all n ≥ n₀. Big-O is an upper bound, so saying "
                "'quick sort is O(n²)' is true even though its average is "
                "O(n log n)."
            ),
            _h3("Big-Omega: a lower bound"),
            _p(
                "f(n) = Ω(g(n)) means f grows at least as fast as g, up to "
                "constants, for sufficiently large n. It is a lower bound."
            ),
            _h3("Big-Theta: a tight bound"),
            _p(
                "f(n) = Θ(g(n)) means f is both O(g(n)) and Ω(g(n)). The growth "
                "rates match up to constants. 'Merge sort is Θ(n log n)' is a "
                "stronger, two-sided statement than 'merge sort is O(n log n)'."
            ),
            _h2("Common growth rates"),
            _table(
                ("Notation", "Name", "Example"),
                (
                    ("O(1)", "constant", "array index, hash lookup (average)"),
                    ("O(log n)", "logarithmic", "binary search"),
                    ("O(n)", "linear", "single pass, BFS/DFS"),
                    ("O(n log n)", "linearithmic", "merge sort, heap sort"),
                    ("O(n²)", "quadratic", "bubble, insertion, selection sort"),
                    ("O(2ⁿ)", "exponential", "subset enumeration"),
                ),
            ),
            _h3("What notation hides"),
            _p(
                "Constants, memory hierarchy, Python interpreter overhead, and the "
                "shape of real inputs. A theoretically slower algorithm can win on "
                "small inputs. That is why AlgoMaze reports both theory and measured "
                "results, and never claims that an experiment proves an asymptotic "
                "bound."
            ),
            _callout(
                "O is an upper bound, Ω is a lower bound, Θ is both. An experiment "
                "can be consistent with a complexity class; it cannot prove one."
            ),
        ),
    )
)

_register(
    Article(
        "graphs",
        "Graphs, Nodes, and Edges",
        "Foundations",
        "The mathematical object behind mazes and pathfinding.",
        (
            _h2("Definition"),
            _p(
                "A graph is a set of nodes (also called vertices) and a set of "
                "edges connecting pairs of nodes. In AlgoMaze, each open maze cell "
                "is a node. Two adjacent cells with no wall between them share an "
                "edge. A blocked cell is not part of the graph."
            ),
            _h3("Directed vs undirected"),
            _p(
                "Maze passages are undirected: if you can walk from A to B, you can "
                "walk back. Road networks with one-way streets are directed. An "
                "undirected edge can be modelled as two directed edges."
            ),
            _h3("Weighted vs unweighted"),
            _p(
                "A weighted graph assigns a cost to each edge. AlgoMaze assigns a "
                "cost to entering each cell, which is equivalent to weighting the "
                "edge that enters it. An unweighted graph treats every move as "
                "cost 1."
            ),
            _h3("Paths and cycles"),
            _p(
                "A path is a sequence of adjacent nodes. A simple path never repeats "
                "a node. A cycle is a path that returns to its start. A connected "
                "graph has a path between every pair of nodes. A tree is a "
                "connected graph with no cycles."
            ),
            _h2("Why this matters"),
            _p(
                "BFS, DFS, Dijkstra, and A* are graph algorithms. Once you see the "
                "maze as a graph, the differences between them become statements "
                "about traversal order, edge weights, and heuristics."
            ),
            _callout(
                "A perfect maze is a spanning tree of the grid graph: connected, "
                "acyclic, and containing every cell."
            ),
        ),
    )
)

_register(
    Article(
        "stacks_queues",
        "Stacks and Queues",
        "Foundations",
        "Two ways to decide which discovered node to process next.",
        (
            _h2("Stack: last in, first out"),
            _p(
                "A stack supports push and pop at the same end. The most recently "
                "added item is removed first. Python lists work well as stacks: "
                "append() and pop() are O(1) amortised. DFS uses a stack, which is "
                "why it dives deep."
            ),
            _code(
                """
stack = []
stack.append("A")
stack.append("B")
stack.append("C")
next_item = stack.pop()   # "C"
"""
            ),
            _h2("Queue: first in, first out"),
            _p(
                "A queue adds at the back and removes from the front. BFS uses a "
                "queue, which is why it explores level by level. Use "
                "collections.deque; popping index 0 from a Python list is O(n)."
            ),
            _code(
                """
from collections import deque
queue = deque()
queue.append("A")
queue.append("B")
next_item = queue.popleft()   # "A"
"""
            ),
            _h2("Choosing a frontier"),
            _p(
                "The frontier data structure determines the traversal order. Swap "
                "the queue for a stack and BFS becomes DFS. Replace the queue with "
                "a priority queue and it becomes Dijkstra or A*."
            ),
            _callout(
                "BFS queue, DFS stack, Dijkstra/A* priority queue. The algorithm is "
                "often defined by its frontier."
            ),
        ),
    )
)

_register(
    Article(
        "priority_queues",
        "Priority Queues and Binary Heaps",
        "Foundations",
        "How Dijkstra and A* always process the most promising node.",
        (
            _h2("Priority queue"),
            _p(
                "A priority queue returns the item with the smallest key, not the "
                "oldest or newest. Dijkstra keys nodes by tentative distance; A* "
                "keys them by f = g + h. Python's heapq module implements a binary "
                "min-heap over tuples."
            ),
            _code(
                """
import heapq
heap = []
heapq.heappush(heap, (5, "A"))
heapq.heappush(heap, (2, "B"))
priority, node = heapq.heappop(heap)   # (2, "B")
"""
            ),
            _h2("Why not sort a list every time?"),
            _p(
                "Sorting on every insertion is O(n log n) per operation. A binary "
                "heap offers O(log n) insertion and extraction, and O(1) access to "
                "the minimum. That is why the standard Dijkstra bound is "
                "O((V + E) log V)."
            ),
            _h2("Stale entries"),
            _p(
                "Python's heapq has no decrease-key operation. The usual technique "
                "is to push a new (smaller) entry and skip outdated entries when "
                "they are popped. This is why AlgoMaze checks whether a node is "
                "already finalised or whether the popped cost is worse than the "
                "stored best cost."
            ),
            _callout(
                "A priority queue is a queue ordered by cost. It turns blind "
                "exploration into best-first exploration."
            ),
        ),
    )
)

_register(
    Article(
        "recursion",
        "Recursion",
        "Foundations",
        "Solving a problem by solving smaller copies of itself.",
        (
            _h2("The pattern"),
            _p(
                "A recursive function calls itself on a smaller input and combines "
                "the results. Every recursion needs a base case that stops the "
                "chain. Merge sort recurses on halves; maze backtracking recurses "
                "on unvisited neighbours; DFS can be written recursively."
            ),
            _code(
                """
def factorial(n):
    if n <= 1:          # base case
        return 1
    return n * factorial(n - 1)
"""
            ),
            _h2("The call stack"),
            _p(
                "Each call stores its local state on the call stack. Deep recursion "
                "can exceed Python's default limit (usually 1000 frames). AlgoMaze "
                "uses an explicit stack for maze generation and DFS so a 101×101 "
                "maze cannot crash the interpreter. Quick sort's recursion is "
                "bounded by always recursing into the smaller side first."
            ),
            _h2("When recursion is a good fit"),
            _bullets(
                "The problem naturally splits into independent subproblems.",
                "The depth is logarithmic or otherwise modest.",
                "The recursive structure makes the code clearer than manual state.",
            ),
            _h3("Common mistakes"),
            _bullets(
                "Missing or unreachable base case.",
                "Recursing without shrinking the input.",
                "Assuming recursion is free; each frame costs memory.",
            ),
            _callout(
                "Recursion is a control-flow tool, not a complexity guarantee. The "
                "recursion tree determines the cost."
            ),
        ),
    )
)

_register(
    Article(
        "heuristics",
        "Heuristics and Admissibility",
        "Foundations",
        "Estimates that guide search without breaking correctness.",
        (
            _h2("What is a heuristic?"),
            _p(
                "A heuristic h(n) estimates the remaining cost from node n to the "
                "goal. A* uses f(n) = g(n) + h(n), where g is the known cost so "
                "far. A good heuristic focuses the search; a bad one wastes work."
            ),
            _h2("Admissible"),
            _p(
                "A heuristic is admissible when it never overestimates the true "
                "remaining cost: h(n) ≤ h*(n) for every node. Admissibility is "
                "enough for A* to return an optimal path (with a consistent "
                "implementation and non-negative costs)."
            ),
            _h2("Consistent"),
            _p(
                "A heuristic is consistent (monotone) when h(n) ≤ cost(n, n′) + "
                "h(n′) for every edge. Consistency implies admissibility and means "
                "A* never needs to reopen a finalised node. The triangle inequality "
                "is the intuition."
            ),
            _h2("AlgoMaze heuristics"),
            _table(
                ("Heuristic", "Formula", "Notes for 4-directional movement"),
                (
                    ("Manhattan", "|Δrow| + |Δcol|", "Exact for unit costs; admissible and consistent."),
                    ("Euclidean", "√(Δrow² + Δcol²)", "Lower bound; admissible and consistent."),
                    ("Chebyshev", "max(|Δrow|, |Δcol|)", "Lower bound; admissible but weaker than Manhattan here."),
                    ("Zero", "0", "Admissible; A* becomes Dijkstra."),
                ),
            ),
            _p(
                "With cell weights of at least 1, all four are lower bounds on the "
                "remaining cost. If the minimum traversal cost were larger than 1, "
                "the geometric distances would need to be scaled by that minimum "
                "cost to remain admissible."
            ),
            _callout(
                "An admissible heuristic preserves optimality. A consistent "
                "heuristic also prevents reopening. Zero is always safe and always "
                "uninformative."
            ),
        ),
    )
)

_register(
    Article(
        "shortest_paths",
        "Shortest Paths",
        "Foundations",
        "Shortest in what sense? Moves and cost are different questions.",
        (
            _h2("Two definitions"),
            _p(
                "In an unweighted graph, the shortest path has the fewest edges. "
                "BFS finds it. In a weighted graph, the shortest path has the "
                "smallest total edge cost. Dijkstra and A* find it when weights are "
                "positive. A path with fewer moves can be more expensive."
            ),
            _h2("Example"),
            _p(
                "Suppose a two-move route enters cells of weight 9 and 9, for a "
                "cost of 18, while a five-move route enters cells of weight 1 each, "
                "for a cost of 5. BFS prefers the two-move route; Dijkstra prefers "
                "the five-move route. Both are correct answers to different "
                "questions."
            ),
            _h2("Guarantees"),
            _table(
                ("Algorithm", "Minimises", "Requires"),
                (
                    ("BFS", "Moves", "Unweighted edges (or equal weights)"),
                    ("DFS", "Nothing", "—"),
                    ("Dijkstra", "Cost", "Non-negative weights"),
                    ("A*", "Cost", "Admissible heuristic, non-negative weights"),
                ),
            ),
            _p(
                "AlgoMaze reports path length (moves) and path cost (sum of entered "
                "cell weights) separately, so the distinction is visible in the UI "
                "and in benchmark exports."
            ),
            _callout(
                "Never claim BFS is optimal on a weighted graph, and never compare "
                "path costs without stating the weight model."
            ),
        ),
    )
)

_register(
    Article(
        "weighted_graphs",
        "Weighted Graphs",
        "Foundations",
        "When some moves cost more than others.",
        (
            _h2("Weights in AlgoMaze"),
            _p(
                "When 'weighted traversal' is enabled, every passable cell receives "
                "an integer weight from 1 to 9. The cost of a move is the weight of "
                "the cell being entered. The start cell is free. This is a "
                "node-weighted grid, which is equivalent to an edge-weighted graph "
                "where each entering edge carries the destination cell's weight."
            ),
            _h2("Why strictly positive?"),
            _p(
                "Dijkstra's correctness proof relies on non-negative weights. With "
                "a negative edge, a node finalised early could later be improved "
                "through a longer-looking route. AlgoMaze enforces weights ≥ 1, so "
                "Dijkstra and A* are safe."
            ),
            _h2("Admissibility with weights"),
            _p(
                "Because the minimum possible entry cost is 1, Manhattan distance "
                "remains a lower bound on the remaining cost. If weights could be "
                "fractional or the minimum were greater than 1, the heuristic would "
                "need to be scaled accordingly."
            ),
            _h2("Reading the results"),
            _p(
                "On a weighted maze, BFS may expand fewer nodes and return a "
                "shorter path in moves while Dijkstra returns a cheaper path. That "
                "is not a bug; it is the definition of the objective. The benchmark "
                "table therefore reports both metrics."
            ),
            _callout(
                "Weighted cost is not path length. Always say which objective an "
                "algorithm optimises."
            ),
        ),
    )
)

_register(
    Article(
        "metrics",
        "Reading the Metrics",
        "Foundations",
        "Precise definitions for every number in the application.",
        (
            _h2("Pathfinding metrics"),
            _table(
                ("Metric", "Definition"),
                (
                    ("Expanded", "Nodes removed from the frontier and processed (finalised)."),
                    ("Discovered", "Unique nodes ever inserted into the frontier."),
                    ("Max frontier", "Largest number of nodes held by the frontier at once."),
                    ("Path length", "Number of moves in the returned path."),
                    ("Path cost", "Sum of entered cell weights, excluding the start."),
                    ("Execution time", "perf_counter_ns around the algorithm, excluding rendering."),
                    ("Peak traced memory", "tracemalloc peak during a separate memory run."),
                ),
            ),
            _h2("Sorting metrics"),
            _table(
                ("Metric", "Definition"),
                (
                    ("Comparison", "One comparison between two array elements."),
                    ("Swap", "One logical exchange; counts as two array writes."),
                    ("Write", "One assignment into the array."),
                    ("Execution time", "Wall-clock time for the sorting run."),
                    ("Peak traced memory", "Peak Python allocations during a separate run."),
                ),
            ),
            _h2("Why swaps alone are insufficient"),
            _p(
                "Merge sort performs no swaps at all because it writes into an "
                "auxiliary buffer and copies back. Bubble sort performs many swaps. "
                "Counting only swaps would make merge sort look free and bubble sort "
                "look expensive, ignoring merge sort's O(n) extra memory and its "
                "writes. Comparisons and writes capture different costs, and none of "
                "them captures cache behaviour or interpreter overhead. Report all "
                "three, plus time and memory."
            ),
            _h2("Animation time vs execution time"),
            _p(
                "The UI animates recorded events over seconds. That is presentation "
                "time, not algorithm time. The displayed execution time comes from "
                "the search or sort run itself. Benchmarks disable event recording "
                "and run without rendering."
            ),
            _callout(
                "A metric is only meaningful with a definition and a measurement "
                "method. AlgoMaze keeps both next to the number."
            ),
        ),
    )
)

_register(
    Article(
        "experiments",
        "From Theory to Experiments",
        "Foundations",
        "What benchmarks can and cannot tell you.",
        (
            _h2("A fair comparison"),
            _p(
                "Generate one maze instance per trial and run every algorithm on "
                "that exact instance. Use reproducible seeds. Measure timing and "
                "traced memory in separate runs so instrumentation does not distort "
                "the timing. Repeat trials and report mean, median, standard "
                "deviation, and percentiles."
            ),
            _h2("Report failures"),
            _p(
                "If an obstacle field disconnects the goal, some runs will fail. "
                "Excluding failures and averaging only successful path costs biases "
                "the result. Report success rate alongside path metrics."
            ),
            _h2("What a chart can show"),
            _p(
                "A chart can show that measured runtime grows in a way consistent "
                "with n log n over the tested range. It cannot prove an asymptotic "
                "bound, because the test covers finitely many sizes, one machine, "
                "one implementation, and one set of inputs. Theory and experiment "
                "are complementary evidence."
            ),
            _h2("Threats to validity"),
            _bullets(
                "Python interpreter and garbage-collector noise.",
                "Small inputs dominated by constant overhead.",
                "Timer resolution and CPU frequency changes.",
                "Mazes generated by one particular algorithm family.",
                "Memory measured by tracemalloc excludes C-level allocations.",
                "A* results depend on the chosen heuristic and tie-breaking.",
            ),
            _callout(
                "Experiments describe this implementation on this machine. They do "
                "not establish universal laws."
            ),
        ),
    )
)


CATEGORIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Pathfinding", ("bfs", "dfs", "dijkstra", "astar")),
    ("Maze Generation", ("maze_dfs", "maze_prims", "maze_kruskal", "maze_obstacles", "perfect_mazes")),
    ("Sorting", ("bubble", "insertion", "selection", "merge", "quick")),
    (
        "Foundations",
        (
            "complexity",
            "graphs",
            "stacks_queues",
            "priority_queues",
            "recursion",
            "heuristics",
            "shortest_paths",
            "weighted_graphs",
            "metrics",
            "experiments",
        ),
    ),
)
