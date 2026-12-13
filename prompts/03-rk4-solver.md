# Task 03: feat(solver): hand-written RK4 with convergence tests

- **Issue:** #3
- **Branch:** `feat/3-rk4-solver` (create it from an up-to-date `main`)
- **Blocked by:** #1 (merged before this task starts)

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

Already in place (issue #1): tooling and CI. The course requires the Runge-Kutta method to be
written by hand; `scipy.integrate.solve_ivp` is allowed only inside tests, as a reference
solution (scipy is a dev dependency only).

## Goal

`seir_ward.rk4` integrates any system `dy/dt = f(t, y)` with the classical fourth-order
Runge-Kutta method and fixed step, and its tests show the expected accuracy and an observed order
of convergence close to 4.

## Tasks

1. Write `src/seir_ward/rk4.py` with `rk4_step(f, t, y, h) -> numpy.ndarray` (one classical RK4 step) and `integrate(f, y0, t0, t1, h) -> tuple[numpy.ndarray, numpy.ndarray]` returning the time grid and the states (shape `(n_steps + 1, dim)`). Type `f` as `Callable[[float, NDArray[np.float64]], NDArray[np.float64]]`.
2. Make the grid end exactly at `t1`: use `n = ceil((t1 - t0) / h)` steps and shorten the last one when needed. Accept scalar `y0` by promoting it to a one-element array.
3. Validate input: `h <= 0`, `t1 < t0` or non-finite values raise `ValueError`.
4. Write the docstring with the four stages (k1 to k4) and the update formula, as it will be quoted in the Methods.
5. Write the tests listed below in `tests/unit/test_rk4.py`.

## Acceptance criteria

- [ ] `rk4_step` and `integrate` exist, are typed and pass mypy strict
- [ ] Last time point equals `t1`; `t0 == t1` returns only the initial state
- [ ] No scipy import under `src/`
- [ ] Coverage of `rk4.py` is 100 %

## Required tests

- [ ] Exponential decay `y' = -k y`: error at `t1` below a tolerance for `h = 0.1`
- [ ] Observed order: run with `h, h/2, h/4, h/8`; `log2(e(h)/e(h/2))` lies between 3.8 and 4.2
- [ ] Harmonic oscillator `x'' = -x` (two-dimensional system) against `cos t` and `-sin t`
- [ ] Logistic equation against `solve_ivp(method="RK45", rtol=1e-10, atol=1e-12)` (scipy used only in the test)
- [ ] Hypothesis: for `y' = a y` with random `a` in [-2, 2] and small `h`, the relative error is below `1e-6`
- [ ] Last step shortened correctly when `(t1 - t0) / h` is not an integer
- [ ] Invalid input raises `ValueError`

## Suggested commits

```
feat(solver): add hand-written rk4 step and integrator
test(solver): check rk4 against analytical solutions
test(solver): check fourth-order convergence
test(solver): compare rk4 with solve_ivp on the logistic equation
test(solver): add property test on linear odes
```

## Pull request

**Title:** `feat(solver): hand-written RK4 with convergence tests`

**Body:**

```markdown
## Summary

Adds the classical fourth-order Runge-Kutta integrator written by hand, with tests against analytical solutions, a reference solver and the observed order of convergence.

## Changes

- `seir_ward.rk4`: `rk4_step` and `integrate` with fixed step and exact final time
- Tests: exponential decay, harmonic oscillator, convergence order, logistic vs `solve_ivp`, hypothesis on linear ODEs

## How to test

    uv run pytest tests/unit/test_rk4.py -v

Closes #3
```

## Out of scope

- Adaptive step size or other methods
- The SEIR model itself (issue #5)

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
