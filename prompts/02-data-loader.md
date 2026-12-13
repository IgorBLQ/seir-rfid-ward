# Task 02: feat(data): download script and contact loader

- **Issue:** #2
- **Branch:** `feat/2-data-loader` (create it from an up-to-date `main`)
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

Already in place (issue #1): tooling, CI, `Makefile` (`install`, `lint`, `test`, `paper`),
`.gitignore` with `data/raw/` excluded, empty `tests/fixtures/`. The contact data is licensed
CC BY-NC-SA by SocioPatterns, so it must never be committed: only the download script is.

## Goal

`make data` downloads the hospital-ward contact file into `data/raw/` (once), and
`seir_ward.data` loads it into a tidy table of 20-second contact windows with the role of each
person. A small synthetic file in `tests/fixtures/` has the same format and is the input of all
unit tests from now on.

## Tasks

1. Open the SocioPatterns dataset page (<http://www.sociopatterns.org/datasets/hospital-ward-dynamic-contact-network/>) and find the download link of the time-resolved contact list. If it is unavailable, use the mirror in the hypergraphx-data repository (<https://hgx-team.github.io/hypergraphx-data>). Record the URL used.
2. Download the file once by hand, read the description on the dataset page and confirm the format. It is expected to be one line per active contact, `t i j Si Sj`, where `t` is the end of a 20-second window in seconds and `Si`, `Sj` are roles; adapt the loader if the real file differs and note the format in the module docstring.
3. Write `scripts/download_data.py`: download into `data/raw/` (decompress if needed), skip when the file exists and its SHA-256 matches, fail with a clear message on mismatch, and print the licence and the citation of Vanhems et al. (2013). Use only the standard library (`urllib`, `hashlib`, `gzip`).
4. Add a `data` target to the `Makefile` that runs the script.
5. Write `src/seir_ward/data.py` with `RESOLUTION_S = 20`, `ROLES = ("ADM", "MED", "NUR", "PAT")`, `load_contacts(path) -> pandas.DataFrame` with columns `t` (int, seconds), `i`, `j` (int, with `i < j` after swapping roles along), `role_i`, `role_j`, sorted by `t`, and `node_roles(contacts) -> dict[int, str]`. Raise `ValueError` with the line number on malformed lines, unknown roles, a person with two roles or times not on the 20 s grid.
6. Create `tests/fixtures/mini_contacts.dat` in the real format: about 8 people covering all four roles, contact episodes of 20, 40, 60 and 120 s, at least one pair that meets twice with a gap in between, one pair listed as `j i` to test the swap, and a few hours of total span. Document the fixture in `tests/fixtures/README.md` (who meets whom, when and for how long) so later tests can compute expected values by hand.
7. Add a `contacts` pytest fixture in `tests/conftest.py` that loads the mini file.
8. Mention `make data` in the README quick start and the data section.

## Acceptance criteria

- [ ] `make data` downloads the file into `data/raw/` and a second run does not download again
- [ ] Checksum mismatch stops with a clear error
- [ ] `load_contacts` returns the documented columns and types, with `i < j`
- [ ] `node_roles` returns one role per person, taken from the data
- [ ] No node or role counts are hard-coded anywhere
- [ ] Fixture file and its README exist; no real data in git

## Required tests

- [ ] `tests/unit/test_data.py`: the fixture loads with the right columns, dtypes, row count and `i < j`
- [ ] Times are multiples of `RESOLUTION_S`; rows are sorted by time
- [ ] `node_roles` on the fixture matches the README of the fixture
- [ ] Malformed line, unknown role, conflicting roles and off-grid time each raise `ValueError` (use `tmp_path`)
- [ ] `tests/unit/test_download_data.py`: with `urllib.request.urlopen` mocked (`monkeypatch`), the script writes the file, skips an existing valid file and rejects a wrong checksum; no network access

## Suggested commits

```
feat(data): add download script for the hospital contact data
build: add make data target
test(data): add synthetic contact fixture with its description
feat(data): load contact windows and roles
test(data): cover loader validation errors
test(data): cover download script without network
docs: explain how to download the data
```

## Pull request

**Title:** `feat(data): download script and contact loader`

**Body:**

```markdown
## Summary

Adds the script that downloads the SocioPatterns hospital-ward contacts into `data/raw/` and the loader that turns them into a table of 20-second contact windows with roles. Unit tests use a synthetic fixture with the same format.

## Changes

- `scripts/download_data.py` and `make data` (checksum, skip if present, licence notice)
- `seir_ward.data`: `load_contacts`, `node_roles`, validation errors
- `tests/fixtures/mini_contacts.dat` and its description
- Unit tests for the loader and the download script (network mocked)

## How to test

    uv run pytest tests/unit/test_data.py tests/unit/test_download_data.py
    make data   # downloads the real file once

Closes #2
```

## Out of scope

- Contact episodes, thresholds and the network (issue #6)
- Any statistics or plots of the data
- Committing the real data or derived files with individual contacts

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
