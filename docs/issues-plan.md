# Plan of issues

Each issue becomes one branch and one small pull request into `main`. A detailed, self-contained
task description for each issue lives in [`prompts/`](../prompts/README.md).

## Dependency graph

```mermaid
graph LR
  I1[1 setup] --> I2[2 data]
  I1 --> I3[3 rk4]
  I1 --> I4[4 params]
  I1 --> I15[15 paper skeleton]
  I3 --> I5[5 ode]
  I4 --> I5
  I2 --> I6[6 network]
  I4 --> I7[7 network seir]
  I6 --> I7
  I7 --> I8[8 monte carlo]
  I5 --> I9[9 exp1 ode vs network]
  I8 --> I9
  I8 --> I10[10 exp2 roles]
  I8 --> I11[11 exp3 vaccination]
  I8 --> I12[12 exp4 threshold]
  I8 --> I13[13 sensitivity]
  I9 --> I14[14 end to end]
  I10 --> I14
  I11 --> I14
  I12 --> I14
  I13 --> I14
  I5 --> I16[16 methods]
  I7 --> I16
  I15 --> I16
  I9 --> I17[17 results]
  I10 --> I17
  I11 --> I17
  I12 --> I17
  I13 --> I17
  I16 --> I17
  I17 --> I18[18 intro, discussion, abstract]
  I14 --> I19[19 release]
  I18 --> I19
```

## Summary

| # | Title | Blocked by | Milestone | Branch |
|---|---|---|---|---|
| 1 | chore: repo setup, tooling and CI | — | M1 | `chore/1-repo-setup` |
| 2 | feat(data): download script and contact loader | 1 | M1 | `feat/2-data-loader` |
| 3 | feat(solver): hand-written RK4 with convergence tests | 1 | M1 | `feat/3-rk4-solver` |
| 4 | docs(params): influenza parameter table with sources | 1 | M1 | `docs/4-parameter-table` |
| 5 | feat(ode): SEIR ODE model and R0 | 3, 4 | M1 | `feat/5-ode-seir` |
| 6 | feat(network): temporal network and duration-threshold filter | 2 | M2 | `feat/6-temporal-network` |
| 7 | feat(sim): stochastic SEIR on the temporal network | 4, 6 | M2 | `feat/7-network-seir` |
| 8 | feat(sim): Monte Carlo runner, summary stats and base plots | 7 | M2 | `feat/8-monte-carlo` |
| 9 | feat(exp): exp1 ODE vs network | 5, 8 | M3 | `feat/9-exp1-ode-vs-network` |
| 10 | feat(exp): exp2 spreaders by role | 8 | M3 | `feat/10-exp2-spreaders-by-role` |
| 11 | feat(exp): exp3 vaccination strategies | 8 | M3 | `feat/11-exp3-vaccination` |
| 12 | feat(exp): exp4 detection-threshold sensitivity | 8 | M3 | `feat/12-exp4-detection-threshold` |
| 13 | feat(exp): exp5 parameter sensitivity analysis | 8 | M3 | `feat/13-parameter-sensitivity` |
| 14 | test: end-to-end integration and make all | 9, 10, 11, 12, 13 | M3 | `test/14-end-to-end` |
| 15 | docs(paper): Scientific Reports LaTeX skeleton | 1 | M4 | `docs/15-paper-skeleton` |
| 16 | docs(paper): Methods, including the RFID paragraph | 5, 7, 15 | M4 | `docs/16-paper-methods` |
| 17 | docs(paper): Results with figures | 9, 10, 11, 12, 13, 16 | M4 | `docs/17-paper-results` |
| 18 | docs(paper): Introduction, Discussion and Abstract | 17 | M4 | `docs/18-paper-intro-discussion` |
| 19 | chore: final review, README and release v1.0.0 | 14, 18 | M5 | `chore/19-release` |

Work that can run in parallel once its blockers close: 2, 3, 4 and 15 right after the setup;
6 alongside 5; the five experiments (9 to 13) after 8; Methods (16) alongside the experiments.

## Milestones

No due dates. Each milestone groups the issues of one stage.

