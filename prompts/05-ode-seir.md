# Task 05: feat(ode): SEIR ODE model and R0

- **Issue:** #5
- **Branch:** `feat/5-ode-seir` (create it from an up-to-date `main`)
- **Blocked by:** #3, #4 (merged before this task starts)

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

Already in place: `seir_ward.rk4` (`rk4_step`, `integrate`; issue #3) and
`seir_ward.parameters` with the latent period, infectious period and R0 with sources (issue #4).
scipy may be used only in tests.

## Goal

`seir_ward.ode_seir` simulates the homogeneous-mixing SEIR model with the hand-written RK4 and
computes R0, the epidemic threshold, the final size and the peak, with tests that check the
mathematics.

## Tasks

1. Model (frequency-dependent transmission, closed population, time in days): `S' = -beta S I / N`, `E' = beta S I / N - sigma E`, `I' = sigma E - gamma I`, `R' = gamma I`.
2. Write `src/seir_ward/ode_seir.py` with a frozen dataclass `SEIRParams(beta, sigma, gamma)` and `SEIRParams.from_periods(r0, latent_days, infectious_days)`; `seir_rhs(t, y, params, n)`; `simulate_seir(params, n, e0=0, i0=1, days=..., h=...) -> SEIRTrajectory` (times and the four compartments); `basic_reproduction_number(params) = beta / gamma`; `final_size(r0)` that solves `z = 1 - exp(-r0 z)` (bisection or Newton written by hand; return 0 for `r0 <= 1`); `epidemic_summary(trajectory)` with final size (fraction ever infected), peak prevalence of I and time of the peak.
3. Use defaults from `seir_ward.parameters`.
4. Add a docstring that states the equations and why R0 = beta / gamma for this model (no births or deaths).

## Acceptance criteria

- [ ] Integration uses `seir_ward.rk4` only
- [ ] Functions typed and documented; mypy strict passes
- [ ] `final_size` and `epidemic_summary` return fractions of N

## Required tests

- [ ] S + E + I + R equals N at every step (tolerance 1e-9 N)
- [ ] `basic_reproduction_number` equals beta / gamma; `from_periods` round-trips
- [ ] Threshold: with R0 = 0.8 the infected fraction stays small; with R0 = 2 an outbreak occurs
- [ ] Simulated final size (long horizon, small initial seed) matches `final_size(r0)` within 1e-3
- [ ] Trajectory matches `solve_ivp` on the same model (test only)
- [ ] Hypothesis: for random valid parameters, no compartment becomes negative

## Suggested commits

```
feat(ode): add seir right-hand side and parameters
feat(ode): simulate seir with the rk4 integrator
feat(ode): add r0, final size and epidemic summary
test(ode): check conservation and the epidemic threshold
test(ode): compare with final-size relation and solve_ivp
```

## Pull request

**Title:** `feat(ode): seir ode model and r0`

**Body:**

```markdown
## Summary

Adds the homogeneous-mixing SEIR model integrated with the hand-written RK4, together with R0, the final-size relation and summary measures.

## Changes

- `seir_ward.ode_seir`: parameters, right-hand side, simulation, R0, final size, summary
- Tests for conservation, threshold, final size and agreement with a reference solver

## How to test

    uv run pytest tests/unit/test_ode_seir.py -v

Closes #5
```

## Out of scope

- Matching the ODE to the network (issue #9)
- Plots (issues #8 and #9)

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
