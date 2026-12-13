# Task 06: feat(network): temporal network and duration-threshold filter

- **Issue:** #6
- **Branch:** `feat/6-temporal-network` (create it from an up-to-date `main`)
- **Blocked by:** #2 (merged before this task starts)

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

Already in place (issue #2): `seir_ward.data.load_contacts` (columns `t, i, j, role_i,
role_j`, one row per active 20-second window, `i < j`), `node_roles`, `RESOLUTION_S = 20`, the
`contacts` fixture in `tests/conftest.py` and `tests/fixtures/mini_contacts.dat` with a README
describing every episode.

Key idea: the badges report a contact for every 20-second window in which two people are face
to face. A real sensor may need a longer contact before it reports one. We emulate a stricter
detector by grouping consecutive windows of a pair into *episodes* and discarding episodes
shorter than a threshold. With 20 s resolution the 20 s threshold keeps everything, so it is
the baseline.

## Goal

`seir_ward.network` builds contact episodes, filters them by minimum duration, exposes a
temporal network that the simulation can replay in a loop, and computes the descriptive
statistics and the contact-duration figure used in the paper.

## Tasks

1. `contact_episodes(contacts) -> DataFrame` with `i, j, start, end, duration` (seconds). Two windows of a pair belong to the same episode when their times differ by exactly `RESOLUTION_S`. Duration = number of windows x 20 s.
2. `filter_by_min_duration(contacts, min_duration_s) -> DataFrame` keeps only the windows of episodes with `duration >= min_duration_s`; same columns as the input.
3. `TemporalNetwork` (dataclass) built by `TemporalNetwork.from_contacts(contacts, roles)`: sorted node ids and an index map, roles array, window times, for each window the arrays of active pairs as node indices, `t_start`, `t_end` and `period` (recorded span + one window, in seconds). Method `pairs_at(k)` for window `k`. Replaying in a loop means window `k` of cycle `c` happens at `t + c * period`.
4. `summary_stats(contacts, roles)`: nodes per role, number of windows and episodes, mean and median episode duration, per-node degree (distinct partners) and strength (total contact seconds).
5. Create `src/seir_ward/plotting.py` with a minimal `save_figure(fig, path)` (issue #8 extends this module). Write `scripts/plot_contact_durations.py` (or a function in `network.py` called by a script) that draws the complementary cumulative distribution of episode durations on log axes, with vertical lines at 20, 40, 60, 120 and 300 s, saved to `paper/figures/contact_durations.pdf`.
6. Run the statistics on the real data (after `make data`) and note the numbers in the PR body for later use in the paper.

## Acceptance criteria

- [ ] Episodes and filter behave as documented on the fixture
- [ ] `TemporalNetwork` exposes the pairs per window as integer index arrays
- [ ] Statistics and figure are produced from the data, not hard-coded

## Required tests

- [ ] `tests/unit/test_network.py`: episodes on a hand-built DataFrame (a gap splits an episode; durations are multiples of 20 s)
- [ ] On the fixture, episodes and durations match its README
- [ ] `filter_by_min_duration` removes exactly the episodes shorter than the threshold; threshold 20 s returns the input unchanged
- [ ] Hypothesis: for thresholds `a <= b`, the windows kept with `b` are a subset of those kept with `a`
- [ ] Degree and strength on the fixture equal hand-computed values
- [ ] `TemporalNetwork.period` and `pairs_at` on the fixture
- [ ] The duration figure is written to `tmp_path` (MPLBACKEND=Agg)

## Suggested commits

```
feat(network): group contact windows into episodes
feat(network): filter episodes by minimum duration
feat(network): add temporal network with replay period
feat(network): add degree, strength and duration statistics
feat(network): plot the distribution of contact durations
test(network): cover episodes, filter and statistics
```

## Pull request

**Title:** `feat(network): temporal network and duration-threshold filter`

**Body:**

```markdown
## Summary

Groups contact windows into episodes, filters them by minimum duration to emulate a stricter detector, and builds the temporal network and the statistics used by the simulations and the paper.

## Changes

- `seir_ward.network`: `contact_episodes`, `filter_by_min_duration`, `TemporalNetwork`, `summary_stats`
- Contact-duration figure with the tested thresholds
- Unit and property tests on the fixture

## How to test

    uv run pytest tests/unit/test_network.py -v

Closes #6
```

## Out of scope

- Any epidemic simulation (issue #7)
- Signal strength (RSSI): the dataset does not include it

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
