# Getting started

## Requirements

- Python 3.11 or newer
- A desktop session (Linux, macOS, or Windows)
- No GPU and no internet connection are required after installation

The project was developed and tested with Python 3.12 on Linux. Pygame 2.6.1,
Matplotlib 3.11, pytest 9.2, and Pillow were used for the published assets.

## Installation

```bash
git clone https://github.com/hesamkharazmi/AlgoMaze.git
cd AlgoMaze

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

For tests and asset regeneration:

```bash
python -m pip install -r requirements-dev.txt
```

If you use `make`:

```bash
make install-dev
```

## Launch

```bash
python main.py
# or
python -m algomaze
# or, after `pip install -e .`
algomaze
```

Start directly in the light theme:

```bash
python main.py --light
```

The window is resizable. The default size is 1440×900; the layout adapts down to
a narrower desktop window.

## A five-minute tour

### 1. Maze Explorer

1. Choose a generator: Depth-First Backtracking, Prim's, Kruskal's, or Random
   Obstacles.
2. Pick a size preset (15, 31, 51, 101) or set width and height.
3. Set a seed to reproduce a maze exactly. Leave it empty for a random seed.
4. Toggle **Weighted** to assign entry costs from 1 to 9.
5. Press **Generate**.

Switch to **Search** mode, choose BFS, DFS, Dijkstra, or A*, then press Play.
Use the step buttons to move one event at a time. The metrics panel distinguishes
expanded nodes, discovered nodes, path length, and weighted cost.

Switch to **Compare** to run several algorithms on the same maze. The table
contains runtime, peak traced memory, expanded nodes, frontier size, path
length, path cost, and success.

Switch to **Manual** to navigate with the arrow keys or WASD. The interface
tracks moves, elapsed time, and your cost, then compares them with an optimal
search after you reach the goal.

### 2. Sorting Visualizer

Choose one of five algorithms, a size, and a distribution. Press Play, step
forward or backward, skip to the end, or reset. The counters use one definition
across all algorithms:

- comparison: one comparison of two elements
- swap: one exchange, which is also two writes
- write: one assignment

### 3. Benchmark Laboratory

Select **Quick** or **Comprehensive**, set trials and a seed base, then run. The
experiment executes in a background thread; the window stays responsive. Results
are written to `results/runs/` and charts to `results/charts/`. Export buttons
write additional copies under `results/exports/`.

Quick mode is the default. Comprehensive mode took about 32 minutes on the
machine used for the published run.

### 4. Learning Center

Browse 24 articles grouped into Pathfinding, Maze Generation, Sorting, and
Foundations. Use the search field to filter by title, category, or summary. Each
article includes a plain-English explanation, a worked example, pseudocode,
data structures, complexity, trade-offs, use cases, and common mistakes.

## Keyboard shortcuts

### Global

| Keys | Action |
|---|---|
| `Ctrl+1` | Maze Explorer |
| `Ctrl+2` | Sorting Visualizer |
| `Ctrl+3` | Benchmark Laboratory |
| `Ctrl+4` | Learning Center |
| `T` | Toggle light/dark theme |
| `?` or `F1` | Open help |
| `Esc` | Close help |

### Maze Explorer

| Keys | Action |
|---|---|
| Arrow keys / WASD | Move the player in Manual mode |
| `Space` | Play or pause the current run |
| `N` / `P` | Step forward / backward |
| `R` | Restart the current run |

### Sorting Visualizer

| Keys | Action |
|---|---|
| `Space` | Play or pause |
| `N` / `P` | Step forward / backward |
| `G` | Generate a new array |
| `R` | Restart |

Exact bindings are listed in the in-app help dialog and in each screen's
`shortcuts()` method, which is the source of truth.

## Saving and loading mazes

The Maze Explorer saves JSON files to `saved_mazes/` in the project directory.
The schema is documented in [Architecture](ARCHITECTURE.md). Loading is available
through the `Maze.load()` API and is covered by tests; the current UI focuses on
generation, search, and saving.

## Running tests

```bash
make test
# or
.venv/bin/python -m pytest
```

With coverage:

```bash
make coverage
# or
.venv/bin/python -m pytest --cov=algomaze --cov-report=term-missing
```

UI tests run headlessly through SDL's dummy driver. No X server is required.

## Running benchmarks

```bash
make benchmark                  # quick
make benchmark-comprehensive    # full experiment
```

Direct control:

```bash
.venv/bin/python experiments/run_benchmark.py \
  --mode comprehensive --trials 3 --seed 2026 --label comprehensive
```

The runner prints progress and writes JSON, CSV, a summary CSV, and charts. It
does not open a window.

## Regenerating documentation assets

```bash
make assets
# or
.venv/bin/python tools/capture_assets.py
```

This renders the real interface headlessly and writes screenshots and GIFs under
`docs/assets/`. It also copies selected charts from the most recent benchmark
run. Run a benchmark first if you want populated benchmark screenshots.

## Troubleshooting

### `ModuleNotFoundError: No module named 'pygame'`

The virtual environment is not active, or dependencies were installed into a
different interpreter.

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### The window does not open on a remote machine

Pygame needs a display. Forward X11 (`ssh -X`) or run locally. For tests and
asset capture, the code uses `SDL_VIDEODRIVER=dummy` automatically.

### Fonts look different

AlgoMaze bundles Inter under `assets/fonts/`. If those files are missing, the
theme loader falls back to Noto Sans, DejaVu Sans, or the Pygame default. The
application remains usable, but spacing may differ slightly.

### Matplotlib warns about a missing font weight

Some systems do not expose a semibold face to Matplotlib. It substitutes bold.
Charts remain correct; only the weight differs.

### Benchmark takes a long time

Comprehensive mode runs thousands of trials and measures memory in separate
runs. Use Quick mode while developing, or reduce `--trials`. The UI also has a
Cancel button that stops after the current trial.

### Results look noisy

That is normal on a shared machine. Compare medians, close background
applications, and increase trials. Read
[Benchmark methodology](BENCHMARK_METHODOLOGY.md) for the full list of
limitations.

### `pygame.error: video system not initialized`

Call `pygame.init()` before creating `AlgoMazeApp`, or use the launcher
(`main.py` / `python -m algomaze`), which handles initialisation. Tests use the
session fixture in `tests/conftest.py`.

## Project layout

```text
main.py                 launcher
algomaze/               application package
tests/                  pytest suite
experiments/            command-line benchmark runner
tools/                  asset capture
docs/                   documentation, diagrams, screenshots, GIFs
results/                real benchmark reports and charts
assets/fonts/           bundled Inter font files
saved_mazes/            user-created mazes
```

## Next steps

- Open the Learning Center in the application for the 24 short articles.
- Read [Architecture](ARCHITECTURE.md) before changing the code.
- Read [Algorithms](ALGORITHMS.md) for pseudocode and complexity.
- Read [Benchmark methodology](BENCHMARK_METHODOLOGY.md) before quoting a
  number.
