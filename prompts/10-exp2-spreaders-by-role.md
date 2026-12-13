# Task 10: feat(exp): exp2 spreaders by role

- **Issue:** #10
- **Branch:** `feat/10-exp2-spreaders-by-role` (create it from an up-to-date `main`)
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

## Goal

Experiment 2 shows which professional roles spread influenza the most in the simulated ward,
using the infection events recorded by the simulation.

## Tasks

1. `src/seir_ward/experiments/exp2_spreaders_by_role.py` with `run` and `main`.
2. From the events of all runs: mean number of secondary cases per infected person, by role of the infector, with a bootstrap or quantile interval.
3. Role-to-role matrix: share of infections from role A to role B (rows: infector role, columns: infectee role), normalised by the number of infected people of role A.
4. Index-case experiment: for each role, runs with the index case drawn only from that role; compare final size and probability of a large outbreak.
5. Outputs: `results/exp2/secondary_by_role.csv`, `results/exp2/role_matrix.csv`, `results/exp2/index_role.csv`; figures `paper/figures/exp2_role_matrix.pdf` (heatmap) and `paper/figures/exp2_index_role.pdf`.
6. Use the role colours from `seir_ward.plotting`.

## Acceptance criteria

- [ ] Role aggregation is a pure function of the events and the roles, tested by hand
- [ ] CSV files and figures are written by `main()`

## Required tests

- [ ] `tests/unit/experiments/test_exp2.py`: aggregation on a hand-made events table gives the expected counts and matrix
- [ ] The index case of the role-restricted runs always has the requested role
- [ ] `run` on the fixture with the fast preset returns the three tables

## Suggested commits

```
feat(exp): count secondary cases by role
feat(exp): build the role-to-role transmission matrix
feat(exp): compare outbreaks by role of the index case
test(exp): cover experiment 2 aggregations
chore(exp): add experiment 2 results and figures
```

## Pull request

**Title:** `feat(exp): exp2 spreaders by role`

**Body:**

```markdown
## Summary

Adds experiment 2, which measures secondary cases and transmission between professional roles and the effect of the role of the index case.

## Changes

- `seir_ward.experiments.exp2_spreaders_by_role`
- `results/exp2/*.csv` and two figures
- Tests on hand-made events and on the fixture network

## How to test

    uv run pytest tests/unit/experiments/test_exp2.py -v
    make data && uv run python -m seir_ward.experiments.exp2_spreaders_by_role

Closes #10
```

## Out of scope

- Vaccination (issue #11)
- Statistical tests between roles beyond intervals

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
