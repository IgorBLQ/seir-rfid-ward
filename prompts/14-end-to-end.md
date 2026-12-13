# Task 14: test: end-to-end integration and make all

- **Issue:** #14
- **Branch:** `test/14-end-to-end` (create it from an up-to-date `main`)
- **Blocked by:** #9, #10, #11, #12, #13 (merged before this task starts)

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

Already in place: the data loader (#2), RK4 (#3), parameters (#4), ODE (#5), network (#6),
network SEIR (#7), Monte Carlo, calibration, shared config and plotting (#8), and the five
experiments `exp1_ode_vs_network`, `exp2_spreaders_by_role`, `exp3_vaccination`,
`exp4_detection_threshold`, `exp5_sensitivity` in `seir_ward.experiments`, each with
`run(network, config)` and `main()`. Unit tests use `tests/fixtures/mini_contacts.dat`.

## Goal

One integration test runs the whole pipeline on the fixture network, and the Makefile can
rebuild every result, figure and the paper with `make all`.

## Tasks

1. `src/seir_ward/experiments/run_all.py`: `main(config, data_path, results_root, figures_root)` that runs the five experiments in order and writes all outputs; runnable with `uv run python -m seir_ward.experiments.run_all [--fast]`.
2. Make output folders configurable (arguments with the current defaults) so the test can write into `tmp_path`.
3. `tests/integration/test_pipeline.py`, marked `@pytest.mark.integration`: run the pipeline on the fixture with the fast preset and check that every expected CSV and figure exists and is not empty; run twice with the same seed and compare the CSV files byte for byte.
4. Makefile: `figures` (runs `run_all`), `all` (`data`, `figures`, `paper`), and `test-integration` (`pytest -m integration`). Update `make help` output and the README.
5. Check the CI time of the integration test (target: under one minute).

## Acceptance criteria

- [ ] `make figures` regenerates every file in `results/` and `paper/figures/`
- [ ] `make all` runs data, figures and paper in order
- [ ] The integration test runs in CI without network access

## Required tests

- [ ] The pipeline writes every expected output
- [ ] Two runs with the same seed give identical CSV files

## Suggested commits

```
feat(exp): add entry point that runs every experiment
refactor(exp): make output folders configurable
test: run the whole pipeline on the fixture network
build: add figures, all and test-integration targets
docs: describe how to reproduce every result
```

## Pull request

**Title:** `test: end-to-end integration and make all`

**Body:**

```markdown
## Summary

Adds an entry point that runs every experiment, an integration test of the whole pipeline on the fixture network, and Makefile targets to rebuild all results and the paper.

## Changes

- `seir_ward.experiments.run_all`
- `tests/integration/test_pipeline.py` (marked `integration`)
- Makefile targets `figures`, `all`, `test-integration`
- README section on reproducing the results

## How to test

    uv run pytest -m integration -v
    make all

Closes #14
```

## Out of scope

- Changing any experiment's science
- Running the full presets in CI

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
