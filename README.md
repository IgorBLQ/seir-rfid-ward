# seir-rfid-ward

**From radio signal to outbreak: how RFID contact-detection thresholds shape simulated
influenza transmission in a hospital ward** (working title)

Final project for the course *Mathematical-Computational Modeling Applied to Epidemiology*.
The repository holds the code and the paper (LaTeX, *Scientific Reports* format).

> Status: work in progress. The plan of issues is in [`docs/issues-plan.md`](docs/issues-plan.md).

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
make install   # create the environment and install the git hooks
make data      # download the contact data (once)
make test      # run the tests with coverage
make lint      # ruff + mypy
make help      # list every target
```

More targets (`figures`, `all`) are added as the project grows.

## Repository layout

```
src/seir_ward/   model code: RK4 solver, ODE model, data loader, network, simulations
tests/           unit/, integration/ and fixtures/ (a small synthetic network)
paper/           LaTeX source of the paper and the generated figures
prompts/         one task description per issue
docs/            plan of issues and the parameter table
scripts/         data download and the commit message linter
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

- Code: [MIT](LICENSE).
- Paper text and figures in `paper/`: [CC BY 4.0](paper/LICENSE.md).
- Contact data: SocioPatterns, CC BY-NC-SA (not redistributed here).
