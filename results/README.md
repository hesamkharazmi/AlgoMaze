# Results

This directory contains measured output, not illustrative data.

## Layout

```text
results/
├── runs/                    timestamped JSON, per-trial CSV, summary CSV
├── charts/                  charts grouped by run label and timestamp
├── comprehensive/           stable copy of the published comprehensive run
│   ├── benchmark.json
│   ├── trials.csv
│   └── summary.csv
└── exports/                 additional copies written from the GUI (ignored)
```

## What is committed

- The comprehensive run used by the README and documentation
- The charts generated from that run
- No smoke tests, ad-hoc exports, or partial runs

## Reproducing

```bash
.venv/bin/python experiments/run_benchmark.py --mode comprehensive
.venv/bin/python tools/publish_results.py
```

`publish_results.py` copies the latest comprehensive report to
`results/comprehensive/` and generates `docs/BENCHMARK_RESULTS.md` from the JSON.
It also copies charts to `docs/assets/charts/`.

## Reading a report

Each search trial records:

- maze size, generator, density, weighted flag, guarantee flag
- algorithm and heuristic
- trial index and derived seed
- found, path length, path cost
- expanded, discovered, maximum frontier
- elapsed nanoseconds
- peak traced memory bytes

Each sorting trial records:

- algorithm, size, distribution
- trial index and seed
- elapsed nanoseconds
- peak traced memory bytes
- comparisons, swaps, writes
- whether the output was sorted

Summaries add count, mean, median, standard deviation, minimum, maximum, p95,
and success rate. See
[the methodology](../docs/BENCHMARK_METHODOLOGY.md) for definitions and
limitations.
