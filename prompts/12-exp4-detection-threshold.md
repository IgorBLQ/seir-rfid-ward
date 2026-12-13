# Task 12: feat(exp): exp4 detection-threshold sensitivity

- **Issue:** #12
- **Branch:** `feat/12-exp4-detection-threshold` (create it from an up-to-date `main`)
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

This is the central experiment of the paper. The badges detect face-to-face proximity every
20 s; a less sensitive detector would only report longer contacts. Without signal strength
(RSSI) in the data we can only make detection stricter, never looser.

## Goal

Experiment 4 shows how the minimum contact duration that counts as a contact changes the
simulated outbreak and the effective reproduction number, with the transmission probability per
window held fixed.

## Tasks

1. `src/seir_ward/experiments/exp4_detection_threshold.py` with `run` and `main`.
2. Thresholds from the config: 20 s (baseline, all contacts), 40 s, 60 s, 120 s and 300 s.
3. Calibrate `beta_window` once on the baseline network and keep it fixed for every threshold: the question is what a stricter sensor would hide, not a recalibrated epidemic.
4. For each threshold: share of contact windows and of pairs kept, mean degree; Monte Carlo final size, peak, time to peak, probability of a large outbreak.
5. Effective R: mean number of secondary cases caused by the index case (and, as a second measure, by the cases of the first generation), computed from the infection events. Write the definition in the docstring; it goes into the Methods.
6. Outputs: `results/exp4/threshold.csv`; figures `paper/figures/exp4_threshold.pdf` (final size and effective R vs threshold, with intervals) and, optionally, `paper/figures/exp4_contacts_kept.pdf`.

## Acceptance criteria

- [ ] `beta_window` is the same for every threshold
- [ ] Effective R defined, documented and tested
- [ ] CSV and figures are written by `main()`

## Required tests

- [ ] `tests/unit/experiments/test_exp4.py`: effective R on a hand-made events table
- [ ] Share of contact windows kept is non-increasing with the threshold (fixture)
- [ ] The 20 s threshold reproduces the baseline network exactly
- [ ] `run` on the fixture with the fast preset returns one row per threshold

## Suggested commits

```
feat(exp): measure contacts kept per detection threshold
feat(exp): add effective reproduction number from events
feat(exp): simulate outbreaks per detection threshold
test(exp): cover experiment 4 on the fixture network
chore(exp): add experiment 4 results and figures
```

## Pull request

**Title:** `feat(exp): exp4 detection-threshold sensitivity`

**Body:**

```markdown
## Summary

Adds experiment 4, which discards contacts shorter than 20 s to 5 min, keeps the transmission probability fixed, and measures the effect on the outbreak and the effective reproduction number.

## Changes

- `seir_ward.experiments.exp4_detection_threshold`
- Effective R computed from infection events
- `results/exp4/threshold.csv` and figures
- Tests on hand-made events and on the fixture network

## How to test

    uv run pytest tests/unit/experiments/test_exp4.py -v
    make data && uv run python -m seir_ward.experiments.exp4_detection_threshold

Closes #12
```

## Out of scope

- Looser detection (shorter than 20 s or longer range): not possible without RSSI
- Recalibrating beta per threshold (can be mentioned in the Discussion)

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
