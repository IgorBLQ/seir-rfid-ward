# Task 04: docs(params): influenza parameter table with sources

- **Issue:** #4
- **Branch:** `docs/4-parameter-table` (create it from an up-to-date `main`)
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

Already in place (issue #1): tooling and CI. Both models need the same epidemiological
parameters, and the paper must cite each one. Nothing may be invented: every number comes from
a published source whose DOI has been checked.

## Goal

`docs/parameters.md` lists every epidemiological parameter with value, range, unit and a
verified source; `src/seir_ward/parameters.py` holds exactly the same defaults and ranges; and
`paper/references.bib` has the BibTeX entries of the sources.

## Tasks

1. Collect values for: latent period (mean, days), infectious period (mean, days), reproduction number of seasonal influenza (central value and range), and, if a source supports it, the shape of the latent and infectious period distributions. Candidate sources, each to be read and its DOI checked before use: Carrat et al. 2008, *Am J Epidemiol* 167(7):775-785, doi:10.1093/aje/kwm375 (time lines of infection in challenge studies); Lessler et al. 2009, *Lancet Infect Dis* 9(5):291-300, doi:10.1016/S1473-3099(09)70069-6 (incubation periods); Biggerstaff et al. 2014, *BMC Infect Dis* 14:480, doi:10.1186/1471-2334-14-480 (reproduction numbers). Prefer values reported in the abstract or a table, and quote the table or page.
2. Remember that the latent period (infection to infectiousness) is not the incubation period (infection to symptoms); if a source gives only incubation, state the assumption used and label it as an assumption.
3. Define the sensitivity ranges (used in issue #13) from the reported intervals, not from arbitrary multiples.
4. Write `docs/parameters.md`: one table (symbol, meaning, default, range, unit, source, where in the source) plus a short note on assumptions. Rates for the ODE are derived: `sigma = 1 / latent period`, `gamma = 1 / infectious period`, `beta = R0 * gamma`.
5. Write `src/seir_ward/parameters.py`: a frozen dataclass `Parameter(name, symbol, default, low, high, unit, source_key)` and one constant per parameter, plus `ALL_PARAMETERS`. `source_key` is the BibTeX key.
6. Create `paper/references.bib` with the verified entries (and Vanhems et al. 2013, doi:10.1371/journal.pone.0073970, the data paper). Take the metadata from the DOI record.
7. Link `docs/parameters.md` from the README.

## Acceptance criteria

- [ ] Every parameter has a source with a DOI that resolves, and the location in the source
- [ ] Assumptions are labelled as assumptions
- [ ] `parameters.py` and `parameters.md` hold the same numbers
- [ ] `paper/references.bib` has one entry per cited source

## Required tests

- [ ] `tests/unit/test_parameters.py`: each default lies in `[low, high]` and is positive
- [ ] Each `source_key` exists in `paper/references.bib`
- [ ] Each parameter symbol and default appear in `docs/parameters.md` (parse the table)

## Suggested commits

```
docs(params): add influenza parameter table with sources
docs(paper): add verified references to references.bib
feat(params): add parameter defaults and ranges module
test(params): check parameters against the table and bib file
docs: link the parameter table from the readme
```

## Pull request

**Title:** `docs(params): influenza parameter table with sources`

**Body:**

```markdown
## Summary

Adds the table of epidemiological parameters with verified sources, the matching Python module and the first BibTeX entries.

## Changes

- `docs/parameters.md`: values, ranges, units, sources and assumptions
- `seir_ward.parameters`: the same values as typed constants
- `paper/references.bib`: verified entries
- Tests that keep the table, the module and the bib file consistent

## How to test

    uv run pytest tests/unit/test_parameters.py -v

Closes #4
```

## Out of scope

- The per-window transmission probability of the network model: it is calibrated in issue #8 from R0 and the measured contact rate
- Vaccine efficacy and other interventions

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
