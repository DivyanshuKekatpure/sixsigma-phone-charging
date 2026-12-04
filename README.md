# Charging rate, charge limit and battery life

A Six Sigma (DMAIC) project on how charging habits affect battery life, using the KIT battery aging dataset. We compare 72 lithium-ion cells tested at 3 charge rates, 2 charge limits (90% and 100%) and 4 temperatures. Every result comes with a 95% confidence interval: we pool the spread between the 3 repeat cells of each condition into one shared standard error, and use t-tests and an analysis of variance (standard factorial-experiment arithmetic; no fitted lifetime model).
See the [project guide](docs/project_guide.md) for more details like key concepts, why batteries wear out, and the project step by step as DMAIC.

**Main finding:** charging to 90% instead of 100% gave 2.2 times as many cycles before the battery fell to 80% capacity (95% CI 2.0 to 2.4), and more cycles in all 12 rate and temperature combinations, each statistically significant. The gain was largest for fast charging. Cold plus fast charging was the most damaging condition. See [the poster]("Charge Limit Battery Study.html") for more details.

## Data

All analysis inputs come from the KIT dataset, version 2 result data: Luh & Blank (2024), DOI [10.35097/1969](https://doi.org/10.35097/1969), CC BY 4.0. Paper: [Scientific Data 11, 1004](https://doi.org/10.1038/s41597-024-03831-x).

Download the result data package (`10.35097-1969.tar`, about 330 MB) and unpack it into `data/`:

```bash
mkdir data && tar -xf 10.35097-1969.tar -C data --strip-components=1
```

The only values not taken from the data are:
- the 80% end-of-life threshold, which is an industry convention;
- the $99 replacement price, from Burkhardt (2024);
- the 0.5, 1 and 1.5 cycles-per-day usage scenarios.

All three are set at the top of `scripts/analysis.py`.

## Reproduce

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m scripts.run_all
```

This checks the download against its checksums, rebuilds every table and figure, then runs the tests in `tests/`. It takes under a minute.

## What's where

| Path | Contents |
|---|---|
| `scripts/analysis.py` | Reads the KIT data, finds each cell's life, builds tables and figures |
| `scripts/uncertainty.py` | Pooled standard error, 95% confidence intervals, t-tests, ANOVA, sensitivity check and cost ranges |
| `scripts/diagrams.py` | Project charter, Voice of the Customer tree, SIPOC, process map and study-design figures |
| `tests/test_analysis.py` | Checks the life, comparison and cost logic on small known examples, and checks the real data (72 cells, 3 per condition, 859 check-ups) |
| `outputs/tables/` | `cell_life.csv` (every cell), `condition_life.csv` (median of 3 cells), `cap_vs_no_cap.csv`, `main_effects.csv`, `cost_per_year.csv`, `storage_aging.csv` (capacity lost by unused cells over time), `capacity_checkups.csv` (every measurement used), `dropped_checkups.csv` (left out, with reason) |
| `outputs/figures/` | Capacity fade curves, cap vs no-cap chart, main effects, interaction plot, fishbone diagram, cost chart, storage-only aging |
| `outputs/results.json` | Headline summary values from the analysis |
