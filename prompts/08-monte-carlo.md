# Task 08: feat(sim): Monte Carlo runner, summary stats and base plots

- **Issue:** #8
- **Branch:** `feat/8-monte-carlo` (create it from an up-to-date `main`)
- **Blocked by:** #7 (merged before this task starts)

## Context

Project `seir-rfid-ward`: an SEIR model of nosocomial influenza in a hospital ward. Part one is a
homogeneous-mixing ODE model solved with a hand-written fourth-order Runge-Kutta method. Part two
is a stochastic SEIR model on the real temporal contact network of a geriatric ward in Lyon,
France (SocioPatterns, December 2010; Vanhems et al. 2013, *PLoS ONE* 8(9): e73970,
doi:10.1371/journal.pone.0073970), recorded with active 2.4 GHz RFID badges at 20-second
resolution, with roles NUR (nurses), MED (doctors), ADM (administrative staff) and PAT
(patients). The paper (*Scientific Reports* format, 2 to 6 pages) studies how the sensor's
contact-detection threshold shapes the simulated outbreak.

Python >= 3.12 managed with uv; package `seir_ward` under `src/`. Read `CONTRIBUTING.md` and
`docs/issues-plan.md` first.

Already in place: `seir_ward.network_seir.simulate` (one stochastic run with counts and
infection events; #7), `seir_ward.network.TemporalNetwork` and `summary_stats` (#6),
`seir_ward.ode_seir` (#5) if merged, `seir_ward.parameters` (#4) and a minimal
`seir_ward.plotting.save_figure` (#6).

This task also provides what every experiment (issues #9 to #13) needs, so that those five can
be done in parallel: the calibration of the per-window transmission probability and a shared
experiment configuration.

## Goal

Many reproducible runs can be launched with one call and summarised; `beta_window` is
calibrated from R0 and the measured contact rate; experiments share one configuration and one
plotting style.

## Tasks

1. `src/seir_ward/montecarlo.py`: `run_monte_carlo(network, params, n_runs, seed, *, index_cases=None, vaccinated=frozenset(), max_days, workers=1) -> list[NetworkSEIRResult]`. Use `numpy.random.SeedSequence(seed).spawn(n_runs)` so each run has its own child seed and results do not depend on `workers`. Index cases: random among non-vaccinated people (drawn from the run's own generator) unless given. Random start window as well, to average over the time of day and day of week.
2. `summarise(results, n) -> DataFrame` per run: final size (fraction), peak prevalence, time to peak (days), secondary cases of the index case; and `describe(table)` with mean, median, 2.5 % and 97.5 % quantiles. Define a *large outbreak* as final size above a documented cut-off (for example 10 % of N) and report its probability.
3. `calibrate_beta_window(network, r0, infectious_days) -> float`. Let `c` be the mean number of contact windows per person per day over the recorded period (`2 * total windows / (N * days)`). Matching the per-capita force of infection of the mass-action ODE (`beta = r0 / infectious_days`) gives `-ln(1 - p) * c = beta`, so `p = 1 - exp(-beta / c)`. Document this in the docstring; it is the bridge between the two models.
4. `src/seir_ward/experiments/common.py`: `ExperimentConfig(n_runs, seed, max_days, thresholds_s, workers)` with `FULL` and `FAST` presets; `load_network(min_duration_s=20)` that loads `data/raw/` and applies the threshold; `results_dir(name)` and `figures_dir()` that create the folders.
5. Extend `seir_ward.plotting`: one style function (font sizes for a two-column paper, colour-blind-safe palette, one colour per role kept constant across figures), `plot_epidemic_band(ax, results, compartment)` with median and 95 % band, and `save_figure` writing PDF.
6. Use `concurrent.futures.ProcessPoolExecutor` when `workers > 1`.

## Acceptance criteria

- [ ] Results do not depend on the number of workers
- [ ] Calibration rule documented and tested
- [ ] Experiments can import config, calibration and plotting without touching each other

## Required tests

- [ ] `tests/unit/test_montecarlo.py`: same seed gives the same summary; `workers=1` and `workers=2` agree
- [ ] `summarise` and `describe` on a hand-made list of results
- [ ] `calibrate_beta_window` on a hand-computed network (known windows per person per day); `p` in (0, 1) and increasing with R0
- [ ] Index cases are never vaccinated
- [ ] `tests/unit/test_plotting.py`: band plot and save to `tmp_path` with the Agg backend
- [ ] `ExperimentConfig.FAST` keeps the test suite under a few seconds

## Suggested commits

```
feat(sim): run reproducible monte carlo batches
feat(sim): summarise runs with intervals
feat(sim): calibrate the per-window transmission probability
feat(exp): add shared experiment configuration
feat(plot): add paper style and epidemic band plot
test(sim): cover monte carlo, summaries and calibration
```

## Pull request

**Title:** `feat(sim): monte carlo runner, summary stats and base plots`

**Body:**

```markdown
## Summary

Adds reproducible Monte Carlo batches, summary statistics, the calibration of the per-window transmission probability and the shared configuration and plotting used by every experiment.

## Changes

- `seir_ward.montecarlo`: `run_monte_carlo`, `summarise`, `describe`, `calibrate_beta_window`
- `seir_ward.experiments.common`: full and fast presets, network loading, output folders
- `seir_ward.plotting`: paper style, role colours, epidemic band
- Tests for reproducibility, statistics, calibration and plots

## How to test

    uv run pytest tests/unit/test_montecarlo.py tests/unit/test_plotting.py -v

Closes #8
```

## Out of scope

- The experiments themselves (issues #9 to #13)

## Working rules

- Small commits, one topic each, following `CONTRIBUTING.md`; the pre-commit hooks must pass.
- Unit tests use only `tests/fixtures/`; tests never download data.
- Never invent parameter values or references. Values come from `docs/parameters.md`; check every
  new DOI at <https://doi.org> before citing it.
- Commit messages, code, comments and docs describe the work only: no tool attribution and no
  co-author trailers.
- Do not push and do not use `gh`. The maintainer pushes, opens the pull request in the web UI
  with the title and body above, and merges it.
- Before finishing, `make lint` and `make test` pass. Then list the commits made, each with one
  line on what it does.