| Milestone | Description | Issues |
|---|---|---|
| M1 Data & ODE | Tooling, data loader, RK4 solver, parameter table and the ODE model | 1, 2, 3, 4, 5 |
| M2 Network model | Temporal network, threshold filter, stochastic SEIR and Monte Carlo runner | 6, 7, 8 |
| M3 Experiments | The five experiments and the end-to-end test | 9, 10, 11, 12, 13, 14 |
| M4 Paper | Scientific Reports article, 2 to 6 pages | 15, 16, 17, 18 |
| M5 Release | Final review and v1.0.0 | 19 |

## Labels

| Label | Colour | Description |
|---|---|---|
| `type: feat` | `#1D76DB` | New functionality |
| `type: fix` | `#D73A4A` | Something produces a wrong result |
| `type: test` | `#0E8A16` | Tests only |
| `type: docs` | `#0075CA` | Documentation, parameter table or paper |
| `type: chore` | `#BFD4F2` | Tooling, CI, release |
| `area: data` | `#C5DEF5` | Download and loading of the contact data |
| `area: solver` | `#C5DEF5` | RK4 integrator |
| `area: ode` | `#C5DEF5` | Homogeneous-mixing SEIR model |
| `area: network` | `#C5DEF5` | Temporal network and threshold filter |
| `area: sim` | `#C5DEF5` | Stochastic simulation and Monte Carlo |
| `area: experiments` | `#C5DEF5` | Experiments 1 to 5 |
| `area: paper` | `#C5DEF5` | LaTeX article |
| `area: ci` | `#C5DEF5` | GitHub Actions and repository tooling |

---

## Issue texts

Each section gives the title, the labels, the milestone and the blockers to set in the web UI,
followed by the body to paste.

### #1 chore: repo setup, tooling and CI

- **Labels:** `type: chore`, `area: ci`
- **Milestone:** M1 Data & ODE
- **Blocked by:** none

```markdown
## Description

Set up the repository so every later issue starts from the same tooling: uv project, ruff,
mypy, pytest with coverage, pre-commit hooks, commit message lint, GitHub Actions, templates
and the plan of issues with one task description per issue.

## Acceptance criteria

- [ ] `.gitignore` excludes caches, `data/raw/` and LaTeX build files
- [ ] `pyproject.toml` and `uv.lock` define the package `seir_ward` (src layout, Python >= 3.12)
- [ ] ruff, mypy (strict) and pytest with coverage >= 90 % are configured
- [ ] pre-commit runs ruff, mypy and the commit message linter
- [ ] Workflows: `tests.yml`, `commit-lint.yml`, `paper.yml` (PDF uploaded as an artifact)
- [ ] Issue and pull request templates, CONTRIBUTING.md, README, LICENSE (MIT + CC BY 4.0 for the paper)
- [ ] `docs/issues-plan.md` and `prompts/` with one task per issue from #2 to #19
- [ ] A smoke test passes in CI

## Required tests

- [ ] Smoke test imports the package
- [ ] Commit message linter tests (valid and invalid messages, CLI exit codes)

## Blocked by

none
```

### #2 feat(data): download script and contact loader

- **Labels:** `type: feat`, `area: data`
- **Milestone:** M1 Data & ODE
- **Blocked by:** #1

```markdown
## Description

Download the SocioPatterns hospital-ward contact data (Lyon, December 2010) into `data/raw/`
and load it into a tidy table of 20-second contact windows with the role of each person.
The data is CC BY-NC-SA, so it is never committed.

## Acceptance criteria

- [ ] `scripts/download_data.py` downloads the file into `data/raw/`, checks its SHA-256 and prints the licence and citation
- [ ] `make data` runs the script; running it twice does not download again
- [ ] `seir_ward.data.load_contacts(path)` returns columns `t, i, j, role_i, role_j` with `i < j`
- [ ] `seir_ward.data.node_roles(contacts)` maps each person to one of `ADM, MED, NUR, PAT`
- [ ] A small synthetic file in `tests/fixtures/` in the same format as the real data
- [ ] Node and role counts come from the data, not from hard-coded numbers

## Required tests

- [ ] Loader parses the fixture: column types, `i < j`, roles, time resolution of 20 s
- [ ] Malformed lines or unknown roles raise a clear error
- [ ] The download script is tested without network access (mocked)

## Blocked by

#1

## Task description

prompts/02-data-loader.md
```

