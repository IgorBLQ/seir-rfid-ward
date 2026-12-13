# Task 13: feat(exp): exp5 parameter sensitivity analysis

- **Issue:** #13
- **Branch:** `feat/13-parameter-sensitivity` (create it from an up-to-date `main`)
- **Blocked by:** #8 (merged before this task starts)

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

Already in place: `seir_ward.data` (loader, roles; #2), `seir_ward.network` (episodes,
`filter_by_min_duration`, `TemporalNetwork`, `summary_stats`; #6), `seir_ward.network_seir`
(`simulate` with infection events and vaccinated people; #7), `seir_ward.montecarlo`
(`run_monte_carlo`, `summarise`, `calibrate_beta_window`; #8), `seir_ward.plotting` (style,
`save_figure`, epidemic curve with band; #8) and `seir_ward.experiments.common`
(`ExperimentConfig` with full and fast presets, `load_network`, output paths; #8).
`docs/parameters.md` lists every parameter with its source.

Every experiment module follows the same shape: `run(network, config) -> dict[str, DataFrame]`
does the computation and is what tests call with the fixture network and the fast preset;
`main()` loads the real network, runs with the full preset, writes CSV files to
`results/<exp>/` and figures to `paper/figures/`, and is run with
`uv run python -m seir_ward.experiments.<module>`.

Also used: `seir_ward.ode_seir` (#5) for the fast ODE sweeps. The ranges of each parameter are in
`seir_ward.parameters` (`low`, `high`) with their sources.

## Goal

Experiment 5 shows how sensitive the outbreak is to the transmission parameter, the latent
period and the infectious period, over the ranges documented with sources.

## Tasks

1. `src/seir_ward/experiments/exp5_sensitivity.py` with `run` and `main`.
2. One-at-a-time sweeps: vary R0 (hence beta), latent period and infectious period across `[low, high]` with the others at default; ODE final size and peak for a fine grid, network Monte Carlo for a coarse grid (5 points).
3. Two-way map for the ODE: final size over R0 x infectious period, with the R0 = 1 contour.
4. Outputs: `results/exp5/oat.csv`, `results/exp5/ode_map.csv`; figures `paper/figures/exp5_oat.pdf` (final size vs each parameter, ODE line and network points with intervals) and `paper/figures/exp5_ode_map.pdf`.
5. Keep run time reasonable: report the full run time in the PR.

## Acceptance criteria

- [ ] Grids span exactly the documented ranges
- [ ] CSV and figures are written by `main()`

## Required tests

- [ ] `tests/unit/experiments/test_exp5.py`: grid endpoints equal `low` and `high` of each parameter
- [ ] ODE final size is non-decreasing in R0 over the grid
- [ ] `run` on the fixture with the fast preset returns both tables

## Suggested commits

```
feat(exp): sweep parameters one at a time
feat(exp): map ode final size over r0 and infectious period
test(exp): cover experiment 5 grids and monotonicity
chore(exp): add experiment 5 results and figures
```

## Pull request

**Title:** `feat(exp): exp5 parameter sensitivity analysis`

**Body:**

```markdown
## Summary

Adds experiment 5, the sensitivity of the outbreak to R0, the latent period and the infectious period over their documented ranges, for both models.

## Changes

- `seir_ward.experiments.exp5_sensitivity`
- `results/exp5/*.csv` and two figures
- Tests for the grids and monotonicity

## How to test

    uv run pytest tests/unit/experiments/test_exp5.py -v
    make data && uv run python -m seir_ward.experiments.exp5_sensitivity

Closes #13
```

## Out of scope

- Global sensitivity methods (Sobol, Latin hypercube)
- Sensitivity to the detection threshold (issue #12)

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
