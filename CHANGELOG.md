# Changelog

All notable changes to this project are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-13

First release: the code, the results and the paper handed in for the course
*Mathematical-Computational Modeling Applied to Epidemiology*.

### Added

- Download script with checksum verification and a loader for the SocioPatterns hospital-ward
  contact data (data not redistributed).
- Hand-written fourth-order Runge-Kutta integrator with tests of accuracy and order of
  convergence.
- Table of influenza parameters with verified sources, kept in step with the code by tests.
- SEIR model of ordinary differential equations, basic reproduction number and final-size
  relation.
- Temporal contact network with grouping into episodes and a minimum-duration filter that
  emulates a less sensitive detector.
- Stochastic SEIR model on the temporal network that records who infected whom.
- Reproducible Monte Carlo runner, summary statistics and calibration of the per-window
  transmission probability to the ODE.
- Experiment 1: ODE versus network model.
- Experiment 2: transmission by professional role.
- Experiment 3: vaccination strategies with the same number of doses.
- Experiment 4: effect of the contact-detection threshold on the outbreak and the effective
  reproduction number.
- Experiment 5: sensitivity to the reproduction number and the latent and infectious periods.
- `make figures` and `make all` to regenerate every result, figure and the paper; integration
  test of the whole pipeline on a synthetic network.
- Paper in the layout of *Scientific Reports* (six pages), with Methods, Results, Discussion and
  Abstract.
- Continuous integration for linting, type checking, tests with coverage, commit messages and
  the paper build.