### #3 feat(solver): hand-written RK4 with convergence tests

- **Labels:** `type: feat`, `area: solver`
- **Milestone:** M1 Data & ODE
- **Blocked by:** #1

```markdown
## Description

Implement the classical fourth-order Runge-Kutta method by hand, as required by the course.
`scipy.integrate.solve_ivp` is used only inside tests, as a reference.

## Acceptance criteria

- [ ] `seir_ward.rk4.rk4_step(f, t, y, h)` and `seir_ward.rk4.integrate(f, y0, t0, t1, h)`
- [ ] Works for scalar and vector systems; the last time point is exactly `t1`
- [ ] Invalid input (h <= 0, t1 < t0) raises `ValueError`
- [ ] No scipy import in `src/`

## Required tests

- [ ] Exponential decay against the analytical solution
- [ ] Observed order of convergence between 3.8 and 4.2
- [ ] Harmonic oscillator (vector system) against the analytical solution
- [ ] Agreement with `solve_ivp` on a nonlinear system
- [ ] Hypothesis property test on linear ODEs

## Blocked by

#1

## Task description

prompts/03-rk4-solver.md
```

### #4 docs(params): influenza parameter table with sources

- **Labels:** `type: docs`, `area: ode`, `area: sim`
- **Milestone:** M1 Data & ODE
- **Blocked by:** #1

```markdown
## Description

Write `docs/parameters.md` with every epidemiological parameter used by the models: latent
period, infectious period, reproduction number of seasonal influenza and the ranges used in the
sensitivity analysis. Every value has a source with a verified DOI. The same values go into
`seir_ward.parameters` so the code and the table never disagree.

## Acceptance criteria

- [ ] Table with symbol, meaning, value, range, unit and source for each parameter
- [ ] Every DOI checked against doi.org and added to `paper/references.bib`
- [ ] `src/seir_ward/parameters.py` holds the same defaults and ranges
- [ ] No value without a source; assumptions are labelled as such

## Required tests

- [ ] Defaults lie inside their ranges and are positive
- [ ] Every parameter in the module appears in `docs/parameters.md`

## Blocked by

#1

## Task description

prompts/04-parameter-table.md
```

### #5 feat(ode): SEIR ODE model and R0

- **Labels:** `type: feat`, `area: ode`
- **Milestone:** M1 Data & ODE
- **Blocked by:** #3, #4

```markdown
## Description

Homogeneous-mixing SEIR model integrated with the hand-written RK4, plus R0, the epidemic
threshold, the final-size relation and summary measures (final size, peak, time to peak).

## Acceptance criteria

- [ ] `SEIRParams`, `seir_rhs`, `simulate_seir`, `basic_reproduction_number`, `final_size`, `epidemic_summary`
- [ ] Uses `seir_ward.rk4` only
- [ ] Defaults come from `seir_ward.parameters`

## Required tests

- [ ] S + E + I + R = N at every step
- [ ] R0 = beta / gamma; no outbreak when R0 < 1, outbreak when R0 > 1
- [ ] Simulated final size matches the final-size equation
- [ ] Trajectory matches `solve_ivp`
- [ ] Compartments never go negative (hypothesis)

## Blocked by

#3, #4

## Task description

prompts/05-ode-seir.md
```

### #6 feat(network): temporal network and duration-threshold filter

- **Labels:** `type: feat`, `area: network`
- **Milestone:** M2 Network model
- **Blocked by:** #2

```markdown
## Description

Turn the contact windows into contact episodes (runs of consecutive 20-second windows of the
same pair), filter out episodes shorter than a minimum duration (the sensor detection
threshold), and build a temporal network that can be replayed in a loop. Also compute the
descriptive statistics the paper needs.

## Acceptance criteria

- [ ] `contact_episodes(contacts)` with start, end and duration of each episode
- [ ] `filter_by_min_duration(contacts, min_duration_s)`; a 20 s threshold keeps every contact
- [ ] `TemporalNetwork` gives the active pairs per window and the recorded period
- [ ] `summary_stats` gives nodes per role, degree, strength and the episode-duration distribution
- [ ] Figure: distribution of contact durations with the tested thresholds marked

## Required tests

- [ ] Episodes on a hand-built example (gaps split episodes, durations are multiples of 20 s)
- [ ] The filter removes exactly the episodes shorter than the threshold
- [ ] Raising the threshold never adds contacts (hypothesis)
- [ ] Degree and strength on the fixture match hand-computed values

## Blocked by

#2

## Task description

prompts/06-temporal-network.md
```

