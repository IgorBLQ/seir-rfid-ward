# Task 09: feat(exp): exp1 ODE vs network

- **Issue:** #9
- **Branch:** `feat/9-exp1-ode-vs-network` (create it from an up-to-date `main`)
- **Blocked by:** #5, #8 (merged before this task starts)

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

Also in place: `seir_ward.ode_seir` (`SEIRParams`, `simulate_seir`, `final_size`,
`epidemic_summary`; #5).

## Goal

Experiment 1 compares the homogeneous-mixing ODE with the stochastic model on the real
network, both using the same R0 and periods (the network through `calibrate_beta_window`), and
shows how much the real contact structure changes final size, peak and time to peak.

## Tasks

1. `src/seir_ward/experiments/exp1_ode_vs_network.py` with `run` and `main` as described above.
2. ODE: N = number of people in the network, one initial infectious person, parameters from `seir_ward.parameters`.
3. Network: `beta_window = calibrate_beta_window(network, r0, infectious_days)`, Monte Carlo with random index case and start window.
4. Outputs: `results/exp1/summary.csv` (final size, peak, time to peak: ODE value and network median with 95 % interval, plus probability of a large outbreak), `results/exp1/curves.csv` (ODE curve and network median/quantiles per day).
5. Figure `paper/figures/exp1_ode_vs_network.pdf`: prevalence of I over time, ODE line over the network band; optionally the distribution of network final sizes as a second panel (it is often bimodal: extinction vs outbreak).
6. Report the network results both over all runs and conditional on a large outbreak, since the ODE has no early extinction.

## Acceptance criteria

- [ ] Both models use the same R0 and periods
- [ ] CSV files and the figure are written by `main()`
- [ ] Numbers in the PR body come from the CSV files

## Required tests

- [ ] `tests/unit/experiments/test_exp1.py`: `run` on the fixture with the fast preset returns the expected tables and columns
- [ ] ODE values in the summary equal those of `epidemic_summary` for the same parameters
- [ ] Conditional statistics use only runs above the large-outbreak cut-off

## Suggested commits

```
feat(exp): compare ode and network epidemics
feat(exp): plot ode curve over the network band
test(exp): cover experiment 1 on the fixture network
chore(exp): add experiment 1 results and figure
```

## Pull request

**Title:** `feat(exp): exp1 ode vs network`

**Body:**

```markdown
## Summary

Adds experiment 1, which compares the homogeneous-mixing ODE with the stochastic model on the real contact network using the same R0 and periods.

## Changes

- `seir_ward.experiments.exp1_ode_vs_network`
- `results/exp1/*.csv` and `paper/figures/exp1_ode_vs_network.pdf`
- Tests on the fixture network

## How to test

    uv run pytest tests/unit/experiments/test_exp1.py -v
    make data && uv run python -m seir_ward.experiments.exp1_ode_vs_network

Closes #9
```

## Out of scope

- Writing the Results text (issue #17)
- Other calibration rules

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
