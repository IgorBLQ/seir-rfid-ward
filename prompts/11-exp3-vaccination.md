# Task 11: feat(exp): exp3 vaccination strategies

- **Issue:** #11
- **Branch:** `feat/11-exp3-vaccination` (create it from an up-to-date `main`)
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

Experiment 3 compares vaccination strategies that use the same number of doses and shows
which one reduces the simulated outbreak the most.

## Tasks

1. `src/seir_ward/experiments/exp3_vaccination.py` with `run` and `main`.
2. Strategies, each `choose(network, k, rng) -> frozenset[int]` of exactly k people: `nurses` (k nurses at random; if k exceeds the number of nurses, document the choice: cap or fill with random staff), `random` (k people at random), `degree` (k highest degree), `strength` (k highest total contact time). Break ties at random with the given generator.
3. Vaccine assumption: vaccinated people start in R (perfect protection). Label it as an assumption in the docstring and the PR; a vaccine efficacy parameter is out of scope.
4. Dose counts: a small grid such as 5, 10, 15 and 20, limited by N; include k = 0 as the reference.
5. For each strategy and k: Monte Carlo with index case among non-vaccinated people; final size, probability of a large outbreak and relative reduction against k = 0.
6. Outputs: `results/exp3/vaccination.csv`; figure `paper/figures/exp3_vaccination.pdf` (final size vs k, one line per strategy with band).

## Acceptance criteria

- [ ] All strategies use exactly the same number of doses
- [ ] CSV and figure are written by `main()`

## Required tests

- [ ] `tests/unit/experiments/test_exp3.py`: every strategy returns k distinct people; k = 0 returns the empty set
- [ ] `degree` and `strength` pick the expected people on the fixture
- [ ] `nurses` returns only nurses
- [ ] The index case is never vaccinated
- [ ] `run` on the fixture with the fast preset returns the table

## Suggested commits

```
feat(exp): add vaccination target strategies
feat(exp): compare strategies with equal doses
test(exp): cover vaccination strategies
chore(exp): add experiment 3 results and figure
```

## Pull request

**Title:** `feat(exp): exp3 vaccination strategies`

**Body:**

```markdown
## Summary

Adds experiment 3, which compares vaccinating nurses, random people, the most connected people and the people with the most contact time, with the same number of doses.

## Changes

- `seir_ward.experiments.exp3_vaccination` with four strategies
- `results/exp3/vaccination.csv` and one figure
- Tests for each strategy and for the experiment on the fixture

## How to test

    uv run pytest tests/unit/experiments/test_exp3.py -v
    make data && uv run python -m seir_ward.experiments.exp3_vaccination

Closes #11
```

## Out of scope

- Imperfect vaccines, timing of vaccination, costs
- Strategies that use information not available before the outbreak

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