### #7 feat(sim): stochastic SEIR on the temporal network

- **Labels:** `type: feat`, `area: sim`
- **Milestone:** M2 Network model
- **Blocked by:** #4, #6

```markdown
## Description

Individual-based stochastic SEIR on the temporal network: in every 20-second window, each
contact between an infectious and a susceptible person transmits with probability beta. Latent
and infectious durations are drawn per person. The recorded period is replayed in a loop when
the epidemic outlasts it. The simulation records who infected whom.

## Acceptance criteria

- [ ] `NetworkSEIRParams` and `simulate(network, params, index_case, rng, ...)`
- [ ] Result holds S, E, I, R counts over time and the list of infection events (time, infector, infectee)
- [ ] Vaccinated people start in R
- [ ] Defaults come from `seir_ward.parameters`

## Required tests

- [ ] beta = 0 infects nobody but the index case
- [ ] beta = 1 infects every contact of an infectious person in the same window
- [ ] Same seed gives an identical result; different seeds differ
- [ ] S + E + I + R = N at every time point
- [ ] Every infection event has an infector who was infectious and in contact at that time
- [ ] Vaccinated people are never infected

## Blocked by

#4, #6

## Task description

prompts/07-network-seir.md
```

### #8 feat(sim): Monte Carlo runner, summary stats and base plots

- **Labels:** `type: feat`, `area: sim`
- **Milestone:** M2 Network model
- **Blocked by:** #7

```markdown
## Description

Run many simulations with fixed seeds, summarise them (final size, peak, time to peak,
probability of a large outbreak, secondary cases), calibrate the per-window transmission
probability, and provide the shared configuration and plotting helpers, so that the five
experiments can be done in parallel.

## Acceptance criteria

- [ ] `run_monte_carlo(network, params, n_runs, seed, ...)` with reproducible child seeds
- [ ] Summary table with mean, median and 95 % interval of each measure
- [ ] `calibrate_beta_window`: per-window probability matched to R0 through the measured mean contact rate
- [ ] `seir_ward.experiments.common`: full and fast presets, network loading, output folders
- [ ] `seir_ward.plotting`: common style and epidemic curve with Monte Carlo band
- [ ] Runs can use several processes without changing the results

## Required tests

- [ ] Same seed gives the same summary; serial and parallel runs agree
- [ ] Summary statistics on a hand-made set of results
- [ ] Calibration on a hand-computed network
- [ ] Plot helpers produce a figure file (Agg backend)

## Blocked by

#7

## Task description

prompts/08-monte-carlo.md
```

### #9 feat(exp): exp1 ODE vs network

- **Labels:** `type: feat`, `area: experiments`
- **Milestone:** M3 Experiments
- **Blocked by:** #5, #8

