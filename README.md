# seir-rfid-ward

[![Tests](https://github.com/IgorBLQ/seir-rfid-ward/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/IgorBLQ/seir-rfid-ward/actions/workflows/tests.yml)
[![Commit messages](https://github.com/IgorBLQ/seir-rfid-ward/actions/workflows/commit-lint.yml/badge.svg)](https://github.com/IgorBLQ/seir-rfid-ward/actions/workflows/commit-lint.yml)
[![Paper](https://github.com/IgorBLQ/seir-rfid-ward/actions/workflows/paper.yml/badge.svg?branch=main)](https://github.com/IgorBLQ/seir-rfid-ward/actions/workflows/paper.yml)

**How the contact-detection threshold of RFID sensors shapes simulated influenza transmission
in a hospital ward**

Final project for the course *Mathematical-Computational Modeling Applied to Epidemiology*.
The repository holds the code and the paper (LaTeX, *Scientific Reports* format).

The paper (PDF) is attached to each [release](https://github.com/IgorBLQ/seir-rfid-ward/releases);
its LaTeX source is in [`paper/`](paper/).

## Main findings

With literature parameters for seasonal influenza ($R_0 = 1.28$) and 1000 simulations per
scenario on the recorded contacts of 75 patients and staff:

- **The sensor's detection threshold matters more than any epidemiological parameter.** Ignoring
  contacts shorter than 60 s removes 42 % of the contact windows and lowers the reproduction
  number of the first generation of cases from 1.47 to 0.99; at 120 s the probability of a large
  outbreak falls from 26 % to 3 %. Varying $R_0$ and the latent and infectious periods across
  their ranges moves the mean final size by less than three percentage points.
- **The real network differs from homogeneous mixing.** Only 26 % of introductions become large
  outbreaks, but those peak on day 14 at 13 % prevalence, against day 41 at 3 % in the ODE.
- **Staff drive transmission.** Nurses cause 1.22 and doctors 0.99 secondary cases per
  infection, patients 0.29.
- **Contact data can target vaccination.** Ten doses given to the people with the longest
  contact time cut the probability of a large outbreak from 27 % to 3 %, against 18 % when given
  to nurses.

![Effect of the contact-detection threshold](docs/figures/exp4_threshold.png)

*Share of contacts kept, effective reproduction number and outbreak size as the minimum contact
duration grows (experiment 4).*

## What the project does

1. An SEIR model for nosocomial influenza written as ordinary differential equations and solved
   with a hand-written fourth-order Runge-Kutta method (homogeneous mixing).
2. A stochastic SEIR model that runs on the real temporal contact network of a hospital ward,
   recorded with wearable RFID proximity sensors.
3. Experiments that compare both models, rank spreaders by professional role, test vaccination
   strategies, and measure how the *contact-detection threshold* of the sensor (the minimum
   contact duration counted as a contact) changes the simulated outbreak.

## Parameters

Every epidemiological parameter (latent period, infectious period, reproduction number) comes
from the literature. Values, ranges, sources and assumptions are listed in
[`docs/parameters.md`](docs/parameters.md).

## Data

The contact data comes from the SocioPatterns collaboration: a geriatric ward of a university
hospital in Lyon, France, recorded in December 2010 with active RFID badges that detect
face-to-face proximity at 20-second resolution.

> Vanhems P, Barrat A, Cattuto C, Pinton J-F, Khanafer N, Régis C, et al. Estimating potential
> infection transmission routes in hospital wards using wearable proximity sensors.
> *PLoS ONE* 8(9): e73970 (2013). <https://doi.org/10.1371/journal.pone.0073970>

The data is distributed by [SocioPatterns](http://www.sociopatterns.org/) under the
CC BY-NC-SA licence. It is **not** stored in this repository: `make data` downloads it into
`data/raw/hospital_lyon_contacts.dat` (ignored by git), checks its SHA-256 and does nothing if a
valid copy is already there.

The file has one line per contact active during a 20-second interval, `t i j Si Sj`, with roles
NUR (nurses and nurses' aides), MED (doctors), ADM (administrative staff) and PAT (patients).
Load it with `seir_ward.data.load_contacts()`.

## Quick start

Requires [uv](https://docs.astral.sh/uv/).

```bash
make install            # create the environment and install the git hooks
make test               # unit and integration tests with coverage (no data needed)
make lint               # ruff + mypy
make help               # list every target
```

## Reproducing the results

Every number and figure of the paper is produced by code in this repository, with fixed seeds:

```bash
make data               # download the contact data (once)
make figures            # run every experiment: results/*/*.csv and paper/figures/*.pdf
make paper              # compile paper/main.pdf (needs a TeX installation)
make all                # the three steps above, in order
```

`make figures` runs `python -m seir_ward.experiments.run_all`, which calls each step in turn
(each can also be run alone with `python -m seir_ward.experiments.<module>`):

| Step | Module | Outputs |
|---|---|---|
| Network description | `network_description` | `results/network/`, `contact_durations.pdf` |
| 1. ODE vs network | `exp1_ode_vs_network` | `results/exp1/`, `exp1_ode_vs_network.pdf` |
| 2. Spreaders by role | `exp2_spreaders_by_role` | `results/exp2/`, `exp2_role_matrix.pdf`, `exp2_index_role.pdf` |
| 3. Vaccination strategies | `exp3_vaccination` | `results/exp3/`, `exp3_vaccination.pdf` |
| 4. Detection threshold | `exp4_detection_threshold` | `results/exp4/`, `exp4_threshold.pdf` |
| 5. Parameter sensitivity | `exp5_sensitivity` | `results/exp5/`, `exp5_oat.pdf`, `exp5_ode_map.pdf` |

The full run uses 1000 Monte Carlo runs per scenario (seed 20101206) and takes about 5.5
minutes on 8 cores. Running it again gives byte-identical files. `--fast` uses a few runs only,
for checks; `make test-integration` runs the whole pipeline that way on the synthetic fixture.

## Repository layout

```
src/seir_ward/   model code: RK4 solver, ODE model, data loader, network, simulations
tests/           unit/, integration/ and fixtures/ (a small synthetic network)
paper/           LaTeX source of the paper and the generated figures
prompts/         one task description per issue
docs/            plan of issues, parameter table and the README figure
scripts/         data download and the commit message linter
results/         CSV output of every experiment (committed, regenerated by make figures)
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## How to cite

See [`CITATION.cff`](CITATION.cff) (GitHub shows a "Cite this repository" button). Please also
cite the data source, Vanhems et al. (2013), listed above.

## Licence

- Code: [MIT](LICENSE).
- Paper text and figures in `paper/`: [CC BY 4.0](paper/LICENSE.md).
- Contact data: SocioPatterns, CC BY-NC-SA (not redistributed here).
