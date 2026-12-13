# Task 07: feat(sim): stochastic SEIR on the temporal network

- **Issue:** #7
- **Branch:** `feat/7-network-seir` (create it from an up-to-date `main`)
- **Blocked by:** #4, #6 (merged before this task starts)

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

Already in place: `seir_ward.network.TemporalNetwork` (node indices, roles, window times,
`pairs_at(k)`, `period` for replay; issue #6) and `seir_ward.parameters` (latent and infectious
periods with sources; issue #4). The fixture network is in `tests/fixtures/`.

## Goal

`seir_ward.network_seir.simulate` runs one stochastic SEIR epidemic on the temporal network,
reproducibly from a `numpy.random.Generator`, and returns the compartment counts over time and
the list of infection events (who infected whom, when).

## Tasks

1. Frozen dataclass `NetworkSEIRParams(beta_window, latent_mean_days, infectious_mean_days)`; `beta_window` is the probability of transmission per 20-second window of contact between an infectious and a susceptible person. Defaults for the periods come from `seir_ward.parameters`; `beta_window` has no default (it is calibrated in issue #8).
2. `simulate(network, params, index_case, rng, *, max_days, vaccinated=frozenset(), start_window=0) -> NetworkSEIRResult`. The index case starts in E or I (choose and document; I is the usual choice for index-case studies) at the time of `start_window`.
3. Each newly infected person draws a latent and an infectious duration at infection time from exponential distributions with the configured means (same assumption as the ODE; document it). Store the times at which they become infectious and recover.
4. Event loop over windows: for each window, for each active pair with one infectious and one susceptible person, infect with probability `beta_window`. Process state changes (E to I, I to R) at the start of each window. Skip windows with no pair cheaply; stop when nobody is in E or I or at `max_days`.
5. Replay: when the recorded period ends, continue from the first window with times shifted by `period`.
6. Result dataclass: time grid (e.g. hourly), arrays `S, E, I, R`, and `events` as a structured array or DataFrame with `time, infector, infectee`. Include the index case as an event with infector `-1`.
7. Vectorise with numpy where simple; keep the code readable first. Measure the run time of one simulation on the real network and report it in the PR.

## Acceptance criteria

- [ ] Same seed gives an identical result
- [ ] Vaccinated people start in R and are never infected
- [ ] Infection events are consistent with the contacts and the states
- [ ] Docstring states the model and its assumptions

## Required tests

- [ ] `tests/unit/test_network_seir.py`: `beta_window = 0` infects nobody but the index case
- [ ] `beta_window = 1` on the fixture infects every person who meets an infectious one (check against the fixture README)
- [ ] Same seed gives an identical result; different seeds give different results on a case with randomness
- [ ] S + E + I + R = N at every time point
- [ ] Every event has an infector who was infectious and in contact with the infectee at that time
- [ ] Vaccinated people are never infected
- [ ] Replay: an epidemic longer than the period continues after the first cycle
- [ ] Mean latent and infectious durations over many draws match the parameters (statistical tolerance)

## Suggested commits

```
feat(sim): add network seir parameters and result types
feat(sim): draw latent and infectious durations per person
feat(sim): simulate transmission per contact window
feat(sim): replay the recorded period in a loop
feat(sim): support vaccinated people starting in r
test(sim): cover limits, reproducibility and event consistency
```

## Pull request

**Title:** `feat(sim): stochastic SEIR on the temporal network`

**Body:**

```markdown
## Summary

Adds the individual-based stochastic SEIR model that runs on the real temporal contact network and records who infected whom.

## Changes

- `seir_ward.network_seir`: parameters, `simulate`, result with counts and infection events
- Replay of the recorded period, vaccinated people in R
- Tests for limits, reproducibility, conservation and event consistency

## How to test

    uv run pytest tests/unit/test_network_seir.py -v

Closes #7
```

## Out of scope

- Many runs and statistics (issue #8)
- Calibration of `beta_window` (issue #8)
- Transmission through surfaces or long-range aerosols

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