```markdown
## Description

Compare the homogeneous-mixing ODE with the stochastic model on the real network, with the ODE
transmission rate matched to the network's average contact rate. Compare final size, peak
height and time to peak.

## Acceptance criteria

- [ ] Both models use the same R0 and periods (network through `calibrate_beta_window`)
- [ ] Network results reported over all runs and conditional on a large outbreak
- [ ] `python -m seir_ward.experiments.exp1_ode_vs_network` writes `results/exp1/*.csv` and `paper/figures/exp1_*.pdf`
- [ ] Figure: ODE curve over the network Monte Carlo band
- [ ] Table: final size, peak and time to peak for both models

## Required tests

- [ ] ODE values in the summary match `epidemic_summary`
- [ ] The experiment runs on the fixture network and writes its outputs

## Blocked by

#5, #8

## Task description

prompts/09-exp1-ode-vs-network.md
```

### #10 feat(exp): exp2 spreaders by role

- **Labels:** `type: feat`, `area: experiments`
- **Milestone:** M3 Experiments
- **Blocked by:** #8

```markdown
## Description

Use the infection events to find who spreads the most: secondary cases by role of the infector,
the who-infects-whom matrix between roles, and the outbreak size when the index case belongs to
each role.

## Acceptance criteria

- [ ] `python -m seir_ward.experiments.exp2_spreaders_by_role` writes CSV and figures
- [ ] Secondary cases per role with intervals
- [ ] Role-to-role transmission matrix (heatmap)
- [ ] Final size by role of the index case

## Required tests

- [ ] Role aggregation on a hand-made list of infection events
- [ ] The experiment runs on the fixture network

## Blocked by

#8

## Task description

prompts/10-exp2-spreaders-by-role.md
```

### #11 feat(exp): exp3 vaccination strategies

- **Labels:** `type: feat`, `area: experiments`
- **Milestone:** M3 Experiments
- **Blocked by:** #8

```markdown
## Description

Compare vaccination strategies that use the same number of doses: nurses only, random, highest
degree and highest strength (total contact time). Measure the reduction in outbreak size.

## Acceptance criteria

- [ ] One function per strategy, all returning the same number of people
- [ ] Results for several dose counts
- [ ] `python -m seir_ward.experiments.exp3_vaccination` writes CSV and figures

## Required tests

- [ ] Every strategy returns exactly k distinct people
- [ ] Degree and strength strategies pick the right people on the fixture
- [ ] The index case is never a vaccinated person
- [ ] The experiment runs on the fixture network

## Blocked by

#8

## Task description

prompts/11-exp3-vaccination.md
```

### #12 feat(exp): exp4 detection-threshold sensitivity

- **Labels:** `type: feat`, `area: experiments`, `area: network`
- **Milestone:** M3 Experiments
- **Blocked by:** #8

```markdown
## Description

The central experiment of the paper. Make contact detection stricter by discarding contacts
shorter than 20 s (baseline), 40 s, 60 s, 2 min and 5 min, keep beta fixed, and measure the
effect on the outbreak and on the effective reproduction number.

## Acceptance criteria

- [ ] For each threshold: share of contact time kept, final size, peak, time to peak, probability of a large outbreak and effective R
- [ ] Effective R defined from the infection events and documented
- [ ] `python -m seir_ward.experiments.exp4_detection_threshold` writes CSV and figures

## Required tests

- [ ] Effective R on a hand-made list of infection events
- [ ] Contact time kept decreases with the threshold
- [ ] The experiment runs on the fixture network

## Blocked by

#8

## Task description

prompts/12-exp4-detection-threshold.md
```

### #13 feat(exp): exp5 parameter sensitivity analysis

- **Labels:** `type: feat`, `area: experiments`
- **Milestone:** M3 Experiments
- **Blocked by:** #8

```markdown
## Description

Sensitivity of the outbreak to beta, the latent period and the infectious period over the
ranges in `docs/parameters.md`: one-at-a-time sweeps for both models and a beta x infectious
period map for the ODE.

## Acceptance criteria

- [ ] `python -m seir_ward.experiments.exp5_sensitivity` writes CSV and figures
- [ ] One-at-a-time sweep plot (final size vs parameter) for ODE and network
- [ ] Heatmap of ODE final size over beta and infectious period, with the R0 = 1 line

## Required tests

- [ ] The sweep grid covers the documented ranges
- [ ] ODE final size increases with beta (monotonicity check)
- [ ] The experiment runs on the fixture network

## Blocked by

#8

## Task description

prompts/13-parameter-sensitivity.md
```

### #14 test: end-to-end integration and make all

- **Labels:** `type: test`, `area: experiments`, `area: ci`
- **Milestone:** M3 Experiments
- **Blocked by:** #9, #10, #11, #12, #13

```markdown
## Description

One integration test that runs the whole pipeline (load, network, simulations, every
experiment, figures) on the fixture network, and Makefile targets `figures` and `all`.

## Acceptance criteria

- [ ] `tests/integration/test_pipeline.py` marked `integration`, runs in CI in under a minute
- [ ] `make figures` runs every experiment; `make all` runs data, figures and paper
- [ ] A single configuration entry point for full runs vs fast test runs

## Required tests

- [ ] The pipeline writes every expected CSV and figure
- [ ] Two runs with the same seed give identical CSV files

## Blocked by

#9, #10, #11, #12, #13

## Task description

prompts/14-end-to-end.md
```

### #15 docs(paper): Scientific Reports LaTeX skeleton

- **Labels:** `type: docs`, `area: paper`
- **Milestone:** M4 Paper
- **Blocked by:** #1

```markdown
## Description

Replace the placeholder `paper/main.tex` with the Scientific Reports article template: section
structure, bibliography in `references.bib`, figures from `paper/figures/`.

## Acceptance criteria

- [ ] Template files added with their licence checked
- [ ] Sections: Abstract, Introduction, Results, Discussion, Methods, Data availability, Code availability, References
- [ ] `make paper` and the paper workflow produce the PDF
- [ ] `references.bib` with the data paper (Vanhems et al. 2013)

## Required tests

- [ ] The paper workflow passes

## Blocked by

#1

## Task description

prompts/15-paper-skeleton.md
```

### #16 docs(paper): Methods, including the RFID paragraph

- **Labels:** `type: docs`, `area: paper`
- **Milestone:** M4 Paper
- **Blocked by:** #5, #7, #15

```markdown
## Description

Write the Methods section: data, the definition of contact given by the sensor (including why
passive 13.56 MHz RFID cannot measure person-to-person contact and why active 2.4 GHz badges
can), the ODE model and RK4, the network model, calibration, experiments and statistics.

## Acceptance criteria

- [ ] Every parameter cited from `docs/parameters.md`
- [ ] RFID paragraph with sources
- [ ] Equations of the SEIR model and of RK4
- [ ] Limitations listed for the Discussion

## Required tests

- [ ] The paper workflow passes

## Blocked by

#5, #7, #15

## Task description

prompts/16-paper-methods.md
```

### #17 docs(paper): Results with figures

- **Labels:** `type: docs`, `area: paper`
- **Milestone:** M4 Paper
- **Blocked by:** #9, #10, #11, #12, #13, #16

```markdown
## Description

Write the Results section from the experiment outputs, with figures and tables, reporting
numbers with their uncertainty and without interpretation beyond what the data shows.

## Acceptance criteria

- [ ] One subsection per experiment, the detection threshold first
- [ ] Every number in the text matches a CSV in `results/`
- [ ] Figures readable in print, with captions that stand alone

## Required tests

- [ ] The paper workflow passes

## Blocked by

#9, #10, #11, #12, #13, #16

## Task description

prompts/17-paper-results.md
```

### #18 docs(paper): Introduction, Discussion and Abstract

- **Labels:** `type: docs`, `area: paper`
- **Milestone:** M4 Paper
- **Blocked by:** #17

```markdown
## Description

Write the Introduction (why contact data matters for nosocomial influenza and why the sensor's
definition of contact matters), the Discussion (findings, comparison with literature,
limitations) and the Abstract. Keep the article between 2 and 6 pages.

## Acceptance criteria

- [ ] Limitations stated: no RSSI in the data, one week, one ward, incomplete participation, no surface or long-range aerosol transmission
- [ ] Every reference verified by DOI
- [ ] PDF between 2 and 6 pages

## Required tests

- [ ] The paper workflow passes

## Blocked by

#17

## Task description

prompts/18-paper-intro-discussion.md
```

### #19 chore: final review, README and release v1.0.0

- **Labels:** `type: chore`, `area: paper`, `area: ci`
- **Milestone:** M5 Release
- **Blocked by:** #14, #18

```markdown
## Description

Final pass over code, paper and README, then tag v1.0.0 with the paper PDF attached to the
release.

## Acceptance criteria

- [ ] README with results summary, how to reproduce every figure, and citation
- [ ] `make all` reproduces figures and paper from a clean clone
- [ ] Version 1.0.0 in `pyproject.toml`; CHANGELOG or release notes
- [ ] Tag `v1.0.0` and GitHub release with the PDF

## Required tests

- [ ] Full CI green on `main`

## Blocked by

#14, #18

## Task description

prompts/19-release.md
```
